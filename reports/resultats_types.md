# Résultats du module 3 : type d'événement

Généré par `scripts/entrainer_types.py` le 23/12/2026.

Articles : train 232, validation 44, test 95. Un même événement est dans un seul jeu (`split_m3`).

- C retenu : **0.3** (F1 macro validation 0.92). Autres valeurs : C=0.1 : 0.90, C=0.3 : 0.92, C=1 : 0.87, C=3 : 0.86, C=10 : 0.82, C=30 : 0.82, C=100 : 0.82.
- Formulation zero-shot retenue : **détaillée** (courte : 0.43, détaillée : 0.49).
- **Modèle retenu sur la validation : TF-IDF + LR.**

| modèle | F1 macro validation | exactitude validation | F1 macro test | exactitude test |
|---|---:|---:|---:|---:|
| majoritaire | 0.05 | 0.18 | 0.09 | 0.37 |
| TF-IDF + LR | 0.92 | 0.91 | 0.75 | 0.73 |
| zero-shot NLI | 0.49 | 0.50 | 0.45 | 0.47 |

Intervalle à 95 % de l'exactitude de « TF-IDF + LR » sur le test (bootstrap) : 0.63 – 0.81.

## TF-IDF + LR : test, par catégorie

| catégorie | articles | précision | rappel | F1 |
|---|---:|---:|---:|---:|
| infrastructures_eau | 10 | 0.62 | 1.00 | 0.77 |
| marches_prix | 16 | 0.92 | 0.75 | 0.83 |
| meteo_inondations | 5 | 1.00 | 1.00 | 1.00 |
| politiques_aides | 10 | 0.42 | 0.80 | 0.55 |
| production_agricole | 35 | 0.76 | 0.71 | 0.74 |
| secheresse_ressources | 19 | 1.00 | 0.47 | 0.64 |

## zero-shot NLI : test, par catégorie

| catégorie | articles | précision | rappel | F1 |
|---|---:|---:|---:|---:|
| infrastructures_eau | 10 | 0.40 | 0.20 | 0.27 |
| marches_prix | 16 | 0.71 | 0.62 | 0.67 |
| meteo_inondations | 5 | 0.27 | 0.60 | 0.38 |
| politiques_aides | 10 | 0.27 | 0.70 | 0.39 |
| production_agricole | 35 | 0.82 | 0.26 | 0.39 |
| secheresse_ressources | 19 | 0.50 | 0.74 | 0.60 |

## Matrice de confusion (TF-IDF + LR, test ; lignes : référence)

| | infrastructures_eau | marches_prix | meteo_inondations | politiques_aides | production_agricole | secheresse_ressources |
|---|---:|---:|---:|---:|---:|---:|
| infrastructures_eau | 10 | 0 | 0 | 0 | 0 | 0 |
| marches_prix | 0 | 12 | 0 | 1 | 3 | 0 |
| meteo_inondations | 0 | 0 | 5 | 0 | 0 | 0 |
| politiques_aides | 0 | 0 | 0 | 8 | 2 | 0 |
| production_agricole | 0 | 1 | 0 | 9 | 25 | 0 |
| secheresse_ressources | 6 | 0 | 0 | 1 | 3 | 9 |

## Erreurs du modèle retenu (TF-IDF + LR, test)

| titre | référence | prédiction |
|---|---|---|
| Aïd Al-Adha : “Il est difficile d'envisager l'importation de plus d'un million de moutons”, selon Mohamed Jabli | marches_prix | production_agricole |
| Info en images. Souss-Massa : La recherche scientifique au service de la sécurité hydrique | secheresse_ressources | infrastructures_eau |
| Récession, sécheresse, psychose collective... le CMC dissèque | production_agricole | politiques_aides |
| Campagne agricole : 4,2 milliards de dirhams alloués au secteur agricole pour 2023 | politiques_aides | production_agricole |
| La campagne agricole 2021-2022 sur une bonne lancée ! | production_agricole | politiques_aides |
| Le Maroc, entre stress hydrique et développement durable | secheresse_ressources | infrastructures_eau |
| Campagne agricole: Le déficit pluviométrique au Maroc atteint 104% comparé à la norme | secheresse_ressources | production_agricole |
| Surexploitation de la nappe phréatique : Un stock stratégique d'eau déjà épuisé | secheresse_ressources | politiques_aides |
| Eau potable: un manque d'eau quasi-inédit dans les grandes villes | secheresse_ressources | infrastructures_eau |
| Aquaculture : le Maroc appelé à adapter son modèle face au stress hydrique | production_agricole | politiques_aides |
| Stress hydrique à Casablanca : La Lydec se lance dans une campagne de sensibilisation | secheresse_ressources | infrastructures_eau |
| Élevage : Une proposition de loi pour créer un registre national du cheptel | production_agricole | politiques_aides |
| Le cumul pluviométrique évolue positivement de 22% par rapport à la campagne précédente | secheresse_ressources | production_agricole |
| Les coopératives du Moyen Atlas, un combat invisible contre la sécheresse | production_agricole | politiques_aides |
| Changement climatique: le Maroc doit adopter une stratégie d'adaptation et d'atténuation, selon l'expert Mohamed Fettouhi | politiques_aides | production_agricole |
| Baraka : Des projets sont en cours en vue de préserver la nappe phréatique et améliorer l'efficience hydrique | secheresse_ressources | infrastructures_eau |
| Vers une campagne agricole marocaine 2023/2024 prometteuse ? | production_agricole | politiques_aides |
| Casablanca : La commune appelle la population à l'utilisation optimale des ressources hydriques | secheresse_ressources | infrastructures_eau |
| Retour de l'inflation : l'effet de la sécheresse ? | marches_prix | production_agricole |
| Une nouvelle stratégie de développement du secteur du figuier à Taounate | production_agricole | politiques_aides |
| Maroc : adoption du projet de loi sur le cannabis | production_agricole | politiques_aides |
| Le safran de Taliouine victime de contrefaçons | marches_prix | production_agricole |
| Conférence à Agadir : Lahbib Bentaleb insiste sur la coordination | marches_prix | politiques_aides |
| Cosumar: BKGR voit un potentiel de hausse de 26% | production_agricole | marches_prix |
| Stock d'eau : 32 milliards de m³ manquent encore malgré les pluies | secheresse_ressources | production_agricole |
| Élevage: quel modèle économique pour détendre les prix ? | production_agricole | politiques_aides |
