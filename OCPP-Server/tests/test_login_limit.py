"""Limite des essais de mot de passe."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest

from test_api import app, setup_db  # noqa: F401 (base en mémoire et compte admin)
from fastapi.testclient import TestClient

from app import login_limit


@pytest.fixture(autouse=True)
def _vide():
    login_limit._failures.clear()
    yield
    login_limit._failures.clear()


def _login(client, password, forwarded=None):
    headers = {"X-Forwarded-For": forwarded} if forwarded else {}
    return client.post("/api/auth/login", data={"username": "admin", "password": password}, headers=headers).status_code


def test_bloque_apres_dix_echecs_meme_avec_le_bon_mot_de_passe():
    client = TestClient(app, client=("192.168.1.9", 1))
    assert [_login(client, "faux") for _ in range(10)] == [401] * 10
    assert _login(client, "testpass") == 429


def test_se_debloque_apres_le_delai(monkeypatch):
    client = TestClient(app, client=("192.168.1.9", 1))
    for _ in range(10):
        _login(client, "faux")
    now = login_limit.time.monotonic()
    monkeypatch.setattr(login_limit.time, "monotonic", lambda: now + login_limit.WINDOW_S + 1)
    assert _login(client, "testpass") == 200


def test_une_reussite_remet_le_compte_a_zero():
    client = TestClient(app, client=("192.168.1.9", 1))
    for _ in range(9):
        _login(client, "faux")
    assert _login(client, "testpass") == 200
    assert _login(client, "faux") == 401


def test_derriere_un_proxy_seul_le_visiteur_en_cause_est_bloque():
    client = TestClient(app, client=("172.30.33.1", 1))
    for i in range(10):
        # Le début de l'en-tête, choisi par le visiteur, ne lui sert à rien.
        _login(client, "faux", f"10.0.0.{i}, 203.0.113.5")
    assert _login(client, "testpass", "203.0.113.5") == 429
    assert _login(client, "testpass", "198.51.100.7") == 200


def test_en_tete_ignore_pour_un_client_direct_venu_d_internet():
    assert login_limit.source_of("8.8.8.8", "1.1.1.1") == "8.8.8.8"
    assert login_limit.source_of("192.168.1.9", "") == "192.168.1.9"
    assert login_limit.source_of("192.168.1.9", "n'importe quoi") == "192.168.1.9"


def test_compte_inconnu_compte_aussi():
    client = TestClient(app, client=("192.168.1.9", 1))
    for _ in range(10):
        assert client.post("/api/auth/login", data={"username": "x", "password": "y"}).status_code == 401
    assert client.post("/api/auth/login", data={"username": "x", "password": "y"}).status_code == 429
