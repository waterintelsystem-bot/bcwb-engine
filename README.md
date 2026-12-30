# bcwb-engine · mode d'emploi

Le moteur du Blue Contrarian Water Brief. Il fait la veille, les recherches, le sourcing, la rédaction et les visuels, et te livre chaque matin une page prête à coller. La relecture, la validation et la publication sur LinkedIn et Substack restent à toi.

## Ce que contient le dépôt

| Fichier | Rôle | Tu le modifies ? |
| --- | --- | --- |
| `PROMPT.md` | La consigne éditoriale complète (V7.6) | Oui, quand tu fais évoluer la ligne |
| `PROGRAMME.md` | Le programme de ta formation : 5 pistes, 100 fondamentaux, dans l'ordre | Oui, pour ajouter ou réordonner des fondamentaux |
| `RUN.md` | Comment Claude exécute une production | Rarement |
| `SUJETS.md` | Ancienne file des sujets, lue en secours (la file vit dans le centre de contrôle) | Rarement |
| `bcwb_visuals.py` | Fabrique les images et le carrousel | Non |
| `bcwb_pack.py` | Fabrique la page prête à coller, les contrôles et les données du centre | Non |
| `bcwb_center.py` | Prépare le pack pour le centre de contrôle (images, document) | Non |
| `templates/` | Un JSON de visuels modèle et une édition exemple (données fictives) | Non |
| `fonts/` | La police Inter (licence libre OFL, jointe) | Non |
| `fred_data.py`, `data/fred/`, `.github/workflows/fred.yml` | Relève chaque matin 8 séries officielles FRED (taux, changes, inflation), sans clé. Lancement manuel : onglet Actions, « FRED data » | Non |
| `requirements.txt`, `.gitignore` | Technique | Non |

## 1. Mise en place (une seule fois, environ 15 minutes)

**Étape 1, le compte.** Si tu n'as pas de compte GitHub, crée-le sur github.com.

**Étape 2, le dépôt.** Sur GitHub, crée un nouveau dépôt :
- nom : `bcwb-engine` ;
- visibilité : **Private** (privé, obligatoire : le prompt est ton savoir-faire) ;
- ne coche aucune option d'initialisation (pas de README, pas de licence).

**Étape 3, les fichiers.**
1. Décompresse `bcwb-engine.zip` sur ton ordinateur.
2. Sur la page du dépôt vide, choisis de téléverser des fichiers existants (« uploading an existing file »).
3. Ouvre le dossier décompressé, sélectionne **tout son contenu** (fichiers et sous-dossiers `fonts`, `templates`), et glisse-le dans la fenêtre. Ne glisse pas le dossier lui-même, sinon tout se retrouve un niveau trop bas.
4. Valide avec « Commit changes ».

