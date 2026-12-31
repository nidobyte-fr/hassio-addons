# Cahier des charges Nidobyte

Règles communes à toutes les apps de ce dépôt, nouvelles ou existantes. Une app existante s'aligne à sa prochaine version ; les écarts connus sont dans [.github/ecarts.txt](.github/ecarts.txt). Tout autre écart est justifié dans la documentation de l'app.

Les serveurs MCP suivent les règles de [mcp-bundles](https://github.com/nidobyte-fr/mcp-bundles/blob/main/GUIDELINES.md). MicroOcpp Simulator, projet tiers repris tel quel, n'est concerné que par les §1, 4 et 9.

## 1. Nommage

| Élément | Règle | Exemple |
|---|---|---|
| Nom affiché | choisi au cas par cas, validé par le mainteneur | NidoReplay |
| Identifiant | minuscules, sans accent ni espace, **définitif** | `nidoreplay` |
| Dossier | nom sans accent | `NidoReplay/` |
| Image | identifiant | `ghcr.io/nidobyte-fr/nidoreplay` |
| Variables | identifiant en majuscules + `_` | `NIDOREPLAY_PASSWORD` |
| Workflow | `<dossier en minuscules>-build.yml` | `nidoreplay-build.yml` |

L'identifiant ne change jamais : Home Assistant y attache l'installation et ses données. Les apps antérieures à ces règles gardent leurs noms.

## 2. Fichiers obligatoires

`config.yaml`, `Dockerfile`, `run.sh`, `docker-compose.yml`, `README.md`, `DOCS.md`, `CHANGELOG.md`, `icon.png`, `logo.png`, `translations/fr.yaml` et `en.yaml`, `tests/`.

## 3. Versions

- `MAJEUR.MINEUR.CORRECTIF`. Une nouvelle app démarre en `0.1.0` ; `1.0.0` seulement après un usage réel.
- La version de référence est celle du `config` de l'app. Un test échoue si une copie diffère (code, cache PWA, Compose, catalogue).
- Le numéro monte quand la version est prête à publier. Une version publiée n'est jamais modifiée : on en publie une nouvelle.
- Les changements sont regroupés : pas une version par demande. Le mainteneur décide quand publier ; d'ici là, ils s'accumulent sur la branche de travail, sans changer le numéro.
- Une correction, une retouche ou un petit ajout monte le `CORRECTIF`. Le `MINEUR` est réservé aux ajouts importants, qui changent l'usage de l'app.
- Chaque version a son entrée dans `CHANGELOG.md`, écrite pour l'utilisateur. Un changement incompatible est annoncé en premier, avec la marche à suivre.

## 4. Branches et publication

`main` rend public une version stable ; `dev` sert au développement et aux tests.

| | `dev` | `main` |
|---|---|---|
| Rôle | développement et tests | versions publiques, stables ou bêta |
| Accès | poussée après accord | pull request, jamais en avance sur `dev` |
| Nom du catalogue (`repository.json`) | « Nidobyte (dev) » | « Nidobyte », vérifié par le garde-fou |
| Image GHCR | `<version>` | aucune nouvelle construction |
| Docker Hub | rien | `<version>` et `latest` |

- Une app passe par trois états :
  - **Expérimentale** : seulement sur `dev`. `stage: experimental` et une ligne dans `.github/dev-only.txt`, qui bloque son arrivée sur `main`.
  - **Bêta** : sur `main` après un usage réel et l'accord du mainteneur, qui retire sa ligne de `dev-only.txt`. Elle garde `stage: experimental`, seul libellé que Home Assistant propose, et la mention « Bêta » dans le README. L'image vient de GHCR.
  - **Stable** : `stage: experimental` retiré, puis Portainer, Docker Hub et le site.
- Sur `dev`, chaque app se reconnaît :
  - dans `config.yaml`, `name` et `panel_title` finissent par « (dev) », et `environment` contient `NIDOBYTE_BRANCH: "dev"` ;
  - dans sa page, un repère « DEV » près du nom et dans À propos, affiché si `NIDOBYTE_BRANCH` vaut `dev`. L'image est la même sur les deux branches.
  - Ces repères sont retirés dans la pull request vers `main` ; le garde-fou les refuse.
- Les tests tournent dans le workflow et bloquent la publication.
- Images `amd64` et `aarch64`, construites par GitHub Actions, jamais sur la machine de l'utilisateur.

## 5. Référencement

| Catalogue | Expérimentale | Bêta | Stable |
|---|---|---|---|
| Boutique Home Assistant | sur `dev` | sur `main` | sur `main` |
| README du dépôt | mention « Expérimental » | mention « Bêta » | oui |
| `docker-compose.yml` | oui | oui | oui |
| Portainer (`portainer/templates.json`) | non | non | oui |
| Docker Hub et sa page (`dockerhub/<identifiant>.md`) | non | non | oui |
| Paquet DSM | non | non | quand il existera |
| Site nidobyte.fr | non | à décider, avec la mention « Bêta » | oui |

Première publication sous GHCR : passer le paquet en **public**, sinon l'installation est refusée (erreur 401).

## 6. Home Assistant ou Docker : une seule image

L'app est dans Home Assistant si `SUPERVISOR_TOKEN` existe.

| | Home Assistant | Docker seul |
|---|---|---|
| Page web | ingress, ou port avec le mot de passe choisi dans les options | port mappé et mot de passe obligatoire |
| Réglages | options de l'add-on | variables d'environnement |
| MQTT | broker du Supervisor | broker à indiquer, sinon désactivé |
| Fonctions propres à Home Assistant | disponibles | masquées dans l'interface |

- Dans Home Assistant, une requête d'ingress (venant de `172.30.32.2`) ne demande pas de mot de passe : l'utilisateur est déjà identifié. Toute autre adresse passe par le mot de passe.
- En Docker, l'adresse d'ingress n'est jamais considérée comme sûre.
- Les liens de la page sont relatifs, pour fonctionner derrière ingress et derrière un proxy.
- L'app fonctionne sans MQTT et sans Home Assistant.

## 7. Ports

- La page écoute sur `8099` dans le conteneur.
- Dans Home Assistant, ce port est déclaré mais fermé par défaut (`8099/tcp: null`) ; l'utilisateur peut l'ouvrir dans la configuration réseau de l'add-on.
- Le mot de passe de cet accès est l'option `admin_password`. Port ouvert sans mot de passe : l'accès direct est refusé avec un message qui dit quoi faire, ingress continue de fonctionner.
- Un port n'est ouvert par défaut que pour ce qui ne peut pas passer par ingress (borne, client MCP, invités).
- Chaque port est décrit dans `ports_description`.
- En Docker, chaque app a son port d'hôte par défaut, modifiable par l'utilisateur :

| App | Page (hôte) | Autre port |
|---|---|---|
| MCP Gateway | 8099 | 8780 (MCP) |
| OCPP Server | 8000 | le même (bornes) |
| NidoJob | 8101 | |
| NidoReplay | 8102 | |
| NidoParty | 8103 | 8098 (invités) |
| Prochaine app | 8104 | |

## 8. Secrets et sécurité

- Pas de mot de passe par défaut : absent, l'app refuse l'accès et dit quoi faire.
- Un secret est déclaré `password` dans le schéma ; il n'apparaît ni dans les journaux, ni dans l'interface, ni dans une réponse d'API.
- Accès par mot de passe : 10 échecs en 5 minutes bloquent la connexion, comparaison en temps constant, requêtes venues d'un autre site refusées.
- Aucun secret dans le dépôt ; ceux des workflows sont dans les secrets GitHub, limités à la tâche.
- `hassio_api`, `homeassistant_api` et `map` seulement si une fonction en a besoin.
- La documentation prévient qu'un accès depuis Internet passe par un proxy HTTPS.
- Tout téléchargement d'une adresse fournie par l'utilisateur refuse par défaut les adresses du réseau local.

## 9. Données

- Tout ce qui doit survivre est dans `/data`.
- Une mise à jour migre les données seule, sans perte ; la migration est testée.
- Une suppression de données demande une confirmation.
- La documentation dit quoi sauvegarder.

## 10. Interface

- En-tête : nom de l'app, **version**, bouton **jour/nuit**, bouton de **langue** français/anglais, **lien GitHub**, bouton **(i) À propos**.
- À propos : version, auteur (© Nidobyte), licence, code source, bibliothèques utilisées avec leur licence. Le copyright et la licence sont rappelés en bas de page.
- Toute l'interface existe dans les deux langues, messages d'erreur compris.
- Langue et thème de l'appareil par défaut ; le choix fait avec les boutons est mémorisé.
- Utilisable sur téléphone et dans le panneau latéral de Home Assistant.
- Sur téléphone, les onglets sont fixés en bas de l'écran, en icônes, avec ou sans libellé court dessous. Sans libellé, le nom de l'onglet reste donné aux lecteurs d'écran. Ils restent en haut sur un écran large.
- Libellés clairs, états vides expliqués, erreurs qui disent quoi faire.
- L'interface ne parle que de ce que l'app fait elle-même.
- L'interface (scripts, styles, polices, icônes) est servie par l'app, sans appel à un service externe. Les images de contenu venant d'une source que l'app consulte peuvent être chargées par le navigateur, si la page reste utilisable sans elles.
- Favicon : l'icône de l'app, servie par l'app.
- Installable sur un téléphone (PWA) quand la page est accessible directement : manifeste, icônes de 192 et 512 px dont une adaptable (`maskable`), couleur de la barre assortie au thème. Le manifeste et les icônes sont servis sans connexion.
- Dans les pages de l'app, le type de champ suit la valeur attendue : champ numérique pour un nombre, liste déroulante, cases ou boutons pour un choix parmi des valeurs connues, champ de date ou d'heure pour une date ou une heure, texte libre seulement quand la réponse est ouverte. Sur téléphone, le clavier adapté s'ouvre. Un nombre indique son unité et, si possible, ses limites, que le serveur vérifie aussi. Même principe pour les options de l'add-on.
- Accessibilité de base : contrastes, clavier, libellés des champs.

## 11. Textes, code et qualité

- Documentation et changelog en français, sans tiret cadratin. Une phrase en anglais dans le README et sur Docker Hub.
- Aucune référence à une installation personnelle, à une personne ou à une conversation.
- README et notes courts, sans information périmée. Licence MIT ; projets repris cités avec leur licence.
- Dépendances à version fixée, suivies par Dependabot.
- Avant toute poussée : syntaxe, tests complets, essai de démarrage dans les deux modes.
- Journaux sur la sortie standard, niveau réglable (`log_level`), version affichée au démarrage.
- `HEALTHCHECK` dans l'image.

## 12. Liste de contrôle d'une nouvelle app

- [ ] Nom et identifiant validés par le mainteneur
- [ ] Fichiers du §2, version `0.1.0`, `stage: experimental`, ligne dans `dev-only.txt`
- [ ] Trois accès testés : ingress, port et mot de passe dans Home Assistant, port et mot de passe en Docker
- [ ] Port d'hôte réservé dans la table du §7
- [ ] En-tête conforme au §10
- [ ] Workflow : tests, image de test démarrée, publication depuis `dev`
- [ ] Paquet GHCR public, installation essayée
- [ ] Passage en bêta sur `main` : accord du mainteneur, usage réel, ligne retirée de `dev-only.txt`, « Bêta » dans le README
- [ ] Passage en stable : `stage: experimental` retiré, Portainer, Docker Hub et site
