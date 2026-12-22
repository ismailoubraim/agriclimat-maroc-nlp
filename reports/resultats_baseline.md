# Résultats des baselines de pertinence (module 2)

Généré par `scripts/entrainer_baseline.py` le 22/12/2026, à partir de `data/annotated/`. Relancer le script réécrit ce fichier.

- **Entrée** : `titre_propre` normalisé + `texte_normalise`. `type_source` et `source` ne servent qu'à l'évaluation par groupe (D8, D25).
- **Règle par mots-clés** : pertinent si le texte contient au moins un mot de `MOTS_THEME` (`src/classification/baseline.py`). Rien n'est appris.
- **TF-IDF + régression logistique** : mots et paires de mots, `class_weight="balanced"`. C et le seuil sont choisis sur la validation seulement (meilleur F1 de la classe pertinente).

Articles : train 394, validation 69, test_naturel 120, test_naturel_2 250, test_archive 65.

## 1. Choix sur la validation

- C retenu : **30**, seuil retenu : **0.3** (F1 validation 0.93).
- Meilleur F1 sur la validation pour chaque C (tous seuils confondus) :

| C | meilleur F1 | seuil |
|---:|---:|---:|
| 0.01 | 0.91 | 0.5 |
| 0.03 | 0.90 | 0.5 |
| 0.1 | 0.91 | 0.5 |
| 0.3 | 0.91 | 0.5 |
| 1 | 0.91 | 0.5 |
| 3 | 0.92 | 0.4 |
| 10 | 0.92 | 0.35 |
| 30 | 0.93 | 0.3 |
| 100 | 0.92 | 0.25 |

La validation ne compte que 69 articles : ce choix reste approximatif.

## 2. Scores globaux (classe pertinente)

| jeu · modèle | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| validation · mots-clés | 69 | 34 | 0.72 | 1.00 | 0.84 |
| validation · TF-IDF + LR | 69 | 34 | 0.87 | 1.00 | 0.93 |
| test_naturel · mots-clés | 120 | 9 | 0.31 | 1.00 | 0.47 |
| test_naturel · TF-IDF + LR | 120 | 9 | 0.53 | 0.89 | 0.67 |
| test_naturel_2 · mots-clés | 250 | 21 | 0.35 | 1.00 | 0.52 |
| test_naturel_2 · TF-IDF + LR | 250 | 21 | 0.50 | 0.90 | 0.64 |
| test_naturel_reunis · mots-clés | 370 | 30 | 0.34 | 1.00 | 0.50 |
| test_naturel_reunis · TF-IDF + LR | 370 | 30 | 0.51 | 0.90 | 0.65 |
| test_archive · mots-clés | 65 | 39 | 0.76 | 1.00 | 0.87 |
| test_archive · TF-IDF + LR | 65 | 39 | 0.90 | 0.90 | 0.90 |

## 3. Matrices de confusion (tests)

**test_naturel · mots-clés**

| | prédit pertinent | prédit non pertinent |
|---|---:|---:|
| vrai pertinent | 9 | 0 |
| vrai non pertinent | 20 | 91 |

**test_naturel · TF-IDF + LR**

| | prédit pertinent | prédit non pertinent |
|---|---:|---:|
| vrai pertinent | 8 | 1 |
| vrai non pertinent | 7 | 104 |

**test_naturel_2 · mots-clés**

| | prédit pertinent | prédit non pertinent |
|---|---:|---:|
| vrai pertinent | 21 | 0 |
| vrai non pertinent | 39 | 190 |

**test_naturel_2 · TF-IDF + LR**

| | prédit pertinent | prédit non pertinent |
|---|---:|---:|
| vrai pertinent | 19 | 2 |
| vrai non pertinent | 19 | 210 |

**test_naturel_reunis · mots-clés**

| | prédit pertinent | prédit non pertinent |
|---|---:|---:|
| vrai pertinent | 30 | 0 |
| vrai non pertinent | 59 | 281 |

**test_naturel_reunis · TF-IDF + LR**

| | prédit pertinent | prédit non pertinent |
|---|---:|---:|
| vrai pertinent | 27 | 3 |
| vrai non pertinent | 26 | 314 |

**test_archive · mots-clés**

| | prédit pertinent | prédit non pertinent |
|---|---:|---:|
| vrai pertinent | 39 | 0 |
| vrai non pertinent | 12 | 14 |

**test_archive · TF-IDF + LR**

| | prédit pertinent | prédit non pertinent |
|---|---:|---:|
| vrai pertinent | 35 | 4 |
| vrai non pertinent | 4 | 22 |

