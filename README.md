# Add-ons Home Assistant

Dépôt d'add-ons (apps) pour Home Assistant OS et Supervised : recharge de
véhicule électrique en OCPP, passerelle MCP pour les assistants IA, et
suivi scolaire Brightspace.

*Home Assistant add-on repository: OCPP 1.6 charging backend and simulator,
an MCP gateway for AI assistants (Claude, ChatGPT...), and a Brightspace
homework tracker.*

Présentation et captures : [OCPP Backoffice Server](https://nidobyte.fr/projets/ocpp-server.html),
[MCP Gateway](https://nidobyte.fr/projets/mcp-gateway.html),
[NidoParty](https://nidobyte.fr/projets/nidoparty.html) et
[Brightspace Agenda](https://nidobyte.fr/projets/brightspace-agenda.html).

[![Ajouter le dépôt à Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fnidobyte-fr%2Fhassio-addons)

## Installation

1. Cliquez sur le bouton ci-dessus, ou dans Home Assistant : **Paramètres >
   Modules complémentaires (Apps) > Boutique > ⋮ > Dépôts**, puis ajoutez
   `https://github.com/nidobyte-fr/hassio-addons`.
2. Rafraîchissez la boutique (**⋮ > Rechercher des mises à jour**) : les
   add-ons ci-dessous apparaissent dans la section
   « Nidobyte ».

## Add-ons

| Add-on | Description | Architectures |
|---|---|---|
| [**MCP Gateway**](MCP-Gateway/) | Un seul endpoint MCP authentifié pour Claude, ChatGPT ou tout client MCP, devant des serveurs MCP lancés dans l'add-on ou joints par le réseau. Page de gestion dans le panneau latéral, catalogue de serveurs prêts à l'emploi (Synology, Home Assistant, GitHub...). Basé sur [agentgateway](https://agentgateway.dev). Bêta. | amd64, aarch64 |
| [**OCPP Server**](OCPP-Server/) | Serveur OCPP 1.6 auto-hébergé (CSMS) : pilotage des bornes, suivi des coûts par véhicule et par tarif, programmation de charge, multi-utilisateurs, intégration Home Assistant via MQTT Discovery. Bêta. | amd64, aarch64 |
| [**MicroOcpp Simulator**](MicroOcppSimulator/) | Simule une borne OCPP 1.6 pour tester une supervision sans borne physique. | amd64, aarch64, armhf, armv7, i386 |
| [**NidoJob**](NidoJob/) | Surveille les offres d'emploi des pages d'entreprises et des sites d'emploi (Indeed, HelloWork, LinkedIn) selon vos recherches. Bêta. | amd64, aarch64 |
| [**NidoReplay**](NidoReplay/) | Replays de France TV et d'Arte et programme TV de la TNT, avec téléchargement automatique des nouveaux épisodes, rangés pour Plex, Emby ou Jellyfin. Bêta. | amd64, aarch64 |
| [**NidoParty**](NidoParty/) | Organise une fête : invités par foyer, invitations avec lien personnel, réponses, sondages, mails, SMS, budget et partage des frais. Bêta. | amd64, aarch64 |
| [**Brightspace Agenda**](Brightspace-Agenda/) | Suivi des devoirs, sessions live et ateliers pour les établissements sous Brightspace by D2L, avec panneau latéral. | amd64, aarch64 |

La documentation de chaque add-on est dans son onglet **Documentation** dans
Home Assistant, et dans le `DOCS.md` de son dossier.

## Docker sans Home Assistant

OCPP Server et MCP Gateway fonctionnent aussi en Docker seul, avec
la même image :

- **Docker Compose** : `docker-compose.yml` dans le dossier de l'application.
- **Portainer** : dans **Settings > App Templates**, indiquez l'URL
  `https://raw.githubusercontent.com/nidobyte-fr/hassio-addons/main/portainer/templates.json`.
  Elle remplace le catalogue par défaut de Portainer.

## Branches et images

- `main` : versions publiées, stables ou bêta. Une bêta a un numéro sous 1.0.0 ou
  finissant par `-beta.N`, et « (bêta) » dans son nom. Quand une app stable a une
  bêta plus récente, celle-ci a sa propre fiche à côté.
- `dev` : versions en cours de test, installables en ajoutant le dépôt avec
  l'URL `https://github.com/nidobyte-fr/hassio-addons#dev`. Il s'affiche sous le
  nom « Nidobyte (dev) » dans la boutique.

MCP Gateway, OCPP Server, NidoJob, NidoReplay et NidoParty utilisent des images multi-arch
précompilées, publiées sur GHCR (`ghcr.io/nidobyte-fr/...`) par GitHub Actions :
Home Assistant télécharge l'image au lieu de la construire.

## Contribuer

Les règles communes à toutes les apps sont dans le [cahier des charges](https://github.com/nidobyte-fr/.github/blob/main/CAHIER_DES_CHARGES.md).

## Licence

[MIT](LICENSE)
