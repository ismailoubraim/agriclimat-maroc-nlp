# Comparaison baseline TF-IDF + LR / CamemBERT v1 / CamemBERT v2 (module 2)

Généré le 22/12/2026 par `scripts/comparer_modeles.py`. Seuils de décision choisis sur la validation pour tous les modèles. « – » : pas de prédictions de ce modèle sur ce jeu (CamemBERT v1 a été entraîné avant test_naturel_2).

- **CamemBERT v1** : graines [42, 43, 44], meilleure graine 44 (choisie sur le F1 de validation), époque 1, seuil 0.55.
- **CamemBERT v2** : graines [42, 43, 44], meilleure graine 43 (choisie sur la perte de validation), époque 7, seuil 0.5.

## 1. Scores

| jeu | modèle | précision | rappel | F1 |
|---|---|---:|---:|---:|
| test_naturel | baseline | 0.53 | 0.89 | 0.67 |
| test_naturel | CamemBERT v1 (moyenne ± écart-type) | 0.56 ± 0.10 | 0.74 ± 0.13 | 0.63 ± 0.05 |
| test_naturel | CamemBERT v1 (graine 44) | 0.50 | 0.67 | 0.57 |
| test_naturel | CamemBERT v2 (moyenne ± écart-type) | 0.76 ± 0.32 | 0.74 ± 0.13 | 0.73 ± 0.20 |
| test_naturel | CamemBERT v2 (graine 43) | 0.89 | 0.89 | 0.89 |
| test_naturel_2 | baseline | 0.50 | 0.90 | 0.64 |
| test_naturel_2 | CamemBERT v1 | – | – | – |
| test_naturel_2 | CamemBERT v2 (moyenne ± écart-type) | 0.73 ± 0.13 | 0.81 ± 0.17 | 0.76 ± 0.12 |
| test_naturel_2 | CamemBERT v2 (graine 43) | 0.83 | 0.95 | 0.89 |
| test_naturel_reunis | baseline | 0.51 | 0.90 | 0.65 |
| test_naturel_reunis | CamemBERT v1 | – | – | – |
| test_naturel_reunis | CamemBERT v2 (moyenne ± écart-type) | 0.73 ± 0.18 | 0.79 ± 0.15 | 0.75 ± 0.13 |
| test_naturel_reunis | CamemBERT v2 (graine 43) | 0.85 | 0.93 | 0.89 |
| test_archive | baseline | 0.90 | 0.90 | 0.90 |
| test_archive | CamemBERT v1 (moyenne ± écart-type) | 0.90 ± 0.03 | 0.91 ± 0.05 | 0.91 ± 0.04 |
| test_archive | CamemBERT v1 (graine 44) | 0.88 | 0.90 | 0.89 |
| test_archive | CamemBERT v2 (moyenne ± écart-type) | 0.92 ± 0.02 | 0.91 ± 0.08 | 0.92 ± 0.04 |
| test_archive | CamemBERT v2 (graine 43) | 0.93 | 1.00 | 0.96 |

## 2. Par type de source et par site (D25)

CamemBERT : meilleure graine de chaque version.

### test_naturel

**baseline**

| jeu | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| test_naturel | 120 | 9 | 0.53 | 0.89 | 0.67 |

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| rss | 120 | 9 | 0.53 | 0.89 | 0.67 | 7 | 1 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 5 | 5 | 1.00 | 0.80 | 0.89 | 0 | 1 |
| Aujourd'hui le Maroc | 4 | 1 | 0.50 | 1.00 | 0.67 | 1 | 0 |
| Challenge | 5 | 0 | 0.00 | – | – | 2 | 0 |
| Hespress FR | 1 | 0 | – | – | – | 0 | 0 |
| La Vie Eco | 3 | 0 | – | – | – | 0 | 0 |
| Le360 | 26 | 0 | 0.00 | – | – | 1 | 0 |
| LesEco | 15 | 0 | 0.00 | – | – | 1 | 0 |
| MAP Economie | 1 | 0 | – | – | – | 0 | 0 |
| MAP Express | 3 | 0 | – | – | – | 0 | 0 |
| MAP Général | 2 | 0 | – | – | – | 0 | 0 |
| MAP Régional | 2 | 0 | – | – | – | 0 | 0 |
| Medias24 | 7 | 3 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| SNRTnews | 22 | 0 | – | – | – | 0 | 0 |
| TelQuel | 22 | 0 | 0.00 | – | – | 2 | 0 |
| Yabiladi | 2 | 0 | – | – | – | 0 | 0 |

