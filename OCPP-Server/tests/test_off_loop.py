"""Une lecture lente de la base ne doit pas geler la boucle asyncio.

Contexte : pendant le téléchargement d'une mise à jour, la lecture d'une borne
a pris 22 s sur un disque saturé, et le serveur est resté muet 30 s."""
import asyncio
import contextvars
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("OCPP_DATA_DIR", "/tmp/test_ocpp")
os.environ.setdefault("OCPP_ADMIN_PASSWORD", "testpass")
os.environ.setdefault("OCPP_SECRET_KEY", "test-secret")

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

import app.csms_local as csms
import app.db as appdb
import app.freeze_probe as freeze_probe
import app.mqtt_bridge as mqtt_bridge
from app import off_loop
from app.models import Base, Charger, ChargerMode, ConnectorStatus, MeterValue, Transaction

SLOW_S = 0.15


@pytest.fixture
def base(tmp_path, monkeypatch):
    engine = appdb.make_engine(f"sqlite:///{tmp_path / 'lent.sqlite'}")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)
    with Session() as db:
        db.add(Charger(id="CP", mode=ChargerMode.local))
        db.add(ConnectorStatus(charger_id="CP", connector_id=1, status="Available"))
        db.commit()
    monkeypatch.setattr(csms, "SessionLocal", Session)
    monkeypatch.setattr(appdb, "SessionLocal", Session)
    yield Session
    engine.dispose()


@pytest.fixture
def slow(base, monkeypatch):
    """Chaque appel au pilote SQLite attend le disque."""
    direct = off_loop.call

    def waiting(fn, *args, **kwargs):
        def work():
            time.sleep(SLOW_S)
            return fn(*args, **kwargs)
        return direct(work)

    monkeypatch.setattr(off_loop, "call", waiting)
    return base


async def _max_lag(work):
    worst, done = 0.0, False

    async def beat():
        nonlocal worst
        while not done:
            t = time.monotonic()
            await asyncio.sleep(0.01)
            worst = max(worst, time.monotonic() - t - 0.01)

    task = asyncio.create_task(beat())
    await asyncio.sleep(0.02)
    result = await work
    done = True
    await task
    return worst, result


def _charge_point():
    return csms.LocalChargePoint("CP", None)


def test_slow_reads_freeze_the_loop_without_the_bridge(slow):
    """Témoin : le même message, traité directement, gèle bien la boucle."""
    lag, _ = asyncio.run(_max_lag(_charge_point().on_authorize(id_tag="X")))
    assert lag >= SLOW_S


def test_slow_reads_do_not_freeze_the_loop(slow):
    async def scenario():
        cp = _charge_point()
        for work in (
            off_loop.run(cp.on_authorize, id_tag="X"),
            off_loop.run(cp.on_start_transaction, connector_id=1, id_tag="X", meter_start=0),
            off_loop.run(cp.on_meter_values, connector_id=1, meter_value=[
                {"timestamp": csms.now_iso(), "sampled_value": [{"value": "12"}]}]),
        ):
            lag, _ = await _max_lag(work)
            assert lag < SLOW_S
        await asyncio.gather(*(asyncio.all_tasks() - {asyncio.current_task()}))

    asyncio.run(scenario())
    with slow() as db:
        assert db.query(Transaction).count() == 1
        assert db.query(MeterValue).count() == 1


def test_everything_else_stays_on_the_loop_thread(base):
    """Contexte, tâche courante, résultat et exceptions sont ceux d'un await."""
    var = contextvars.ContextVar("var", default=None)

    async def work():
        var.set("posé dans la tâche")
        task = asyncio.current_task()
        with base() as db:
            assert db.query(Charger).count() == 1
        await asyncio.sleep(0)
        assert asyncio.current_task() is task and var.get() == "posé dans la tâche"
        with base() as db:
            db.add(Charger(id="CP", mode=ChargerMode.local))
            db.commit()

    async def scenario():
        with pytest.raises(IntegrityError):
            await off_loop.spawn(work)
        assert not off_loop.active()

    asyncio.run(scenario())


def test_cancel_waits_for_the_read_then_applies(slow):
    steps = []

    async def work():
        with slow() as db:
            db.query(Charger).all()
            steps.append("lu")
        steps.append("session fermée")
        await asyncio.sleep(10)
        steps.append("jamais")

    async def scenario():
        task = off_loop.spawn(work)
        await asyncio.sleep(SLOW_S / 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    assert steps == ["lu", "session fermée"]


def test_timeout_around_a_slow_read(slow):
    async def work():
        with pytest.raises(TimeoutError):
            async with asyncio.timeout(SLOW_S / 2):
                with slow() as db:
                    db.query(Charger).all()
                await asyncio.sleep(10)
        await asyncio.sleep(0)  # la tâche reste utilisable
        return "suite"

    async def scenario():
        return await off_loop.spawn(work)

    assert asyncio.run(scenario()) == "suite"


def test_app_covers_requests_and_chargers():
    """Les messages des bornes et les routes asynchrones passent par le pont."""
    from fastapi.testclient import TestClient
    from app.main import app

    seen = []

    async def probe():
        seen.append(off_loop.active())

    app.add_api_route("/_probe", probe)
    try:
        TestClient(app).get("/_probe")
    finally:
        app.router.routes[:] = [r for r in app.router.routes if getattr(r, "path", "") != "/_probe"]
    assert seen == [True]


def test_slow_query_is_not_reported_as_a_freeze(slow, monkeypatch, caplog):
    monkeypatch.setattr(freeze_probe, "SLOW_QUERY_WARN_S", SLOW_S / 2)
    freeze_probe.instrument_engine(slow.kw["bind"])
    with caplog.at_level("WARNING"):
        asyncio.run(off_loop.run(_charge_point().on_authorize, id_tag="X"))
    assert "serveur non gelé" in caplog.text


def test_status_received_during_republish_wins(slow, monkeypatch):
    """Un statut reçu pendant la republication MQTT n'est pas écrasé par
    l'ancien, lu juste avant."""
    published = []

    async def publish(topic, payload, retain=True):
        published.append((topic, payload))

    monkeypatch.setattr(mqtt_bridge, "_client", object())
    monkeypatch.setattr(mqtt_bridge, "_safe_publish", publish)

    async def scenario():
        republish = off_loop.spawn(mqtt_bridge.republish_all)
        await asyncio.sleep(SLOW_S * 2.5)  # en pleine lecture
        await off_loop.run(_charge_point().on_status_notification,
                           connector_id=1, status="Preparing", error_code="NoError")
        await republish
        for t in asyncio.all_tasks() - {asyncio.current_task()}:
            t.cancel()

    asyncio.run(scenario())
    statuses = [p for t, p in published if t.endswith("connector1/status")]
    assert statuses[-1] == "Preparing" and "Available" in statuses
