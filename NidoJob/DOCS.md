# NidoJob

Le mode d'emploi complet est dans la
[documentation de NidoJob](https://github.com/nidobyte-fr/nidojob/blob/main/DOCS.md). Cette page
décrit ce qui est propre à l'add-on.

## Démarrer

1. Ouvrez NidoJob depuis le panneau latéral. Aucun mot de passe n'est demandé.
2. Créez un filtre, puis ajoutez une entreprise ou activez un site dans **Connecteurs**.
3. Cliquez sur **Collecter les annonces**.

LinkedIn interdit la lecture automatique dans ses conditions d'utilisation et peut bloquer votre
adresse IP. Vous êtes responsable du respect des conditions des sites que vous activez.

## Accès direct

Pour ouvrir la page aussi par une adresse à part, définissez **admin_password** dans la configuration de
l'add-on, puis donnez un numéro au port 8099 dans la partie **Réseau**. Sans mot de passe, l'accès direct
est refusé. Depuis Internet, passez par un proxy HTTPS.

## Notifications

Dans **Réglages**, choisissez un service `notify` de Home Assistant ou une notification dans son
interface. Elles ne concernent que la collecte automatique.

## Sauvegarde

Filtres, entreprises, annonces et suivi sont dans les sauvegardes de Home Assistant. **Réglages >
Sauvegarde** exporte aussi un fichier à importer dans une autre installation.