## 4. Scores par type de source et par site (D25)

**test_naturel · mots-clés**

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| rss | 120 | 9 | 0.31 | 1.00 | 0.47 | 20 | 0 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 5 | 5 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Aujourd'hui le Maroc | 4 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Challenge | 5 | 0 | 0.00 | – | – | 2 | 0 |
| Hespress FR | 1 | 0 | – | – | – | 0 | 0 |
| La Vie Eco | 3 | 0 | – | – | – | 0 | 0 |
| Le360 | 26 | 0 | 0.00 | – | – | 7 | 0 |
| LesEco | 15 | 0 | 0.00 | – | – | 2 | 0 |
| MAP Economie | 1 | 0 | – | – | – | 0 | 0 |
| MAP Express | 3 | 0 | – | – | – | 0 | 0 |
| MAP Général | 2 | 0 | – | – | – | 0 | 0 |
| MAP Régional | 2 | 0 | – | – | – | 0 | 0 |
| Medias24 | 7 | 3 | 0.75 | 1.00 | 0.86 | 1 | 0 |
| SNRTnews | 22 | 0 | 0.00 | – | – | 2 | 0 |
| TelQuel | 22 | 0 | 0.00 | – | – | 6 | 0 |
| Yabiladi | 2 | 0 | – | – | – | 0 | 0 |

**test_naturel · TF-IDF + LR**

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

**test_naturel_2 · mots-clés**

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| rss | 250 | 21 | 0.35 | 1.00 | 0.52 | 39 | 0 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 6 | 6 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Aujourd'hui le Maroc | 6 | 0 | – | – | – | 0 | 0 |
| Challenge | 9 | 0 | – | – | – | 0 | 0 |
| Hespress FR | 8 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| La Vie Eco | 15 | 2 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Le360 | 70 | 6 | 0.33 | 1.00 | 0.50 | 12 | 0 |
| LesEco | 34 | 1 | 0.08 | 1.00 | 0.15 | 11 | 0 |
| MAP Express | 9 | 0 | 0.00 | – | – | 1 | 0 |
| MAP Général | 1 | 0 | – | – | – | 0 | 0 |
| MAP Régional | 6 | 0 | 0.00 | – | – | 5 | 0 |
| Medias24 | 16 | 0 | 0.00 | – | – | 2 | 0 |
| SNRTnews | 21 | 0 | 0.00 | – | – | 2 | 0 |
| TelQuel | 24 | 4 | 0.57 | 1.00 | 0.73 | 3 | 0 |
| Yabiladi | 25 | 1 | 0.25 | 1.00 | 0.40 | 3 | 0 |

**test_naturel_2 · TF-IDF + LR**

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

**test_naturel_reunis · mots-clés**

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| rss | 370 | 30 | 0.34 | 1.00 | 0.50 | 59 | 0 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 11 | 11 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Aujourd'hui le Maroc | 10 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Challenge | 14 | 0 | 0.00 | – | – | 2 | 0 |
| Hespress FR | 9 | 1 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| La Vie Eco | 18 | 2 | 1.00 | 1.00 | 1.00 | 0 | 0 |
| Le360 | 96 | 6 | 0.24 | 1.00 | 0.39 | 19 | 0 |
| LesEco | 49 | 1 | 0.07 | 1.00 | 0.13 | 13 | 0 |
| MAP Economie | 1 | 0 | – | – | – | 0 | 0 |
| MAP Express | 12 | 0 | 0.00 | – | – | 1 | 0 |
| MAP Général | 3 | 0 | – | – | – | 0 | 0 |
| MAP Régional | 8 | 0 | 0.00 | – | – | 5 | 0 |
| Medias24 | 23 | 3 | 0.50 | 1.00 | 0.67 | 3 | 0 |
| SNRTnews | 43 | 0 | 0.00 | – | – | 4 | 0 |
| TelQuel | 46 | 4 | 0.31 | 1.00 | 0.47 | 9 | 0 |
| Yabiladi | 27 | 1 | 0.25 | 1.00 | 0.40 | 3 | 0 |

**test_naturel_reunis · TF-IDF + LR**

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

**test_archive · mots-clés**

| type_source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| archive_aleatoire | 21 | 4 | 0.57 | 1.00 | 0.73 | 3 | 0 |
| archive_ciblee | 44 | 35 | 0.80 | 1.00 | 0.89 | 9 | 0 |

