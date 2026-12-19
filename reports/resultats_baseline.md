# Résultats des baselines de pertinence (module 2)

Généré par `scripts/entrainer_baseline.py` le 19/12/2026, à partir de `data/annotated/`. Relancer le script réécrit ce fichier.

- **Entrée** : `titre_propre` normalisé + `texte_normalise`. `type_source` et `source` ne servent qu'à l'évaluation par groupe (D8, D25).
- **Règle par mots-clés** : pertinent si le texte contient au moins un mot de `MOTS_THEME` (`src/classification/baseline.py`). Rien n'est appris.
- **TF-IDF + régression logistique** : mots et paires de mots, `class_weight="balanced"`. C et le seuil sont choisis sur la validation seulement (meilleur F1 de la classe pertinente).

Articles : train 394, validation 69, test_naturel 120, test_archive 65.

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

La validation ne compte que 70 articles : ce choix reste approximatif.

## 2. Scores globaux (classe pertinente)

| jeu · modèle | articles | pertinents | précision | rappel | F1 |
|---|---:|---:|---:|---:|---:|
| validation · mots-clés | 69 | 34 | 0.72 | 1.00 | 0.84 |
| validation · TF-IDF + LR | 69 | 34 | 0.87 | 1.00 | 0.93 |
| test_naturel · mots-clés | 120 | 9 | 0.31 | 1.00 | 0.47 |
| test_naturel · TF-IDF + LR | 120 | 9 | 0.53 | 0.89 | 0.67 |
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
