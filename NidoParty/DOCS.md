# NidoParty

Le mode d'emploi complet est dans la
[documentation de NidoParty](https://github.com/nidobyte-fr/nidoparty/blob/main/DOCS.md). Cette page
décrit ce qui est propre à l'add-on.

## Démarrer

1. Ouvrez NidoParty depuis le panneau latéral et créez votre fête. Aucun mot de passe n'est demandé.
2. Dans votre proxy inverse, créez un nom en HTTPS dirigé vers le port 8098 de Home Assistant : ce sont
   les pages des invités, les seules à ouvrir depuis Internet.
3. Dans **Réglages > Application**, indiquez ce nom comme adresse publique.
4. Dans **Invités**, ajoutez vos foyers, puis essayez avec votre propre numéro ou adresse.

## Accès direct

Pour ouvrir la page de l'organisateur aussi par une adresse à part, définissez **admin_password** dans la
configuration de l'add-on, puis donnez un numéro au port 8099 dans la partie **Réseau**. Sans mot de passe,
l'accès direct est refusé. Gardez ce port sur votre réseau ; depuis Internet, passez par un proxy HTTPS.

## Sauvegarde

Fêtes, invités et réglages sont dans les sauvegardes de Home Assistant, avec les mots de passe de messagerie
et de SMS : protégez-les.

## Changer d'add-on

L'ancien add-on `nidofete`, et les catalogues « Nidobyte » et « Nidobyte (dev) », sont pour Home Assistant des
add-ons différents. Pour passer de l'un à l'autre, suivez
[Venir de l'ancien add-on](https://github.com/nidobyte-fr/nidoparty/blob/main/DOCS.md#venir-de-lancien-add-on).