| source | articles | pertinents | précision | rappel | F1 | faux positifs | faux négatifs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Agrimaroc | 12 | 9 | 0.75 | 1.00 | 0.86 | 3 | 0 |
| Hespress FR | 22 | 11 | 0.61 | 1.00 | 0.76 | 7 | 0 |
| Le360 | 16 | 10 | 0.83 | 1.00 | 0.91 | 2 | 0 |
| LesEco | 15 | 9 | 1.00 | 1.00 | 1.00 | 0 | 0 |

**test_archive · TF-IDF + LR**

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

## 5. Mots les plus influents (TF-IDF + LR)

Coefficients de la régression : un coefficient positif pousse vers « pertinent », un négatif vers « non pertinent ».

| rang | vers pertinent | coef. | vers non pertinent | coef. |
|---:|---|---:|---|---:|
| 1 | eau | 5.09 | sud | -2.10 |
| 2 | agricole | 4.49 | tunisie | -2.03 |
| 3 | hydrique | 3.39 | groupe | -1.91 |
| 4 | sécheresse | 2.71 | algérie | -1.83 |
| 5 | cheptel | 2.68 | santé | -1.81 |
| 6 | agriculture | 2.67 | utiliser | -1.69 |
| 7 | agriculteur | 2.59 | espèce | -1.61 |
| 8 | campagne | 2.43 | administration | -1.54 |
| 9 | climatique | 2.42 | cause | -1.50 |
| 10 | campagne agricole | 2.41 | centre | -1.48 |
| 11 | meknès | 2.31 | numérique | -1.48 |
| 12 | stress | 2.31 | europe | -1.48 |
| 13 | précipitation | 2.27 | dimanche | -1.46 |
| 14 | barrage | 2.22 | espagne | -1.44 |
| 15 | eau potable | 2.21 | pouvoir | -1.43 |
| 16 | potable | 2.21 | sortir | -1.40 |
| 17 | green | 2.19 | offrir | -1.39 |
| 18 | num tonne | 2.17 | territoire | -1.38 |
| 19 | m3 | 2.16 | capital | -1.36 |
| 20 | filière | 2.15 | considérer | -1.35 |

**Mots liés aux sites** (coefficient, « absent » s'il n'est pas dans le vocabulaire) :

`agrimaroc` absent, `le360` absent, `hespress` absent, `telquel` absent, `medias24` absent, `snrtnews` absent, `leseco` absent, `challenge` -0.29, `yabiladi` absent, `map` absent, `quotidien` 0.08, `assabah` absent, `lire` -0.27, `vidéo` -0.13

## 6. Erreurs sur les tests (TF-IDF + LR)

Étiquette = annotation de référence ; proba = probabilité « pertinent » du modèle (seuil 0.3). Le site est indiqué pour l'analyse, le modèle ne le voit pas.

**test_naturel**

| type | titre | étiquette | proba | site |
|---|---|---|---:|---|
| faux positif | Chbika: le Maroc accélère son ambition de hub de l'hydrogène vert | non_pertinent | 0.55 | Challenge |
| faux positif | JNI 2026 : le Maroc génère 27 millions de tonnes de déchets par an, dont 7 millions d'origine industrielle | non_pertinent | 0.52 | TelQuel |
| faux positif | ONCF : Un chiffre d'affaires de 2,7 milliards DH à fin novembre | non_pertinent | 0.45 | Aujourd'hui le Maroc |
| faux positif | Déchets à Casablanca: un marché de 1,2 milliard de dollars en ligne de mire… | non_pertinent | 0.40 | Challenge |
| faux positif | Un taux d'avancement de 76%: le port Dakhla Atlantique comme vous ne l'avez encore jamais vu | non_pertinent | 0.39 | Le360 |
| faux positif | Commerce extérieur : en dix ans, le Maroc a gagné 16.000 importateurs pour seulement 700 exportateurs | non_pertinent | 0.33 | TelQuel |
| faux positif | Investissements touristiques: la SMIT veut mobiliser plus de 50 MMDH d'ici 2031 | non_pertinent | 0.30 | LesEco |
| faux négatif | Un Penicillium de post-récolte inédit trouvé sur les agrumes marocains | pertinent | 0.23 | Agrimaroc |

**test_naturel_2**

