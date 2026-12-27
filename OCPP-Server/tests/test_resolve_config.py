"""Configuration de démarrage : add-on Home Assistant ou Docker seul."""
import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import resolve_config as rc  # noqa: E402


@pytest.mark.parametrize("password", ["", "admin", "changeme"])
def test_docker_refuse_mot_de_passe_absent_ou_par_defaut(password):
    with pytest.raises(SystemExit):
        rc.options_from_env({"OCPP_ADMIN_PASSWORD": password})


def test_docker_sans_broker_desactive_mqtt():
    assert rc.options_from_env({"OCPP_ADMIN_PASSWORD": "un-secret"})["mqtt_enabled"] is False


def test_docker_reprend_les_variables_mqtt():
    options = rc.options_from_env({"OCPP_ADMIN_PASSWORD": "un-secret", "MQTT_HOST": "broker", "MQTT_PORT": "1884",
                                   "MQTT_USERNAME": "u", "MQTT_PASSWORD": "p"})
    assert options["mqtt_enabled"] is True
    assert (options["mqtt_host"], options["mqtt_port"]) == ("broker", "1884")
    assert (options["mqtt_username"], options["mqtt_password"]) == ("u", "p")


def test_docker_mqtt_actif_sans_hote_est_une_erreur():
    with pytest.raises(SystemExit):
        rc.options_from_env({"OCPP_ADMIN_PASSWORD": "un-secret", "MQTT_ENABLED": "true"})


def test_addon_reconnu_par_le_jeton(monkeypatch):
    monkeypatch.setenv("SUPERVISOR_TOKEN", "x")
    assert rc.is_addon()


def test_run_sh_s_arrete_sur_une_erreur_de_configuration(tmp_path):
    """La forme utilisée par run.sh propage l'échec, contrairement à eval "$(...)"."""
    script = 'set -e; config="$(exit 1)"; eval "$config"; echo demarre'
    assert "demarre" not in subprocess.run(["sh", "-c", script], capture_output=True, text=True).stdout
