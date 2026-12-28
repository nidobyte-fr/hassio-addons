#!/bin/sh
# Essai d'installation Docker d'une app (voir docker-install.yml).
set -eu

app=$1
secret="essai-$(date +%s)"
cd "$app"

code() { curl -s -o /dev/null -w '%{http_code}' "$@" || true; }
expect() {
    if [ "$2" != "$3" ]; then echo "::error::$app : $1, attendu $2, obtenu $3"; exit 1; fi
    echo "ok : $1 ($3)"
}
ready() {
    for _ in $(seq 60); do [ "$(code "$1")" != 000 ] && return 0; sleep 1; done
    echo "::error::$app ne répond pas sur $1"; exit 1
}

case $app in
MCP-Gateway)
    password=MCPGW_UI_PASSWORD broker=MCPGW_MQTT_HOST url=http://localhost:8099/
    page() { code -u "x:$1" "$url"; } ;;
OCPP-Server)
    password=OCPP_ADMIN_PASSWORD broker=MQTT_HOST url=http://localhost:8000/admin
    page() { code -d "username=admin" --data-urlencode "password=$1" http://localhost:8000/api/auth/login; } ;;
*) echo "App inconnue : $app"; exit 1 ;;
esac

if docker compose config -q 2>/dev/null; then echo "::error::$app : le Compose accepte un mot de passe absent"; exit 1; fi
echo "ok : mot de passe exigé par le Compose"

export "$password=$secret"
# L'image de cette version peut être encore en construction.
for _ in $(seq 40); do docker compose pull -q && break; sleep 20; done
docker compose up -d
ready "$url"
expect "mauvais mot de passe refusé" 401 "$(page faux)"
expect "bon mot de passe accepté" 200 "$(page "$secret")"
sudo ls data | sort > /tmp/avant
[ -s /tmp/avant ] || { echo "::error::$app n'écrit rien dans data"; exit 1; }

docker compose down
docker network create essai >/dev/null
printf 'listener 1883\nallow_anonymous true\n' > /tmp/mosquitto.conf
docker run -d --name broker -p 1883:1883 -v /tmp/mosquitto.conf:/mosquitto/config/mosquitto.conf:ro eclipse-mosquitto:2 >/dev/null
export "$broker=$(ip -4 route get 1 | sed -n 's/.*src \([0-9.]*\).*/\1/p')"
docker compose up -d
ready "$url"
expect "accès conservé après recréation" 200 "$(page "$secret")"
sudo ls data | sort | comm -23 /tmp/avant - | grep . && { echo "::error::$app a perdu des données"; exit 1; }
echo "ok : données conservées"
mqtt() {
    # Sans borne, OCPP-Server n'a rien à publier : on vérifie sa connexion.
    if [ "$app" = OCPP-Server ]; then docker logs ocppserver 2>&1 | grep "Connecté au broker MQTT"
    else docker exec broker mosquitto_sub -t 'homeassistant/#' -C 1 -W 5 -F '%t'; fi
}
for i in $(seq 12); do mqtt && break; [ "$i" = 12 ] && { echo "::error::$app : MQTT ne fonctionne pas"; exit 1; }; sleep 5; done
echo "ok : MQTT"