| type | titre | étiquette | proba | site |
|---|---|---|---:|---|
| faux positif | Inflation: hausse de l'IPC de 2,9% en novembre 2026 | non_pertinent | 0.88 | Challenge |
| faux positif | Inflation au Maroc : les prix à la consommation en hausse de 2,9% en novembre | non_pertinent | 0.77 | Yabiladi |
| faux positif | Errachidia: un nouveau marché pour la restauration du ksar Maâdid | non_pertinent | 0.64 | Le360 |
| faux positif | Ramadan: 2.000 tonnes de poisson blanc pour le marché local | non_pertinent | 0.62 | LesEco |
| faux positif | Agadir: plus de 6 millions de nuitées enregistrées avant les fêtes de fin d'année | non_pertinent | 0.59 | LesEco |
| faux positif | Les hébergements touristiques classés dépassent 39,1 millions de nuitées à fin octobre | non_pertinent | 0.54 | Yabiladi |
| faux positif | Tanger-Tétouan, Nador West Med, Fès-Oujda: les nouveaux projets ferroviaires de l'ONCF | non_pertinent | 0.43 | Le360 |
| faux positif | La DGI prévoit 137 MDH pour son nouvel institut de formation fiscale à Bouznika | non_pertinent | 0.39 | Medias24 |
| faux positif | Khalil Morad El Ghilali: “Le Maroc attend que d'autres viennent lui apprendre ce qu'il sait faire depuis mille ans” | non_pertinent | 0.38 | LesEco |
| faux positif | Tourisme rural: la fréquentation ne suffit pas à créer de la richesse locale | non_pertinent | 0.37 | LesEco |
| faux positif | L'année 2026 en passe d'être la plus chaude jamais enregistrée au Royaume-Uni | non_pertinent | 0.37 | SNRTnews |
| faux positif | Impôts, aides sociales, retraites : Les mesures détaillées par la Cheffe du gouvernement | non_pertinent | 0.36 | SNRTnews |
| faux positif | Près de 94.000 touristes russes au Maroc à fin octobre 2026 (ONMT) | non_pertinent | 0.34 | Medias24 |
| faux positif | L'ONMT vise 21,8 millions d'arrivées touristiques en 2027 | non_pertinent | 0.33 | Medias24 |
| faux positif | Légumes rôtis au four, pois chiches & feta | non_pertinent | 0.31 | Aujourd'hui le Maroc |
| faux positif | Recettes fiscales : le Maroc engrange 35,7 milliards de DH supplémentaires en onze mois | non_pertinent | 0.31 | TelQuel |
| faux positif | Aéroports du Maroc : le trafic dépasse les 36 millions de passagers à fin novembre | non_pertinent | 0.31 | TelQuel |
| faux positif | Trafic aérien : Plus de 36 millions de passagers à fin novembre | non_pertinent | 0.31 | La Vie Eco |
| faux positif | Tourisme : 21,8 millions d'arrivées en 2027, l'étape que se fixe l'ONMT avant 2030 | non_pertinent | 0.30 | TelQuel |
| faux négatif | Dossier pratique : tailler le pommier en hiver sans perdre la récolte | pertinent | 0.28 | Agrimaroc |
| faux négatif | Crise de l'eau en Algérie: après avoir tout rompu, Alger quémande à Genève la «coopération» du Maroc | pertinent | 0.12 | Le360 |

**test_archive**

| type | titre | étiquette | proba | site |
|---|---|---|---:|---|
| faux positif | ORMVA de la Moulouya : Mohamed Yacoubi directeur | non_pertinent | 0.92 | Agrimaroc |
| faux positif | En Tunisie, à cause de la sécheresse des agriculteurs sont appelés à éviter de planifier des cultures irriguées | non_pertinent | 0.83 | Agrimaroc |
| faux positif | Al Sissi: Toutes les options sont "ouvertes" face à la crise du barrage de la Renaissance | non_pertinent | 0.60 | Hespress FR |
| faux positif | COP27: Accord pour le mise en place d'un fonds d'aide aux PED impactés par le changement climatique | non_pertinent | 0.32 | Hespress FR |
| faux négatif | Casablanca : Intempéries, inondations, dégâts et dysfonctionnements, y-a-t-il un pilote dans l'avion gouvernemental ? | pertinent | 0.30 | Hespress FR |
| faux négatif | En images: la neige sublime les montagnes environnantes d'Oujda, un spectacle naturel rare | pertinent | 0.20 | Le360 |
| faux négatif | Inondations à Safi: un plan d'urgence pour la prise en charge des blessés | pertinent | 0.15 | Le360 |
| faux négatif | Inondation à l'Aéroport Oujda-Anjad : L'état des infrastructures mis en lumière en quelques heures de pluie | pertinent | 0.12 | Hespress FR |
