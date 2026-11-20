# SUJETS.md · file des Lab Notes et Deep Water Reports

Ce fichier est tenu par Lionel. Claude le lit, ne le modifie jamais.

**Depuis la V7.2, la file des sujets vit dans le centre de contrôle BCWB, onglet Sujets** (propositions, validation en un clic, ajout de ses propres sujets). Ce fichier reste lu en secours : un bloc validé ici est produit comme un sujet validé dans le centre.

## Comment s'en servir

1. Le lundi, Claude t'envoie `propositions_<date>.md` avec trois sujets. Chaque sujet est un bloc prêt à copier.
2. Pour valider un sujet : copie son bloc ci-dessous, dans « File », change `statut: proposé` en `statut: validé`, et ajuste la date du titre si besoin. La date du titre est le jour de production : un mardi pour une Lab Notes (publiée le mercredi), le jour de ton choix pour un Deep Water Report.
3. Pour imposer ton propre sujet : écris un bloc au même format, avec `statut: validé`. Les champs `angle`, `pourquoi maintenant` et `sources de départ` sont facultatifs : Claude fera les recherches.
4. Le jour dit, la tâche planifiée produit le livrable et te l'envoie.
5. Après publication, passe le statut à `publié`. Claude ne reproposera jamais un sujet présent dans ce fichier, quel que soit son statut.

Statuts possibles : `proposé`, `validé`, `publié`, `abandonné`.

Format d'un bloc :

```text
### labnotes · 2026-11-03
sujet: Une ligne qui dit de quoi on parle
angle: La thèse en une phrase
pourquoi maintenant: Le fait récent, daté, avec son lien
sources de départ: deux ou trois liens
asie-pacifique: oui
statut: validé
```

Pour un Deep Water Report, le titre commence par `### deepwater ·`.

## File

<!-- Colle les blocs validés ici, le plus ancien en haut. -->

### labnotes · 2026-10-27
sujet: Le dessalement solaire en conteneur de WaterSmart Farms (Murdoch University, DPIRD, Water Corporation) pour les nappes saumâtres de l'intérieur de l'Australie-Occidentale
angle: À 40 kL/jour, hors réseau et avec la saumure envoyée sur du saltbush, le petit dessalement atteint un coût comparable à l'eau du réseau ; la vraie question est qui le finance quand le Western Australia dépense des milliards sur les grandes usines côtières et un pipeline de A$543 millions.
pourquoi maintenant: Murdoch University a publié le 15 octobre 2026 le bilan de l'unité de Wongutha CAPS (plus de 7,5 ML fournis), quelques jours après que le Premier Roger Cook a admis le 5 octobre qu'Esperance aura besoin d'une usine de dessalement : https://www.murdoch.edu.au/news/articles/small-scale-desalination-technology-could-be-the-answer-to-water-security-in-remote-australia
sources de départ: https://www.awa.asn.au/resources/latest-news/desal-initiative-bolsters-water-security-for-was-wheatbelt · https://www.abc.net.au/news/2026-10-05/wa-premier-confirms-esperance-desalination-plant-needed/107228738 · https://www.csiro.au/-/media/LWF/Images/Water/NWGA-Desalination-rapid-assessment-facthseet.pdf
asie-pacifique: oui
statut: validé


### labnotes · 2026-11-10
sujet: AquaNet Sydney étend son usine d'eau recyclée de Fairfield pour refroidir le data centre S4 de NextDC à Horsley Park
angle: Le data centre paie l'eau recyclée plus cher que l'agriculture ne le pourra jamais (environ A$223 000 de valeur par mégalitre, 49 fois l'agriculture selon l'article), et c'est ce qui rend enfin rentables les réseaux d'eau recyclée privés ; la question est qui capte la marge, l'opérateur du réseau ou le client.
pourquoi maintenant: AAP, 29-30 octobre 2026 : jusqu'à 16 millions de litres par jour à partir de fin 2027 ; Sydney Water estime que les data centres pourraient consommer jusqu'à 250 mégalitres par jour d'ici 2035 : https://michaelwest.com.au/recycled-water-pumped-up-for-data-centre-sustainability
sources de départ: https://michaelwest.com.au/recycled-water-pumped-up-for-data-centre-sustainability · https://www.forbes.com/sites/annademeo/2026/10/30/ais-biggest-water-problem-isnt-the-data-center-its-the-power-plant/
asie-pacifique: oui
statut: validé

Pourquoi ce sujet : il coche la Lab Notes australienne (une sur trois) sans retomber sur le dessalement de WaterSmart Farms.
Ce qu'il faudra trouver : le capex de l'extension, le prix au kilolitre et la structure du contrat ; ni l'article ni NextDC ne les donnent pour l'instant.
Vigilance : NextDC est coté à l'ASX ; on reste sur les faits et le mécanisme (eau en service, contrat long terme), jamais sur le titre.

