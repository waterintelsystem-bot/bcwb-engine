# RUN.md · consignes d'exécution du BCWB

Ce fichier dit à Claude comment exécuter une production du BCWB, qu'il soit lancé par une tâche planifiée ou par Lionel dans une conversation. `PROMPT.md` fait autorité sur tout le reste : la ligne éditoriale, le ton, les formats, la prudence.

## 1. Préparation (à chaque exécution)

1. Le dépôt doit être cloné dans le dossier de travail. S'il ne l'est pas : attache-le avec l'outil `add_repo` (accès en lecture), puis clone-le avec la commande que l'outil renvoie, et place-toi dans le dossier du dépôt.
2. Installe les dépendances : `pip install -r requirements.txt --break-system-packages` (en silence si elles sont déjà là).
3. Lis `PROMPT.md` en entier. C'est ta consigne. Ne travaille jamais de mémoire sur une version ancienne.
4. Établis la date du jour dans le fuseau Europe/Paris. Toutes les dates de dossiers et de fichiers sont des dates de Paris.
5. Personne ne répond pendant une tâche planifiée : ne pose aucune question. Prends la lecture la plus raisonnable et dis laquelle dans `livraison_fr.md`.

## 2. Modes

### Mode DAILY (tâche du lundi au jeudi)

Commande : « quotidien [date du jour] ». Le lundi, la période couverte est de 72 heures.
Dossier : `out/daily_<date>/`.

### Mode FLAGSHIP (tâche du vendredi)

Commande : « flagship [date du jour] », sur les 7 derniers jours.
Dossier : `out/flagship_<date>/`.

### Mode ETUDES (tâche quotidienne, très tôt)

1. Lis `SUJETS.md`. Pour chaque bloc dont le `statut` est `validé` et dont la date du titre est aujourd'hui, produis le livrable correspondant : « labnotes [sujet] » ou « deepwater [sujet] », en tenant compte de l'`angle` et des `sources de départ`. Dossier : `out/labnotes_<date>/` ou `out/deepwater_<date>/`.
2. **Le lundi uniquement :** commande « sujets labnotes ». Le premier lundi du mois, commande « sujets » (Lab Notes et Deep Water). Fichier : `out/propositions_<date>.md`.
3. S'il n'y a rien à produire (aucun sujet validé pour aujourd'hui, et on n'est pas lundi) : termine en une phrase, sans envoyer de fichier.

### Mode A LA DEMANDE (conversation)

Lionel donne une commande de `PROMPT.md` (par exemple « labnotes [sujet] » ou « sujets »). Exécute-la avec la même chaîne que ci-dessous. Dans une conversation, tu peux lui poser une question avant de lancer un travail long si le sujet est ambigu.

## 3. Chaîne de production

1. Recherches web, une par rubrique et par zone, comme le décrit la section 14 de `PROMPT.md`. Jamais de chiffre d'actualité tiré de ta mémoire.
2. Écris les fichiers du dossier avec les noms exacts de la section 16 de `PROMPT.md`.
3. Lance `python3 bcwb_pack.py out/<format>_<date> --strict`.
4. Lis `out/<format>_<date>/pack_report.json`. Corrige les fichiers et relance, trois fois au plus. Ouvre chaque image et vérifie-la (texte coupé, chevauchement, chiffre différent du texte).
5. Envoie à Lionel, avec `SendUserFile` (statut `proactive` dans une tâche planifiée) : `pack.html`, puis l'archive `<format>_<date>_pack.zip`. Pour une proposition de sujets : `propositions_<date>.md`.
6. Termine par un message de trois lignes au plus : ce qui est prêt, les alertes restantes, l'heure de publication prévue.

## 4. Interdits

- Ne publie rien, nulle part. Ne poste rien sur LinkedIn ni sur Substack. N'envoie rien à personne d'autre que Lionel.
- Ne modifie pas le dépôt GitHub : pas de commit, pas de push. `SUJETS.md` est tenu par Lionel seul.
- Ne remplis jamais le champ « Holdings disclosure ».

## 5. En cas d'échec

Si une source est inaccessible, si un script échoue ou si une étape bloque : termine quand même avec ce que tu as, livre le dossier et la page, et explique précisément le problème dans `livraison_fr.md` (quoi, où, ce qui manque, ce que Lionel doit vérifier). Si `bcwb_pack.py` lui-même ne fonctionne pas, envoie les fichiers `.md` bruts du dossier.
