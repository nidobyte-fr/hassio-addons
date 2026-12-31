# NidoReplay

Le mode d'emploi complet est dans la
[documentation de NidoReplay](https://github.com/nidobyte-fr/nidoreplay/blob/main/DOCS.md). Cette page
décrit ce qui est propre à l'add-on.

## Démarrer

1. Ouvrez NidoReplay depuis le panneau latéral. Aucun mot de passe n'est demandé.
2. Dans **Réglages**, choisissez le dossier de vos séries, dans `/media` ou `/share`. Un partage réseau
   ajouté dans **Paramètres > Système > Stockage** y apparaît aussi.
3. Dans **Replays** ou **Programme TV**, choisissez un programme à télécharger ou à suivre.

## Accès direct

Pour ouvrir la page aussi par une adresse à part, définissez **admin_password** dans la configuration de
l'add-on, puis donnez un numéro au port 8099 dans la partie **Réseau**. Sans mot de passe, l'accès direct
est refusé. Depuis Internet, passez par un proxy HTTPS.

## Notifications et MQTT

Dans **Réglages > Notifications**, choisissez ce que reçoit chaque téléphone. Le broker MQTT annoncé par
Home Assistant est utilisé tout seul.

## Sauvegarde

Abonnements, historique et réglages sont dans les sauvegardes de Home Assistant. Vos vidéos n'y sont pas.