### labnotes · 2026-11-24
sujet: DrizzleX, le sous-comptage et la détection de gaspillage d'eau dans les immeubles locatifs américains
angle: L'eau la moins chère est celle que l'immeuble ne perd pas : un capteur à 15 minutes d'installation qui se rembourse en 2 à 8 mois dit la société ; le vrai sujet est le partage de l'économie entre propriétaire et locataire, et ce qui reste quand on retire le discours commercial.
pourquoi maintenant: Le 20 octobre 2026, DrizzleX a levé 6,8 millions de dollars (série A-2), menée par Israel Investment Fund Group avec un consortium de ses propres clients ; un portefeuille de plus de 2 000 logements à Los Angeles économiserait environ 25 % : https://www.globenewswire.com/news-release/2026/10/20/3384536/0/en/the-owners-who-used-it-first-just-funded-it-drizzlex-raises-6-8-million-to-turn-wasted-water-into-increased-noi.html
sources de départ: le communiqué ci-dessus · données tarifaires de l'eau à Los Angeles (LADWP) · études indépendantes sur le sous-comptage (EPA WaterSense)
asie-pacifique: non
statut: validé

Pourquoi ce sujet : axe « sobriété » de THE LAB, acteur non coté, modèle matériel plus abonnement à expliquer.
Ce qu'il faudra trouver : une source indépendante sur les économies (tous les chiffres viennent de la société, à présenter comme tels).
Le point fort : des clients qui deviennent investisseurs, c'est un signal rare et vérifiable.

### labnotes · 2026-12-08
sujet: Claros Technologies (Minneapolis) et la destruction des PFAS par voie photochimique, de la démonstration au déploiement
angle: Capturer les PFAS sur du charbon actif ne fait que déplacer le problème ; la valeur va à qui sait les détruire à coût connu, et Claros doit encore publier ce coût au mètre cube.
pourquoi maintenant: Le 27 octobre 2026, l'EPA a lancé sa première stratégie PFAS TECH, avec des démonstrations pilotes prévues sur des sites Superfund, militaires, des stations d'épuration et des réseaux d'eau potable ; Claros avait levé 55 millions de dollars en série B le 28 juillet 2026 (Treehouse Family Capital, avec Daikin America et Veralto) : https://www.waterworld.com/drinking-water-treatment/pfas/news/55414784/epa-launches-strategy-to-advance-pfas-treatment-and-destruction-technologies
sources de départ: https://www.prnewswire.com/news-releases/claros-technologies-raises-55-million-series-b-financing-to-accelerate-global-commercialization-of-pfas-destruction-technology-302835890.html · https://www.wateronline.com/doc/epa-s-first-ever-pfas-tech-strategy-spurs-innovation-in-research-and-technology-to-address-pfas-0001
asie-pacifique: non
statut: validé

Pourquoi ce sujet : axe « traitement » de THE LAB ; acteur non coté ; la stratégie EPA crée une demande datée.
Ce qu'il faudra trouver : énergie et coût au mètre cube (non publiés à ce jour), capacité des unités, premiers clients payants.
Vigilance : Veralto, investisseur de la série B, est dans le panier d'actions du Dashboard. Si tu retiens aussi le Deep Water PFAS ci-dessous, mieux vaut ne pas faire les deux à un mois d'écart.

## Deep Water Reports

### deepwater · 2026-11-30
sujet: L'eau des data centres et de l'IA : la facture complète, du circuit de refroidissement à la centrale électrique
angle: Le débat regarde le refroidissement du data centre, alors que l'essentiel de l'eau part à la centrale qui l'alimente ; la valeur ira à qui contrôle l'eau recyclée et les contrats de long terme près des grands campus.
pourquoi maintenant: Le 30 octobre 2026, Forbes chiffre l'eau de refroidissement des data centres américains à 17,4 milliards de gallons en 2023 contre environ 211 milliards pour les centrales qui les alimentent ; une loi de l'Oklahoma interdit depuis le 1er novembre l'usage des nappes pour le refroidissement par évaporation ; le budget britannique d'octobre fixe des attentes sur l'eau des data centres stratégiques : https://www.forbes.com/sites/annademeo/2026/10/30/ais-biggest-water-problem-isnt-the-data-center-its-the-power-plant/
sources de départ: https://michaelwest.com.au/recycled-water-pumped-up-for-data-centre-sustainability · https://hansard.parliament.uk/commons/2026-10-28/debates/26102814000008/DataCentresResponsibleWaterAndEnergyUse · https://www.watermagazine.co.uk/2026/10/29/uk-budget-sets-water-use-expectations-for-strategic-data-centres/
asie-pacifique: oui
statut: validé

