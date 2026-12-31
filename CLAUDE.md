# Consignes pour travailler sur ce dépôt

Avant toute création ou modification d'app, lire le [cahier des charges](https://github.com/nidobyte-fr/.github/blob/main/CAHIER_DES_CHARGES.md) et s'y conformer. En cas de désaccord entre une demande et ce document, le signaler au mainteneur avant de coder.

- Ce dépôt est le catalogue des add-ons. Une app qui a son propre dépôt n'a ici que sa fiche : son code se modifie là-bas.
- Travailler sur `dev`. `main` ne reçoit que des pull requests, avec l'accord du mainteneur.
- Avant de pousser : tests de l'app, puis `python3 .github/scripts/conformity.py`.
- Une app modifiée résorbe si possible ses écarts listés dans `.github/ecarts.txt`, et retire les lignes corrigées. Ne pas y ajouter d'écart sans accord.
- Nouvelle app : suivre la liste de contrôle à la fin du cahier des charges.
- Textes en français, sans tiret cadratin, sans référence à une installation personnelle ni à une conversation.
