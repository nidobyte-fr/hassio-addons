"""Un disque lent ne doit pas geler la boucle asyncio.

Contexte : sur une machine au stockage saturé, le commit d'un MeterValues a
bloqué la boucle jusqu'à 54 s ; la borne, sans réponse, s'est déconnectée."""
import asyncio
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("OCPP_DATA_DIR", "/tmp/test_ocpp")
os.environ.setdefault("OCPP_ADMIN_PASSWORD", "testpass")
os.environ.setdefault("OCPP_SECRET_KEY", "test-secret")

import app.csms_local as csms
import app.db as appdb
from app.models import Base, Charger, MeterValue
from sqlalchemy.orm import sessionmaker

SLOW_S = 0.6


def _slow_session(path):
    engine = appdb.make_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)

    class Slow(Session.class_):
        def commit(self):
            time.sleep(SLOW_S)  # le disque ne répond plus
            super().commit()

    return engine, sessionmaker(bind=engine, autoflush=False, class_=Slow)


async def _max_lag(work):
    """Plus long retard de la boucle pendant `work`."""
    worst, done = 0.0, False

    async def beat():
        nonlocal worst
        while not done:
            t = time.monotonic()
            await asyncio.sleep(0.01)
            worst = max(worst, time.monotonic() - t)

    task = asyncio.create_task(beat())
    await asyncio.sleep(0.02)
    await work
    done = True
    await task
    return worst


def test_meter_values_do_not_freeze_the_loop_on_a_slow_disk(tmp_path, monkeypatch):
    engine, Session = _slow_session(tmp_path / "t.sqlite")
    monkeypatch.setattr(csms, "SessionLocal", Session)
    with engine.begin() as c:
        c.execute(Charger.__table__.insert().values(id="CP", mode="local"))
    cp = csms.LocalChargePoint("CP", None)
    mv = [{"timestamp": "2027-01-01T10:00:00Z", "sampled_value": [{"value": "1000", "unit": "Wh"}]}]
    start = time.monotonic()
    lag = asyncio.run(_max_lag(cp.on_meter_values(connector_id=1, meter_value=mv)))
    assert time.monotonic() - start >= SLOW_S
    assert lag < SLOW_S / 2
    with engine.connect() as c:
        assert len(c.execute(MeterValue.__table__.select()).fetchall()) == 1


def test_writes_of_two_messages_do_not_overlap(tmp_path):
    order = []

    class Db:
        def __init__(self, n): self.n = n
        def commit(self):
            time.sleep(0.05)
            order.append(("commit", self.n))

    async def message(n):
        async with appdb.db_writes():
            order.append(("read", n))
            await appdb.commit_off_loop(Db(n))

    async def both():
        await asyncio.gather(message(1), message(2))

    asyncio.run(both())
    assert order == [("read", 1), ("commit", 1), ("read", 2), ("commit", 2)]


def test_cancelled_task_waits_for_its_commit():
    state = []

    class Db:
        def commit(self):
            time.sleep(0.2)
            state.append("commit")

    async def work():
        try:
            await appdb.commit_off_loop(Db())
        finally:
            state.append("close")

    async def run():
        task = asyncio.create_task(work())
        await asyncio.sleep(0.05)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            state.append("cancelled")

    asyncio.run(run())
    assert state == ["commit", "close", "cancelled"]


def test_checkpoint_moves_the_journal_into_the_database(tmp_path):
    path = str(tmp_path / "c.sqlite")
    engine = appdb.make_engine(f"sqlite:///{path}")
    with engine.begin() as c:
        c.exec_driver_sql("create table t (a)")
        c.exec_driver_sql("insert into t values (1)")
    appdb.checkpoint(path)
    # La base seule, sans son journal, contient les données.
    copy = str(tmp_path / "copy.sqlite")
    with open(path, "rb") as src, open(copy, "wb") as dst:
        dst.write(src.read())
    assert sqlite3.connect(copy).execute("select a from t").fetchall() == [(1,)]
    engine.dispose()