Pourquoi ce thème : il restera utile six mois, il touche les valeurs de l'eau, l'énergie et les régulateurs de quatre pays.
Séries réelles possibles : consommation des data centres (LBNL), intensité eau par MWh selon la filière, projections Sydney Water.
Si tu retiens aussi la Lab Notes AquaNet, elle sert de cas d'étude au rapport : publier la Lab Notes d'abord (10 nov.).

### deepwater · 2026-12-14
sujet: Murray-Darling : 265 GL qui manquent au 31 décembre, et le prix de l'eau rachetée
angle: L'échec des projets d'infrastructure environnementale ramène l'État vers les rachats de droits ; le marché de l'eau du sud du bassin va devoir absorber un acheteur public de plus, et le prix au mégalitre dira qui paie.
pourquoi maintenant: Le 6 octobre 2026, ABC rapporte que le rapport provisoire de la MDBA prévoit un déficit de 265 GL par an, 17 des 39 projets n'étant pas achevés au 31 décembre ; le gouvernement a déjà dépensé 1,6 milliard de dollars australiens pour 279,6 GL de rachats ; décision finale attendue fin 2026 : https://www.abc.net.au/news/2026-10-06/government-weighs-more-murray-darling-basin-water-buybacks/107228660
sources de départ: https://wentworthgroup.org/2026/10/mdb-shortfall-statement/ · https://www.abc.net.au/news/2026-06-18/federal-government-430m-water-buyback-murray-darling-basin/106813844 · séries de prix ABARES (allocations et droits)
asie-pacifique: oui
statut: validé

Pourquoi ce thème : la date du 14 décembre tombe juste avant l'échéance légale du 31 décembre et la décision finale.
Séries réelles possibles : prix d'allocation ABARES, volumes rachetés par année, stockages MDBA.
Vigilance : sujet politiquement chaud (Nationals, irrigants, communautés aborigènes) ; rester sur les mécanismes et les prix.

### deepwater · 2027-01-25
sujet: Le marché du traitement des PFAS en Europe et aux États-Unis : qui paie, qui encaisse, et ce que la destruction change
angle: La première vague de dépenses va au charbon actif, mais les normes plus strictes à venir (ultra-courts, eaux de surface) déplacent la valeur vers la destruction et vers ceux qui financent la dépollution.
pourquoi maintenant: Limites PFAS de la directive eau potable en vigueur depuis le 12 janvier 2026 ; Bluefield estime 3,6 milliards d'euros de dépenses dans dix pays européens d'ici 2036 (5 février 2026) ; l'étude de la Commission citée par EurEau chiffre à 3,8 milliards d'euros le coût 2024 du traitement de l'eau brute ; stratégie PFAS TECH de l'EPA le 27 octobre 2026 : https://www.wateronline.com/doc/new-eu-pfas-limits-activate-b-drinking-water-treatment-opportunity-0001
sources de départ: https://eureau.org/news/new-commission-study-highlights-staggering-societal-costs-of-pfas-with-water-services-particularly-affected/ · https://www.waterworld.com/drinking-water-treatment/pfas/news/55414784/epa-launches-strategy-to-advance-pfas-treatment-and-destruction-technologies
asie-pacifique: non
statut: validé

### labnotes · 2027-02-16
sujet: SunCulture (Nairobi) et la titrisation de ses créances d'irrigation solaire : 10 millions de dollars de Mirova pour financer des pompes payées à crédit par de petits agriculteurs kényans
angle: Dans l'irrigation des petites exploitations, la technologie est réglée (une pompe solaire et du goutte-à-goutte) ; ce qui manque, c'est le financement du client, et la valeur va à qui sait transformer des milliers de petits crédits agricoles en un actif qu'un fonds peut acheter.
pourquoi maintenant: Le 24 septembre 2026, SunCulture a bouclé une titrisation de 10 millions de dollars : un véhicule dédié rachète les créances de SunCulture Kenya, financé en dette senior par le Mirova Gigaton Fund, avec Kaleidofin comme agent de suivi du portefeuille ; plus de 85 000 systèmes vendus depuis 2012 : https://launchbaseafrica.com/2026/09/24/sunculture-closes-10m-securitisation-deal-as-african-climate-tech-turns-to-capital-markets/
sources de départ: https://launchbaseafrica.com/2026/09/24/sunculture-closes-10m-securitisation-deal-as-african-climate-tech-turns-to-capital-markets/ · https://nextbillion.net/news/sunculture-closes-10-million-solar-irrigation-securitisation/ · https://www.techinafrica.com/kenyas-sunculture-closes-10m-securitisation-with-mirova-to-fund-more-solar-irrigation-loans/
asie-pacifique: non
statut: validé