**CamemBERT v1**

| jeu | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| test_naturel | 120 | 9 | 0.50 | 0.67 | 0.57 |

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| rss | 120 | 9 | 0.50 | 0.67 | 0.57 | 6 | 3 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 5 | 5 | 1.00 | 0.40 | 0.57 | 0 | 3 |
| Aujourd'hui le Maroc | 4 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Challenge | 5 | 0 | – | – | – | 0 | 0 |
| Hespress FR | 1 | 0 | – | – | – | 0 | 0 |
| La Vie Eco | 3 | 0 | – | – | – | 0 | 0 |
| Le360 | 26 | 0 | 0.00 | – | – | 1 | 0 |
| LesEco | 15 | 0 | – | – | – | 0 | 0 |
| MAP Economie | 1 | 0 | 0.00 | – | – | 1 | 0 |
| MAP Express | 3 | 0 | – | – | – | 0 | 0 |
| MAP Général | 2 | 0 | – | – | – | 0 | 0 |
| MAP Régional | 2 | 0 | 0.00 | – | – | 1 | 0 |
| Medias24 | 7 | 3 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| SNRTnews | 22 | 0 | 0.00 | – | – | 1 | 0 |
| TelQuel | 22 | 0 | 0.00 | – | – | 2 | 0 |
| Yabiladi | 2 | 0 | – | – | – | 0 | 0 |

**CamemBERT v2**

| jeu | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| test_naturel | 120 | 9 | 0.89 | 0.89 | 0.89 |

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| rss | 120 | 9 | 0.89 | 0.89 | 0.89 | 1 | 1 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 5 | 5 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Aujourd'hui le Maroc | 4 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Challenge | 5 | 0 | 0.00 | – | – | 1 | 0 |
| Hespress FR | 1 | 0 | – | – | – | 0 | 0 |
| La Vie Eco | 3 | 0 | – | – | – | 0 | 0 |
| Le360 | 26 | 0 | – | – | – | 0 | 0 |
| LesEco | 15 | 0 | – | – | – | 0 | 0 |
| MAP Economie | 1 | 0 | – | – | – | 0 | 0 |
| MAP Express | 3 | 0 | – | – | – | 0 | 0 |
| MAP Général | 2 | 0 | – | – | – | 0 | 0 |
| MAP Régional | 2 | 0 | – | – | – | 0 | 0 |
| Medias24 | 7 | 3 | 1.00 | 0.67 | 0.80 | 0 | 1 |
| SNRTnews | 22 | 0 | – | – | – | 0 | 0 |
| TelQuel | 22 | 0 | – | – | – | 0 | 0 |
| Yabiladi | 2 | 0 | – | – | – | 0 | 0 |

### test_naturel_2

**baseline**

| jeu | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| test_naturel_2 | 250 | 21 | 0.50 | 0.90 | 0.64 |

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| rss | 250 | 21 | 0.50 | 0.90 | 0.64 | 19 | 2 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 6 | 6 | 1.00 | 0.83 | 0.91 | 0 | 1 |
| Aujourd'hui le Maroc | 6 | 0 | 0.00 | – | – | 1 | 0 |
| Challenge | 9 | 0 | 0.00 | – | – | 1 | 0 |
| Hespress FR | 8 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| La Vie Eco | 15 | 2 | 0.67 | 1.00 | 0.80 | 1 | 0 |
| Le360 | 70 | 6 | 0.71 | 0.83 | 0.77 | 2 | 1 |
| LesEco | 34 | 1 | 0.20 | 1.00 | 0.33 | 4 | 0 |
| MAP Express | 9 | 0 | – | – | – | 0 | 0 |
| MAP Général | 1 | 0 | – | – | – | 0 | 0 |
| MAP Régional | 6 | 0 | – | – | – | 0 | 0 |
| Medias24 | 16 | 0 | 0.00 | – | – | 3 | 0 |
| SNRTnews | 21 | 0 | 0.00 | – | – | 2 | 0 |
| TelQuel | 24 | 4 | 0.57 | 1.00 | 0.73 | 3 | 0 |
| Yabiladi | 25 | 1 | 0.33 | 1.00 | 0.50 | 2 | 0 |

