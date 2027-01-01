"""Accès à la base hors de la boucle asyncio, sans réécrire le code qui la lit.

Une lecture SQLite attend elle aussi le disque : sur une machine dont le
stockage est saturé, une simple recherche de borne a pris 22 s. Faite dans la
boucle, elle gelait tout le serveur (bornes, MQTT, page web).

Le code asynchrone lit la base par des fonctions synchrones, imbriquées sur
plusieurs niveaux (`db.query(...)`, calcul du coût, planning...). Plutôt que de
tout convertir, ce module reprend le mécanisme de SQLAlchemy pour asyncio : la
coroutine tourne dans un greenlet, et chaque appel au pilote SQLite (voir
Connection et Cursor) part dans un thread pendant que la boucle continue. Le
reste du code, lui, ne quitte jamais le thread de la boucle.

Deux points d'entrée :
- OffLoopMiddleware, pour tout ce qui arrive par HTTP ou WebSocket, donc aussi
  les messages des bornes ;
- spawn(), à utiliser à la place de asyncio.create_task() pour toute tâche qui
  touche à la base.

Conséquence à garder en tête : dans ce code, une lecture de la base laisse
passer les autres tâches, comme un await. Une décision prise avant une lecture
est à revérifier après, ou à protéger par db.db_writes().

Ailleurs (routes synchrones, démarrage, tests), rien ne change : l'appel au
pilote est direct.
"""
import asyncio
import sqlite3
from concurrent.futures import ThreadPoolExecutor

from greenlet import getcurrent, greenlet

# Une session ne fait qu'un appel à la fois : ce nombre est celui des tâches
# qui peuvent lire la base en même temps, les suivantes attendent leur tour.
_executor = ThreadPoolExecutor(max_workers=8, thread_name_prefix="db-io")

_DONE, _AWAIT, _IO = range(3)


class _Bridge(greenlet):
    """Greenlet dans lequel tourne une coroutine."""


def active() -> bool:
    """Vrai si le code appelant tourne hors boucle pour ses accès à la base."""
    return isinstance(getcurrent(), _Bridge)


def call(fn, *args, **kwargs):
    """Exécute `fn` dans un thread si l'appelant le permet, sinon directement."""
    current = getcurrent()
    if not isinstance(current, _Bridge):
        return fn(*args, **kwargs)
    return current.parent.switch((_IO, _executor.submit(fn, *args, **kwargs)))


def _drive(coro):
    """Fait avancer la coroutine dans le greenlet ; ce qu'elle attend est
    transmis tel quel à la boucle par _Runner."""
    value, error = None, None
    while True:
        try:
            awaited = coro.send(value) if error is None else coro.throw(error)
        except StopIteration as stop:
            return _DONE, stop.value
        value, error = None, None
        try:
            value = getcurrent().parent.switch((_AWAIT, awaited))
        except BaseException as exc:
            error = exc


class _Runner:
    def __init__(self, coro):
        self._coro = coro

    def __await__(self):
        bridge = _Bridge(_drive)
        args, error = (self._coro,), None
        while True:
            caller = getcurrent()
            bridge.parent = caller
            bridge.gr_context = caller.gr_context
            kind, payload = bridge.switch(*args) if error is None else bridge.throw(error)
            args, error = (None,), None
            if kind == _DONE:
                return payload
            if kind == _AWAIT:
                try:
                    args = ((yield payload),)
                except BaseException as exc:
                    error = exc
                continue
            future = asyncio.wrap_future(payload)
            cancelled = False
            while not future.done():
                try:
                    yield from asyncio.wait([future]).__await__()
                except asyncio.CancelledError:
                    cancelled = True
            if cancelled:
                # L'appel au pilote ne s'interrompt pas, et la session ne doit
                # pas être refermée pendant qu'un thread s'en sert :
                # l'annulation prend effet à la prochaine attente.
                task = asyncio.current_task()
                task.uncancel()
                task.cancel()
            error = future.exception()
            if error is None:
                args = (future.result(),)


async def run(fn, *args, **kwargs):
    """Exécute la coroutine `fn(...)`, ses accès à la base hors de la boucle."""
    if active():
        return await fn(*args, **kwargs)
    return await _Runner(fn(*args, **kwargs))


def spawn(fn, *args, **kwargs) -> asyncio.Task:
    """asyncio.create_task() pour une tâche qui touche à la base."""
    return asyncio.get_running_loop().create_task(run(fn, *args, **kwargs))


class OffLoopMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        await run(self.app, scope, receive, send)


class Cursor(sqlite3.Cursor):
    """Curseur dont chaque accès au disque passe par call(). Les lignes sont
    lues au fil du fetch, pas seulement à l'execute : les deux sont concernés."""

    def execute(self, *args):
        return call(super().execute, *args)

    def executemany(self, *args):
        return call(super().executemany, *args)

    def fetchone(self):
        return call(super().fetchone)

    def fetchmany(self, *args, **kwargs):
        return call(super().fetchmany, *args, **kwargs)

    def fetchall(self):
        return call(super().fetchall)


class Connection(sqlite3.Connection):
    def cursor(self, factory=Cursor):
        return super().cursor(factory)

    def commit(self):
        return call(super().commit)

    def rollback(self):
        return call(super().rollback)

    def close(self):
        return call(super().close)
