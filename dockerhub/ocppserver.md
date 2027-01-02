# OCPP Backoffice Server

**Bêta** : en usage réel, peut encore changer.

Serveur OCPP 1.6 auto-hébergé (CSMS) pour piloter une ou plusieurs bornes de recharge : démarrage et arrêt à distance, coûts par véhicule et par tarif, programmation, multi-utilisateurs, MQTT.

*Self-hosted OCPP 1.6 charging station management system, with MQTT and Home Assistant discovery. The interface is in French.*

## Démarrage rapide

```
docker run -d --name ocppserver --restart unless-stopped \
  -e OCPP_ADMIN_PASSWORD=un-mot-de-passe-long \
  -p 8000:8000 \
  -v ocppserver-data:/data \
  nidobyte/ocppserver:latest
```

- Interface : `http://<hôte>:8000/admin`, compte `admin`
- Bornes : `ws://<hôte>:8000/ocpp/<id_borne>`

`OCPP_ADMIN_PASSWORD` est obligatoire ; `admin` et `changeme` sont refusés. Pour un accès depuis Internet, placez le port 8000 derrière un proxy HTTPS.

MQTT est facultatif : `MQTT_HOST`, `MQTT_PORT`, `MQTT_USERNAME`, `MQTT_PASSWORD`. Avec le broker de Home Assistant, les entités y apparaissent automatiquement.

## Étiquettes

- `latest` : dernière version stable
- `<version>` : une version précise

Architectures : `amd64`, `arm64`.

## Liens

- [Documentation](https://github.com/nidobyte-fr/hassio-addons/blob/main/OCPP-Server/DOCS.md)
- [docker-compose.yml](https://github.com/nidobyte-fr/hassio-addons/blob/main/OCPP-Server/docker-compose.yml)
- [Signaler un problème](https://github.com/nidobyte-fr/hassio-addons/issues)

Disponible aussi en add-on Home Assistant.
