"""Limite les essais de mot de passe : 10 échecs en 5 minutes par adresse."""
import ipaddress
import threading
import time

WINDOW_S = 300
MAX_FAILURES = 10
MAX_SOURCES = 10_000  # borne la mémoire si les adresses se multiplient

_failures: dict[str, list[float]] = {}
_lock = threading.Lock()


def source_of(peer: str, forwarded_for: str) -> str:
    """Adresse à laquelle compter les échecs.

    Derrière un proxy, toutes les requêtes viennent de l'adresse du proxy : on
    prend la dernière de X-Forwarded-For, celle qu'il a ajoutée lui-même. Les
    précédentes, et l'en-tête d'un client direct venu d'Internet, peuvent être
    inventées : elles sont ignorées."""
    try:
        if not ipaddress.ip_address(peer).is_private:
            return peer
        return str(ipaddress.ip_address(forwarded_for.rpartition(",")[2].strip()))
    except ValueError:
        return peer


def _recent(source: str, now: float) -> list[float]:
    kept = [t for t in _failures.get(source, []) if now - t < WINDOW_S]
    if kept:
        _failures[source] = kept
    else:
        _failures.pop(source, None)
    return kept


def reserve(source: str) -> bool:
    """Compte un essai avant de vérifier le mot de passe ; False si bloqué.

    Compter avant, et annuler en cas de succès, évite que des essais simultanés
    passent tous sous la limite."""
    now = time.monotonic()
    with _lock:
        if len(_recent(source, now)) >= MAX_FAILURES:
            return False
        if source not in _failures and len(_failures) >= MAX_SOURCES:
            for known in list(_failures):
                _recent(known, now)
            if len(_failures) >= MAX_SOURCES:
                return False
        _failures.setdefault(source, []).append(now)
        return True


def succeeded(source: str) -> None:
    with _lock:
        _failures.pop(source, None)
