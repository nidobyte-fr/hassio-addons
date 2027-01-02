# MCP Gateway

**Bêta** : en usage réel, peut encore changer.

Un seul point d'accès MCP, authentifié, pour Claude, ChatGPT ou tout client MCP, devant plusieurs serveurs MCP. Gestion par une page web.

*One authenticated MCP endpoint for Claude, ChatGPT or any MCP client, in front of several MCP servers.*

## Démarrage rapide

```
docker run -d --name mcp-gateway --restart unless-stopped \
  -e MCPGW_UI_PASSWORD=un-mot-de-passe-long \
  -p 8780:8780 -p 8099:8099 \
  -v mcp-gateway-data:/data -v mcp-gateway-config:/config \
  nidobyte/mcp-gateway:latest
```

- Page de gestion : `http://<hôte>:8099` (nom d'utilisateur libre, mot de passe choisi)
- Endpoint MCP : `http://<hôte>:8780/mcp`

`MCPGW_UI_PASSWORD` est obligatoire : sans lui, la page refuse tout accès. Elle est en HTTP simple : gardez le port 8099 sur votre réseau ou placez-le derrière un proxy HTTPS.

## Étiquettes

- `latest` : dernière version stable
- `<version>` : une version précise

Architectures : `amd64`, `arm64`.

## Liens

- [Documentation](https://github.com/nidobyte-fr/hassio-addons/blob/main/MCP-Gateway/DOCS.md)
- [docker-compose.yml](https://github.com/nidobyte-fr/hassio-addons/blob/main/MCP-Gateway/docker-compose.yml)
- [Signaler un problème](https://github.com/nidobyte-fr/hassio-addons/issues)

Disponible aussi en add-on Home Assistant.