**CamemBERT v2**

| jeu | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| test_naturel_2 | 250 | 21 | 0.83 | 0.95 | 0.89 |

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| rss | 250 | 21 | 0.83 | 0.95 | 0.89 | 4 | 1 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 6 | 6 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Aujourd'hui le Maroc | 6 | 0 | – | – | – | 0 | 0 |
| Challenge | 9 | 0 | – | – | – | 0 | 0 |
| Hespress FR | 8 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| La Vie Eco | 15 | 2 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Le360 | 70 | 6 | 0.86 | 1.00 | 0.92 | 1 | 0 |
| LesEco | 34 | 1 | 0.33 | 1.00 | 0.50 | 2 | 0 |
| MAP Express | 9 | 0 | – | – | – | 0 | 0 |
| MAP Général | 1 | 0 | – | – | – | 0 | 0 |
| MAP Régional | 6 | 0 | 0.00 | – | – | 1 | 0 |
| Medias24 | 16 | 0 | – | – | – | 0 | 0 |
| SNRTnews | 21 | 0 | – | – | – | 0 | 0 |
| TelQuel | 24 | 4 | 1.00 | 0.75 | 0.86 | 0 | 1 |
| Yabiladi | 25 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |

### test_naturel_reunis

**baseline**

| jeu | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| test_naturel_reunis | 370 | 30 | 0.51 | 0.90 | 0.65 |

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| rss | 370 | 30 | 0.51 | 0.90 | 0.65 | 26 | 3 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 11 | 11 | 1.00 | 0.82 | 0.90 | 0 | 2 |
| Aujourd'hui le Maroc | 10 | 1 | 0.33 | 1.00 | 0.50 | 2 | 0 |
| Challenge | 14 | 0 | 0.00 | – | – | 3 | 0 |
| Hespress FR | 9 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| La Vie Eco | 18 | 2 | 0.67 | 1.00 | 0.80 | 1 | 0 |
| Le360 | 96 | 6 | 0.62 | 0.83 | 0.71 | 3 | 1 |
| LesEco | 49 | 1 | 0.17 | 1.00 | 0.29 | 5 | 0 |
| MAP Economie | 1 | 0 | – | – | – | 0 | 0 |
| MAP Express | 12 | 0 | – | – | – | 0 | 0 |
| MAP Général | 3 | 0 | – | – | – | 0 | 0 |
| MAP Régional | 8 | 0 | – | – | – | 0 | 0 |
| Medias24 | 23 | 3 | 0.50 | 1.00 | 0.67 | 3 | 0 |
| SNRTnews | 43 | 0 | 0.00 | – | – | 2 | 0 |
| TelQuel | 46 | 4 | 0.44 | 1.00 | 0.62 | 5 | 0 |
| Yabiladi | 27 | 1 | 0.33 | 1.00 | 0.50 | 2 | 0 |

**CamemBERT v2**