Le fichier `.gitignore` est masqué par le Finder (sur Mac, Cmd + Maj + point pour l'afficher). S'il manque, ce n'est pas grave.

**Étape 4, l'accès pour Claude.** Dans les réglages de Claude, rubrique des connecteurs, connecte GitHub et autorise l'accès au dépôt `bcwb-engine`. Si GitHub te demande de choisir entre tous les dépôts et une sélection, une sélection avec `bcwb-engine` suffit.

**Étape 5, les tâches planifiées.** Donne-moi le nom complet du dépôt (`ton-pseudo/bcwb-engine`) dans la conversation. Je mets à jour ta tâche « BCWB · édition du jour » et je crée les deux autres.

## 2. Les tâches planifiées

| Tâche | Quand (heure de Paris) | Ce qu'elle fait |
| --- | --- | --- |
| BCWB · Daily | lundi au jeudi, 19 h 47 | The Daily (envoi à 8 h Sydney, 22 h Paris en hiver européen), le post actu du lendemain, le post australien le jeudi |
| BCWB · Flagship | vendredi, 4 h 15 | The Flagship, la newsletter LinkedIn du samedi, le post du vendredi, deux Notes |
| BCWB · Études | lundi au vendredi, 3 h 40 | Les Lab Notes, Deep Water Reports et Water Company Files validés pour le jour ; les packs questions des Files validés ; le lundi, les propositions de sujets (dont trois sociétés pour le File) ; le lundi et le jeudi, un rappel s'il manque un sujet validé ou si les questions d'un File ne sont pas envoyées |
| BCWB · Kit & demandes | dimanche, 17 h 47, et à la demande depuis le centre | Le kit de posts de la semaine ; toute commande lancée depuis l'onglet Lancer du centre |

Chaque exécution s'arrête au brouillon. Rien n'est publié, rien n'est envoyé à personne. Tu reçois une notification quand c'est prêt.

## 3. Le centre de contrôle

Tout se pilote depuis l'artefact **Centre BCWB** (lien dans `RUN.md`) :

- **Cette semaine** : ce que le calendrier prévoit chaque jour, et ce qui est prêt.
- **Packs prêts à coller** : chaque production, avec un bouton Copier par morceau, les images et le carrousel PDF à télécharger.
- **Sujets** : les propositions du lundi, à valider avec leur date de production ; ajout de tes propres sujets.
- **Lancer** : kit de posts pour une période, Lab Notes ou Deep Water sur un sujet, propositions, Daily ou Flagship à une date.
- **Tâches** : état, prochaine exécution, lancement immédiat, pause et reprise.

À la première ouverture, la page te demande d'autoriser l'accès à tes tâches planifiées : accepte, c'est ce qui permet les boutons Lancer et Pause.

## 4. Au quotidien

1. À la notification, ouvre la session et télécharge `pack.html`. Ouvre-le dans ton navigateur (ordinateur ou téléphone).
2. Lis d'abord **Checks**, en haut : les contrôles automatiques (longueurs, mots bannis, tirets, formules qui pourraient passer pour un conseil, images manquantes). Puis la **note de livraison** en bas de page. Le **cours** du jour est aussi dans la page, mais il se lit mieux dans l'onglet **Formation** du centre (quiz interactif, révisions).
3. **Substack** : bouton Copier sur le titre, puis le sous-titre, puis la partie 1. Insère le paywall de Substack, puis colle la partie 2. Les cadres orange marquent où va chaque image : supprime la ligne `[Image : …]` et insère l'image du même nom (rubrique Visuels de la page). Programme l'envoi à l'heure indiquée dans la note de livraison (8 h à Sydney : 22 h Paris en hiver européen, 23 h ou minuit selon les changements d'heure).
4. **LinkedIn** : chaque post se colle tel quel, en texte brut. Le premier commentaire (avec le lien) se colle juste après la publication. Pour un carrousel, télécharge le PDF depuis la page et ajoute-le comme document au post. La newsletter du samedi se colle comme un article.
5. **Substack Notes** : une par jour, à coller telle quelle.

L'archive zip contient tout : les fichiers sources, les images, le PDF du carrousel et la page.

## 4 bis. Ta formation

Chaque contenu arrive avec **son cours** en français (`cours_fr.md`), qui remplace l'ancien brief : la leçon tirée du contenu (d'où viennent les données, à quoi elles servent, qui s'en sert ; les approches finance, hydrologie, droit et histoire ; l'atelier d'écriture), **un fondamental** du programme (`PROGRAMME.md`), un cas pratique avec corrigé, les questions qu'on pourrait te poser, les points de vigilance, un glossaire et un quiz. Compte 20 à 30 minutes par jour ouvré.

Le programme a cinq pistes, une par jour : lundi ressource et technologies (R), mardi finance de l'eau (F), mercredi droit, normes et histoire (L), jeudi marchés (M), vendredi écriture et métier de média (E). Chaque cours prend le premier fondamental de la piste du jour qui n'a pas encore été fait ; la collection `concepts` du centre garde la trace de ce qui a été enseigné, pour que rien ne soit expliqué deux fois.

Dans le centre, onglet **Formation** : le dernier cours, l'avancement des cinq pistes, tous tes cours (filtres, recherche), l'index des notions, le quiz de chaque cours et la **révision** du jour (les questions reviennent 1, 3, 7, 16 puis 35 jours après une bonne réponse, le lendemain après une erreur). Tu peux aussi demander un cours sur n'importe quelle question, ou te faire enseigner un fondamental en avance.

## 4 bis. The Water Company File (V7.8)

Chaque jeudi à 7 h Sydney (mercredi soir à Paris), une étude complète d'une société de l'eau, cotée et non cotée en alternance. Le circuit :

