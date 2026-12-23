# Types d'événement : CamemBERT ou TF-IDF ?

Généré par `scripts/comparer_types.py` le 23/12/2026. Même test pour les deux (95 articles).

Contrôle de la copie : les prédictions du modèle local (graine 43) diffèrent de celles de Colab sur 0 article(s) de validation et 0 de test.

| modèle | F1 macro validation | F1 macro test | exactitude test |
|---|---:|---:|---:|
| TF-IDF + LR | 0.92 | 0.75 | 0.73 |
| CamemBERT, moyenne de 3 graines | 0.84 ± 0.01 | 0.83 ± 0.04 | 0.84 ± 0.03 |
| CamemBERT, graine 42 | 0.83 | 0.83 | 0.83 |
| CamemBERT, graine 43 (choisie sur validation) | 0.83 | 0.80 | 0.81 |
| CamemBERT, graine 44 | 0.85 | 0.87 | 0.87 |

## F1 par catégorie (test)

| catégorie | articles | TF-IDF | CamemBERT (moyenne) | CamemBERT (graine 43) |
|---|---:|---:|---:|---:|
| infrastructures_eau | 10 | 0.77 | 0.76 ± 0.04 | 0.72 |
| marches_prix | 16 | 0.83 | 0.90 ± 0.02 | 0.91 |
| meteo_inondations | 5 | 1.00 | 0.97 ± 0.05 | 0.91 |
| politiques_aides | 10 | 0.55 | 0.72 ± 0.07 | 0.67 |
| production_agricole | 35 | 0.74 | 0.90 ± 0.02 | 0.88 |
| secheresse_ressources | 19 | 0.64 | 0.74 ± 0.07 | 0.69 |

## Archive et flux (test)

| origine | articles | TF-IDF : exactitude | F1 macro | CamemBERT (moyenne) : exactitude | F1 macro | graine 43 : exactitude | F1 macro |
|---|---:|---:|---:|---:|---:|---:|---:|
| archive | 64 | 0.67 | 0.68 | 0.83 ± 0.05 | 0.83 ± 0.05 | 0.78 | 0.78 |
| flux | 31 | 0.84 | 0.70 | 0.86 ± 0.02 | 0.71 ± 0.01 | 0.87 | 0.72 |

## Désaccords (graine 43 contre TF-IDF, test)

21 désaccords : CamemBERT a raison 13 fois, TF-IDF 5 fois, aucun des deux 3 fois.

| titre | référence | TF-IDF | CamemBERT |
|---|---|---|---|
| Aïd Al-Adha : “Il est difficile d'envisager l'importation de plus d'un million de moutons”, selon Mohamed Jabli | marches_prix | production_agricole | marches_prix |
| Info en images. Souss-Massa : La recherche scientifique au service de la sécurité hydrique | secheresse_ressources | infrastructures_eau | politiques_aides |
| Haouz: Une pénurie d'eau menace les cultures vivrières | production_agricole | production_agricole | secheresse_ressources |
| Récession, sécheresse, psychose collective... le CMC dissèque | production_agricole | politiques_aides | production_agricole |
| Campagne agricole : 4,2 milliards de dirhams alloués au secteur agricole pour 2023 | politiques_aides | production_agricole | politiques_aides |
| La campagne agricole 2021-2022 sur une bonne lancée ! | production_agricole | politiques_aides | production_agricole |
| Surexploitation de la nappe phréatique : Un stock stratégique d'eau déjà épuisé | secheresse_ressources | politiques_aides | secheresse_ressources |
| Élevage : Une proposition de loi pour créer un registre national du cheptel | production_agricole | politiques_aides | production_agricole |
| Les coopératives du Moyen Atlas, un combat invisible contre la sécheresse | production_agricole | politiques_aides | production_agricole |
| Changement climatique: le Maroc doit adopter une stratégie d'adaptation et d'atténuation, selon l'expert Mohamed Fettouhi | politiques_aides | production_agricole | secheresse_ressources |
| Vers une campagne agricole marocaine 2023/2024 prometteuse ? | production_agricole | politiques_aides | production_agricole |
| Depuis Figuig, Sadiki lance le programme national anti-sécheresse | politiques_aides | politiques_aides | production_agricole |
| Inondations : Lydec muscle le système de protection de Casablanca | infrastructures_eau | infrastructures_eau | meteo_inondations |
| Retour de l'inflation : l'effet de la sécheresse ? | marches_prix | production_agricole | marches_prix |
| Une nouvelle stratégie de développement du secteur du figuier à Taounate | production_agricole | politiques_aides | production_agricole |
| Maroc : adoption du projet de loi sur le cannabis | production_agricole | politiques_aides | marches_prix |
| Le safran de Taliouine victime de contrefaçons | marches_prix | production_agricole | marches_prix |
| Cosumar: BKGR voit un potentiel de hausse de 26% | production_agricole | marches_prix | production_agricole |
| Stock d'eau : 32 milliards de m³ manquent encore malgré les pluies | secheresse_ressources | production_agricole | secheresse_ressources |
| Crise de l'eau en Algérie: après avoir tout rompu, Alger quémande à Genève la «coopération» du Maroc | politiques_aides | politiques_aides | infrastructures_eau |
| Cannabis légal : Pharma 50, nouvelle société du patron de Somacan | production_agricole | production_agricole | marches_prix |

## Décision

Règle fixée d'avance : moyenne de CamemBERT > 0.75 (0.83 : oui) et graine choisie meilleure dans les désaccords (13 contre 5 : oui). **CamemBERT est adopté.**

## Écart de TF-IDF entre validation et test

| mesure | F1 macro | exactitude |
|---|---:|---:|
| validation (44 articles) | 0.92 | 0.91 |
| test (95 articles) | 0.75 | 0.73 |
| articles de train, en validation croisée | 0.80 | 0.81 |
| articles de validation, en validation croisée | 0.86 | 0.84 |
| articles de test, en validation croisée | 0.77 | 0.74 |

- Tirages de 44 articles dans le test, avec les mêmes effectifs par catégorie que la validation : F1 macro de 0.66 à 0.89 (95 %) ; 0.4 % atteignent 0.92.
- Part de chaque catégorie, validation / test : infrastructures_eau 20 % / 11 %, marches_prix 11 % / 17 %, meteo_inondations 7 % / 5 %, politiques_aides 20 % / 11 %, production_agricole 18 % / 37 %, secheresse_ressources 23 % / 20 %.

## Probabilité basse = erreur ? (CamemBERT, graine 43)

AUC (0,5 = la probabilité n'apprend rien ; 1 = elle sépare parfaitement) : validation 0.83, test 0.72.

Seuil choisi sur la validation : **0.44**.

| jeu | articles sous le seuil | exactitude sous le seuil | articles au-dessus | exactitude au-dessus |
|---|---:|---:|---:|---:|
| validation | 17 | 0.65 | 27 | 1.00 |
| test | 41 | 0.73 | 54 | 0.87 |

Le dashboard affiche « incertain » sous ce seuil.
