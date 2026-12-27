#!/bin/sh
set -e

mkdir -p /data
# En deux temps : avec eval "$(...)", une erreur de configuration serait ignorée.
config="$(python3 /opt/ocpp-server/resolve_config.py)"
eval "$config"

echo "[OCPP Backoffice] Démarrage sur le port 8000..."
cd /opt/ocpp-server
exec python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000
