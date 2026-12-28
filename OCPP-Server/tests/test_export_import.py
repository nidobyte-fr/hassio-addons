"""Export puis import : rien ne doit manquer sans que ce soit voulu."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest

import test_api
from test_api import TestingSession, auth, client, setup_db, token  # noqa: F401

from app import api
from app.models import AppSetting, Base, Charger, TariffPlan, Vehicle, VehicleCharger


@pytest.fixture(autouse=True)
def _sans_borne(monkeypatch):
    pushed = []

    async def push(charger_id):
        pushed.append(charger_id)
    monkeypatch.setattr(api, "sync_local_auth_list", push)
    return pushed


@pytest.fixture
def donnees(setup_db):
    db = TestingSession()
    db.add_all([Charger(id="b1"), Charger(id="b2"), Vehicle(id=1, name="Citadine"), Vehicle(id=2, name="Berline"),
                TariffPlan(id=1, name="Domicile")])
    db.flush()
    db.add_all([VehicleCharger(vehicle_id=1, charger_id="b1"), VehicleCharger(vehicle_id=2, charger_id="b2"),
                AppSetting(key=api.DISPLAY_TZ_KEY, value="Europe/Brussels"),
                AppSetting(key="vapid_private_pem", value="SECRET"),
                AppSetting(key="boot_at:b1", value="2026-01-01T00:00:00")])
    db.commit()
    db.close()


def _liens():
    db = TestingSession()
    try:
        return sorted((r.vehicle_id, r.charger_id) for r in db.query(VehicleCharger))
    finally:
        db.close()


def _reglage(key):
    db = TestingSession()
    try:
        row = db.get(AppSetting, key)
        return row and row.value
    finally:
        db.close()


def _vider():
    db = TestingSession()
    for table in reversed(Base.metadata.sorted_tables):
        if not table.name.startswith("user"):
            db.execute(table.delete())
    db.commit()
    db.close()


def _import(client, auth, export, mode):
    r = client.post("/api/import", headers=auth, json={"mode": mode, "tables": export["tables"]})
    assert r.status_code == 200, r.text


def test_toute_table_est_exportee_ou_exclue_volontairement():
    known = {m.__tablename__ for m in api._EXPORT_ORDER} | set(api._NOT_EXPORTED) | {"app_settings"}
    assert set(Base.metadata.tables) == known


@pytest.mark.parametrize("mode", ["replace", "merge"])
def test_aller_retour_sur_une_installation_vide(client, auth, donnees, mode, _sans_borne):
    export = client.get("/api/export", headers=auth).json()
    _vider()
    _import(client, auth, export, mode)
    again = client.get("/api/export", headers=auth).json()
    assert again["tables"] == export["tables"]
    assert _liens() == [(1, "b1"), (2, "b2")]
    assert sorted(_sans_borne) == ["b1", "b2"]


def test_les_secrets_du_serveur_ne_sortent_pas_et_ne_s_importent_pas(client, auth, donnees):
    export = client.get("/api/export", headers=auth).json()
    assert [r["key"] for r in export["tables"]["app_settings"]] == [api.DISPLAY_TZ_KEY]
    assert "SECRET" not in str(export)
    export["tables"]["app_settings"].append({"key": "vapid_private_pem", "value": "AUTRE"})
    _import(client, auth, export, "replace")
    assert _reglage("vapid_private_pem") == "SECRET"


def test_fusion_repetee_sans_doublon_ni_erreur(client, auth, donnees):
    export = client.get("/api/export", headers=auth).json()
    for row in export["tables"]["vehicle_chargers"]:
        row["id"] += 1  # numéros décalés, comme venant d'une autre installation
    _import(client, auth, export, "merge")
    _import(client, auth, export, "merge")
    assert _liens() == [(1, "b1"), (2, "b2")]


def test_ancien_export_garde_les_liens_encore_valables(client, auth, donnees):
    export = client.get("/api/export", headers=auth).json()
    del export["tables"]["vehicle_chargers"], export["tables"]["app_settings"]
    export["tables"]["vehicles"] = [v for v in export["tables"]["vehicles"] if v["id"] == 1]
    _import(client, auth, export, "replace")
    assert _liens() == [(1, "b1")]
    assert _reglage(api.DISPLAY_TZ_KEY) == "Europe/Brussels"