| jeu | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| test_naturel_reunis | 370 | 30 | 0.85 | 0.93 | 0.89 |

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| rss | 370 | 30 | 0.85 | 0.93 | 0.89 | 5 | 2 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 11 | 11 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Aujourd'hui le Maroc | 10 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Challenge | 14 | 0 | 0.00 | – | – | 1 | 0 |
| Hespress FR | 9 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| La Vie Eco | 18 | 2 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Le360 | 96 | 6 | 0.86 | 1.00 | 0.92 | 1 | 0 |
| LesEco | 49 | 1 | 0.33 | 1.00 | 0.50 | 2 | 0 |
| MAP Economie | 1 | 0 | – | – | – | 0 | 0 |
| MAP Express | 12 | 0 | – | – | – | 0 | 0 |
| MAP Général | 3 | 0 | – | – | – | 0 | 0 |
| MAP Régional | 8 | 0 | 0.00 | – | – | 1 | 0 |
| Medias24 | 23 | 3 | 1.00 | 0.67 | 0.80 | 0 | 1 |
| SNRTnews | 43 | 0 | – | – | – | 0 | 0 |
| TelQuel | 46 | 4 | 1.00 | 0.75 | 0.86 | 0 | 1 |
| Yabiladi | 27 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |

### test_archive

**baseline**

| jeu | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| test_archive | 65 | 39 | 0.90 | 0.90 | 0.90 |

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| archive_aleatoire | 21 | 4 | 1.00 | 0.75 | 0.86 | 0 | 1 |
| archive_ciblee | 44 | 35 | 0.89 | 0.91 | 0.90 | 4 | 3 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 12 | 9 | 0.82 | 1.00 | 0.90 | 2 | 0 |
| Hespress FR | 22 | 11 | 0.82 | 0.82 | 0.82 | 2 | 2 |
| Le360 | 16 | 10 | 1.00 | 0.80 | 0.89 | 0 | 2 |
| LesEco | 15 | 9 | 1.00 | 1.00 | 1.00 | 0 | 0 |

**CamemBERT v1**

| jeu | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| test_archive | 65 | 39 | 0.88 | 0.90 | 0.89 |

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| archive_aleatoire | 21 | 4 | 0.50 | 0.50 | 0.50 | 2 | 2 |
| archive_ciblee | 44 | 35 | 0.92 | 0.94 | 0.93 | 3 | 2 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 12 | 9 | 0.80 | 0.89 | 0.84 | 2 | 1 |
| Hespress FR | 22 | 11 | 0.91 | 0.91 | 0.91 | 1 | 1 |
| Le360 | 16 | 10 | 0.80 | 0.80 | 0.80 | 2 | 2 |
| LesEco | 15 | 9 | 1.00 | 1.00 | 1.00 | 0 | 0 |

**CamemBERT v2**

| jeu | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| test_archive | 65 | 39 | 0.93 | 1.00 | 0.96 |

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| archive_aleatoire | 21 | 4 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| archive_ciblee | 44 | 35 | 0.92 | 1.00 | 0.96 | 3 | 0 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 12 | 9 | 0.82 | 1.00 | 0.90 | 2 | 0 |
| Hespress FR | 22 | 11 | 0.92 | 1.00 | 0.96 | 1 | 0 |
| Le360 | 16 | 10 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| LesEco | 15 | 9 | 1.00 | 1.00 | 1.00 | 0 | 0 |

## 3. Articles où la baseline et CamemBERT v2 divergent