1. Le lundi, la tâche Études propose trois sociétés dans l'onglet Sujets du centre. Tu en valides une pour un mercredi.
2. La nuit suivante, elle prépare le **pack questions** : un e-mail en anglais à envoyer toi-même à la société, avec la date limite de réponse. Tu l'envoies, puis tu notes dans l'onglet Sujets la date d'envoi.
3. Quand la société répond, colle sa réponse dans l'onglet Sujets. Sans réponse, l'étude part quand même, avec la mention « did not respond by ».
4. Le mercredi à 3 h 40, l'équipe (analystes, rédacteur, vérificateur indépendant, contrôle conformité) produit le File, son annexe Excel, son carrousel et ton cours. Tu relis, tu joins l'annexe à la partie payante sur Substack et tu programmes.

Avant le lancement, approuve `POLITIQUE_EDITORIALE.md` (la politique d'indépendance et de conflits d'intérêts) et fais valider le cadre par un avocat australien et un avocat américain (`PROMPT.md`, section 15).

## 5. Valider un sujet de Lab Notes ou de Deep Water Report

Depuis la V7.2, valide dans l'onglet **Sujets** du centre : choisis la date, clique sur Valider. La méthode ci-dessous, par `SUJETS.md`, reste possible en secours.

Le lundi, tu reçois `propositions_<date>.md` avec trois sujets prêts à copier.

1. Sur github.com (ou l'appli GitHub sur ton téléphone), ouvre `SUJETS.md` dans ton dépôt, puis le crayon pour le modifier.
2. Colle le bloc du sujet retenu sous « File ». Change `statut: proposé` en `statut: validé`. Ajuste la date du titre : c'est le jour de production (un mardi pour une Lab Notes publiée le mercredi).
3. Valide avec « Commit changes ».

La tâche Études produira le livrable ce jour-là, à 3 h 40.

Pour imposer **ton** sujet, écris un bloc au même format avec `statut: validé`. Seule la ligne `sujet` est obligatoire. Après publication, passe le statut à `publié`.

## 6. Lancer une production à la demande

Le plus simple : l'onglet **Lancer** du centre. Depuis une conversation, la méthode ci-dessous marche toujours.

Dans une nouvelle conversation Claude, colle (en remplaçant le pseudo et la commande) :

```text
Attache le dépôt ton-pseudo/bcwb-engine et clone-le. Lis RUN.md puis PROMPT.md, et exécute en mode à la demande : labnotes [ton sujet]
```

Toutes les commandes de `PROMPT.md` marchent : `sujets`, `deepwater [thème]`, `quotidien [date]`, `flagship [date]`, `cours [date]`, `cours sujet [id] : [question]`, `cours fondamental [ID]`.

## 7. Faire évoluer le système

- **La ligne éditoriale** : modifie `PROMPT.md` sur GitHub. La prochaine exécution en tient compte, sans autre réglage.
- **Les horaires des tâches** : demande-le-moi dans une conversation.
- Ne renomme pas les fichiers : les tâches et les scripts les cherchent par leur nom.
- Garde une trace : GitHub conserve l'historique de chaque modification, tu peux revenir en arrière à tout moment.

## 8. Dépannage

| Symptôme | Cause probable | Que faire |
| --- | --- | --- |
| Pas de notification le matin | La tâche n'a pas pu attacher le dépôt | Vérifie l'accès GitHub de Claude (étape 4), puis demande-moi de relancer la tâche |
| La page arrive mais sans images | Erreur dans `bcwb_visuals.py` | La rubrique Checks et `livraison_fr.md` disent laquelle ; envoie-moi le message |
| Alertes de longueur dans Checks | Actualité maigre ou trop riche | Lis l'explication dans `livraison_fr.md` ; ce n'est pas bloquant |
| Alerte « could read as investment advice » | Une formule à risque | Réécris la phrase avant de publier |
| Le collage dans Substack perd la mise en forme | Copie faite depuis un aperçu qui n'exécute pas la page | Ouvre `pack.html` dans Chrome, Safari ou Firefox, pas dans un aperçu de fichier |

## 9. Tester sur ton ordinateur (facultatif)

Avec Python 3.9 ou plus récent :

```bash
pip install -r requirements.txt
cp -r templates/exemple/flagship_2026-10-23 out/
python3 bcwb_pack.py out/flagship_2026-10-23
```

Ouvre ensuite `out/flagship_2026-10-23/pack.html`. Les chiffres de l'exemple sont fictifs et les alertes de longueur sont normales : l'exemple est volontairement court.