Pourquoi ce sujet : axe « innovation » de THE LAB (agritech et irrigation), acteur non coté, et un modèle d'affaires rare à expliquer (matériel vendu à crédit, créances titrisées hors bilan).
Ce qu'il faudra trouver : le prix d'un système et la durée du crédit, le taux de défaut du portefeuille, le coût de l'eau pompée au mètre cube ; les gains de rendement (jusqu'à 300 %) et de consommation d'eau (moins 80 %) viennent de la société ou de WaterEquity, à présenter comme tels.
Vigilance : Mirova est une société de gestion (groupe Natixis) ; décrire la structure de financement, jamais le fonds comme un produit à suivre.

### labnotes · 2027-03-02
sujet: Gradiant (Boston, non coté) et l'eau des usines de semi-conducteurs : 300 millions de dollars de contrats signés en 2026 sur cinq sites de fabrication américains
angle: Une usine de puces se juge sur l'eau qu'elle rejette autant que sur celle qu'elle achète : la valeur se déplace de l'eau ultra-pure vers le recyclage à haut taux de récupération et le rejet liquide nul, là où les permis et les nappes locales fixent la limite de capacité.
pourquoi maintenant: Le 15 septembre 2026, Gradiant annonce 300 millions de dollars de nouveaux contrats depuis le début de l'année pour cinq usines de semi-conducteurs dans l'État de New York, en Virginie, dans l'Idaho et dans l'Utah (eau ultra-pure, traitement des eaux usées à haut taux de récupération, rejet liquide nul, eaux fluorées) et vise un carnet de commandes américain de 1 milliard de dollars l'an prochain : https://www.wateronline.com/doc/gradiant-wins-new-water-contracts-for-major-us-semiconductor-fabs-in-new-york-virginia-idaho-and-utah-0001
sources de départ: https://www.wateronline.com/doc/gradiant-wins-new-water-contracts-for-major-us-semiconductor-fabs-in-new-york-virginia-idaho-and-utah-0001 · https://smartwatermagazine.com/news/smart-water-magazine/gradiant-secures-300-million-in-semiconductor-water-contracts-across-four-us-states · https://gradiant.com/press-release/gradiant-wins-semiconductor-fab-contracts-us/
asie-pacifique: non
statut: validé

Pourquoi ce sujet : axe « traitement » de THE LAB (eau ultra-pure pour semi-conducteurs, explicitement au programme), acteur non coté, contrats chiffrés et datés.
Ce qu'il faudra trouver : volumes traités par site (m³/jour), taux de récupération au-delà des « plus de 80 % » du recyclage des laveurs, énergie au mètre cube, part conception-construction et part exploitation dans les 300 millions. Les clients ne sont pas nommés.
Vigilance : Veolia (concurrent direct sur ces contrats) et Xylem sont dans le panier du Dashboard ; rester sur les mécanismes. Gradiant est souvent cité comme candidat à une introduction en Bourse : ne jamais en parler comme d'une opportunité.

### labnotes · 2027-03-16
sujet: K-water, l'opérateur public coréen, vend son pilotage d'usine de potabilisation par IA : premier contrat à Hanoï (usine de Song Duong, 300 000 m³/jour)
angle: Dans une usine de potabilisation, l'IA ne vend pas de l'eau en plus mais moins de réactifs, moins d'énergie et moins d'opérateurs de quart ; quand un service public coréen l'exporte sous licence, la question est de savoir qui capte l'économie et si un logiciel d'usine devient un produit qu'on vend comme une membrane.
pourquoi maintenant: Le 27 octobre 2026, K-water signe avec Song Duong JSC un contrat d'environ 1,94 milliard de wons (1,46 million de dollars), en trois phases, pour l'exploitation par IA de l'usine de Song Duong à Hanoï (300 000 m³/jour) ; le 29 octobre, K-water signe un protocole avec la ville d'Austin pour partager sa technologie : https://biz.heraldcorp.com/article/10915733
sources de départ: https://biz.heraldcorp.com/article/10915733 · https://www.koreatimes.co.kr/southkorea/others/20261029/k-water-signs-mou-with-austin-to-share-ai-water-management-technology · https://view.asiae.co.kr/en/article/2026092112522520009
asie-pacifique: oui
statut: validé

Pourquoi ce sujet : la Lab Notes Asie-Pacifique de la série (une sur trois), axe « acteurs » de THE LAB, acteur non coté (entreprise publique), avec un client et une capacité nommés.
Ce qu'il faudra trouver : les économies mesurées en Corée (réactifs, kWh/m³, personnel), le modèle de revenu (licence, service, part des économies) et le reste du pipeline export (Haiphong, New Clark City aux Philippines, Austin).
Vigilance : recoupe un peu la Lab Notes Omen AI du 2 février (IA et qualité de l'eau) ; l'angle ici est le pilotage d'usine et l'export d'un savoir-faire public, pas la surveillance. Si Lionel préfère les espacer, cette proposition peut glisser après le 16 mars.