CamemBERT v2 : meilleure graine (43). « accord des graines » : nombre de graines qui donnent la même prédiction que la meilleure (une divergence où les graines ne sont pas d'accord est fragile). La probabilité de CamemBERT v1 (meilleure graine) est donnée pour information.

### test_naturel

8 divergences : CamemBERT v2 a raison 7 fois, la baseline 1 fois.

| titre | étiquette | proba baseline | proba v1 | proba CamemBERT v2 | accord des graines | a raison | site |
|---|---|---:|---:|---:|---:|---|---|
| Commerce extérieur : en dix ans, le Maroc a gagné 16.000 importateurs pour seulement 700 exportateurs | non_pertinent | 0.33 | 0.55 | 0.04 | 3/3 | CamemBERT v2 | TelQuel |
| Déchets à Casablanca: un marché de 1,2 milliard de dollars en ligne de mire… | non_pertinent | 0.40 | 0.53 | 0.06 | 3/3 | CamemBERT v2 | Challenge |
| Investissements touristiques: la SMIT veut mobiliser plus de 50 MMDH d'ici 2031 | non_pertinent | 0.30 | 0.54 | 0.04 | 3/3 | CamemBERT v2 | LesEco |
| JNI 2026 : le Maroc génère 27 millions de tonnes de déchets par an, dont 7 millions d'origine industrielle | non_pertinent | 0.52 | 0.56 | 0.11 | 2/3 | CamemBERT v2 | TelQuel |
| ONCF : Un chiffre d'affaires de 2,7 milliards DH à fin novembre | non_pertinent | 0.45 | 0.53 | 0.04 | 2/3 | CamemBERT v2 | Aujourd'hui le Maroc |
| Un Penicillium de post-récolte inédit trouvé sur les agrumes marocains | pertinent | 0.23 | 0.54 | 0.90 | 1/3 | CamemBERT v2 | Agrimaroc |
| Un taux d'avancement de 76%: le port Dakhla Atlantique comme vous ne l'avez encore jamais vu | non_pertinent | 0.39 | 0.57 | 0.13 | 2/3 | CamemBERT v2 | Le360 |
| Aïd Al-Adha 2027 : la décision revient au Roi, rappelle le gouvernement | pertinent | 0.82 | 0.56 | 0.20 | 3/3 | baseline | Medias24 |

### test_naturel_2

24 divergences : CamemBERT v2 a raison 20 fois, la baseline 4 fois.

| titre | étiquette | proba baseline | proba v1 | proba CamemBERT v2 | accord des graines | a raison | site |
|---|---|---:|---:|---:|---:|---|---|
| Agadir: plus de 6 millions de nuitées enregistrées avant les fêtes de fin d'année | non_pertinent | 0.59 | – | 0.05 | 3/3 | CamemBERT v2 | LesEco |
| Aéroports du Maroc : le trafic dépasse les 36 millions de passagers à fin novembre | non_pertinent | 0.31 | – | 0.03 | 3/3 | CamemBERT v2 | TelQuel |
| Crise de l'eau en Algérie: après avoir tout rompu, Alger quémande à Genève la «coopération» du Maroc | pertinent | 0.12 | – | 0.90 | 2/3 | CamemBERT v2 | Le360 |
| Dossier pratique : tailler le pommier en hiver sans perdre la récolte | pertinent | 0.28 | – | 0.96 | 3/3 | CamemBERT v2 | Agrimaroc |
| Errachidia: un nouveau marché pour la restauration du ksar Maâdid | non_pertinent | 0.64 | – | 0.13 | 2/3 | CamemBERT v2 | Le360 |
| Impôts, aides sociales, retraites : Les mesures détaillées par la Cheffe du gouvernement | non_pertinent | 0.36 | – | 0.03 | 3/3 | CamemBERT v2 | SNRTnews |
| Inflation au Maroc : les prix à la consommation en hausse de 2,9% en novembre | non_pertinent | 0.77 | – | 0.07 | 2/3 | CamemBERT v2 | Yabiladi |
| Inflation: hausse de l'IPC de 2,9% en novembre 2026 | non_pertinent | 0.88 | – | 0.17 | 3/3 | CamemBERT v2 | Challenge |
| Khalil Morad El Ghilali: “Le Maroc attend que d'autres viennent lui apprendre ce qu'il sait faire depuis mille ans” | non_pertinent | 0.38 | – | 0.04 | 3/3 | CamemBERT v2 | LesEco |
| L'ONMT vise 21,8 millions d'arrivées touristiques en 2027 | non_pertinent | 0.33 | – | 0.03 | 3/3 | CamemBERT v2 | Medias24 |
| L'année 2026 en passe d'être la plus chaude jamais enregistrée au Royaume-Uni | non_pertinent | 0.37 | – | 0.03 | 3/3 | CamemBERT v2 | SNRTnews |
| La DGI prévoit 137 MDH pour son nouvel institut de formation fiscale à Bouznika | non_pertinent | 0.39 | – | 0.04 | 3/3 | CamemBERT v2 | Medias24 |
| Les hébergements touristiques classés dépassent 39,1 millions de nuitées à fin octobre | non_pertinent | 0.54 | – | 0.04 | 3/3 | CamemBERT v2 | Yabiladi |
| Légumes rôtis au four, pois chiches & feta | non_pertinent | 0.31 | – | 0.04 | 3/3 | CamemBERT v2 | Aujourd'hui le Maroc |
| Près de 94.000 touristes russes au Maroc à fin octobre 2026 (ONMT) | non_pertinent | 0.34 | – | 0.03 | 3/3 | CamemBERT v2 | Medias24 |
| Recettes fiscales : le Maroc engrange 35,7 milliards de DH supplémentaires en onze mois | non_pertinent | 0.31 | – | 0.04 | 3/3 | CamemBERT v2 | TelQuel |
| Tanger-Tétouan, Nador West Med, Fès-Oujda: les nouveaux projets ferroviaires de l'ONCF | non_pertinent | 0.43 | – | 0.03 | 3/3 | CamemBERT v2 | Le360 |
| Tourisme : 21,8 millions d'arrivées en 2027, l'étape que se fixe l'ONMT avant 2030 | non_pertinent | 0.30 | – | 0.04 | 2/3 | CamemBERT v2 | TelQuel |
| Tourisme rural: la fréquentation ne suffit pas à créer de la richesse locale | non_pertinent | 0.37 | – | 0.04 | 2/3 | CamemBERT v2 | LesEco |
| Trafic aérien : Plus de 36 millions de passagers à fin novembre | non_pertinent | 0.31 | – | 0.04 | 3/3 | CamemBERT v2 | La Vie Eco |
| Cannabis légal : Pharma 50, nouvelle société du patron de Somacan | pertinent | 0.44 | – | 0.04 | 3/3 | baseline | TelQuel |
| Guinée. Siguiri: les commerçants privés de leur mine d'or, les orpailleurs expulsés | non_pertinent | 0.23 | – | 0.68 | 3/3 | baseline | Le360 |
| Infrastructures en Afrique: les télécoms captent 48 % des financements privés | non_pertinent | 0.29 | – | 0.94 | 3/3 | baseline | LesEco |
| L'ANEF réintroduit un faucon lanier dans son milieu naturel au Parc de Béni Snassen | non_pertinent | 0.17 | – | 0.95 | 3/3 | baseline | MAP Régional |

### test_archive

7 divergences : CamemBERT v2 a raison 6 fois, la baseline 1 fois.

| titre | étiquette | proba baseline | proba v1 | proba CamemBERT v2 | accord des graines | a raison | site |
|---|---|---:|---:|---:|---:|---|---|
| Al Sissi: Toutes les options sont "ouvertes" face à la crise du barrage de la Renaissance | non_pertinent | 0.60 | 0.56 | 0.04 | 3/3 | CamemBERT v2 | Hespress FR |
| COP27: Accord pour le mise en place d'un fonds d'aide aux PED impactés par le changement climatique | non_pertinent | 0.32 | 0.53 | 0.05 | 3/3 | CamemBERT v2 | Hespress FR |
| Casablanca : Intempéries, inondations, dégâts et dysfonctionnements, y-a-t-il un pilote dans l'avion gouvernemental ? | pertinent | 0.30 | 0.54 | 0.95 | 2/3 | CamemBERT v2 | Hespress FR |
| En images: la neige sublime les montagnes environnantes d'Oujda, un spectacle naturel rare | pertinent | 0.20 | 0.54 | 0.52 | 1/3 | CamemBERT v2 | Le360 |
| Inondation à l'Aéroport Oujda-Anjad : L'état des infrastructures mis en lumière en quelques heures de pluie | pertinent | 0.12 | 0.56 | 0.95 | 2/3 | CamemBERT v2 | Hespress FR |
| Inondations à Safi: un plan d'urgence pour la prise en charge des blessés | pertinent | 0.15 | 0.56 | 0.95 | 2/3 | CamemBERT v2 | Le360 |
| Inondations en Espagne: Le soutien du Maroc illustre "la profondeur des relations" entre les deux pays | non_pertinent | 0.15 | 0.53 | 0.95 | 2/3 | baseline | Hespress FR |
