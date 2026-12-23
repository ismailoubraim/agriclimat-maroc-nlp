# Résultats du module 4 : entités

Généré par `scripts/evaluer_entites.py` le 23/12/2026. Comparaison par article, sur les noms normalisés (guide : `docs/guide_entites_faits.md`).

## Jeu « reglage » (20 articles)

| modèle | type | annotées | précision | rappel | F1 |
|---|---|---:|---:|---:|---:|
| spaCy | LIEU | 56 | 0.53 | 0.88 | 0.66 |
| spaCy | BARRAGE | 35 | 0.00 | 0.00 | 0.00 |
| spaCy | ORGANISME | 43 | 0.39 | 0.51 | 0.44 |
| spaCy | CULTURE | 29 | 0.00 | 0.00 | 0.00 |
| spaCy | ensemble | 163 | 0.48 | 0.44 | 0.46 |
| CamemBERT NER | LIEU | 56 | 0.47 | 0.91 | 0.62 |
| CamemBERT NER | BARRAGE | 35 | 0.00 | 0.00 | 0.00 |
| CamemBERT NER | ORGANISME | 43 | 0.67 | 0.60 | 0.63 |
| CamemBERT NER | CULTURE | 29 | 0.00 | 0.00 | 0.00 |
| CamemBERT NER | ensemble | 163 | 0.52 | 0.47 | 0.50 |
| CamemBERT NER + dictionnaires | LIEU | 56 | 0.79 | 0.96 | 0.87 |
| CamemBERT NER + dictionnaires | BARRAGE | 35 | 1.00 | 0.97 | 0.99 |
| CamemBERT NER + dictionnaires | ORGANISME | 43 | 0.86 | 0.84 | 0.85 |
| CamemBERT NER + dictionnaires | CULTURE | 29 | 0.93 | 0.97 | 0.95 |
| CamemBERT NER + dictionnaires | ensemble | 163 | 0.87 | 0.93 | 0.90 |

**region_souss** : précision 1.00, rappel 1.00, F1 1.00 (4 vrais positifs, 0 faux positifs, 0 faux négatifs, 16 vrais négatifs).

### Écarts du modèle retenu (CamemBERT NER + dictionnaires, reglage)

- En trop, LIEU (14) : AI Massira, APNI, Agriculture Marocaine, CRC, Climate-Arid Stresses, Complexe horticole, EPSA, Hub régional des engrais, Institut africain de nutrition des plantes, Liège, MENA, Moyen-Orient et Afrique du Nord, Port de Saint-Pétersbourg, Saline Water Irrigation
- En trop, ORGANISME (6) : Centre de Relation Clientèle, FAR, GSP-FAO, Gestion Déléguée, Hydrocureuses, Sud-Sud
- En trop, CULTURE (2) : céréales, fruits
- Manqués, LIEU (2) : Moyen-Orient, Ukraine
- Manqués, BARRAGE (1) : Al Massira
- Manqués, ORGANISME (7) : APNI, Commune de Casablanca, Complexe horticole d'Agadir, EPSA, Forces armées royales, Fédération des chaînes de viande rouge, Fédération marocaine des acteurs du secteur de l'élevage
- Manqués, CULTURE (1) : fruits

## Jeu « test » (40 articles)

| modèle | type | annotées | précision | rappel | F1 |
|---|---|---:|---:|---:|---:|
| spaCy | LIEU | 131 | 0.61 | 0.77 | 0.68 |
| spaCy | BARRAGE | 30 | 0.00 | 0.00 | 0.00 |
| spaCy | ORGANISME | 82 | 0.45 | 0.48 | 0.46 |
| spaCy | CULTURE | 75 | 0.00 | 0.00 | 0.00 |
| spaCy | ensemble | 318 | 0.56 | 0.44 | 0.49 |
| CamemBERT NER | LIEU | 131 | 0.64 | 0.95 | 0.76 |
| CamemBERT NER | BARRAGE | 30 | 0.00 | 0.00 | 0.00 |
| CamemBERT NER | ORGANISME | 82 | 0.57 | 0.60 | 0.58 |
| CamemBERT NER | CULTURE | 75 | 0.00 | 0.00 | 0.00 |
| CamemBERT NER | ensemble | 318 | 0.62 | 0.54 | 0.58 |
| CamemBERT NER + dictionnaires | LIEU | 131 | 0.85 | 0.94 | 0.89 |
| CamemBERT NER + dictionnaires | BARRAGE | 30 | 1.00 | 0.93 | 0.97 |
| CamemBERT NER + dictionnaires | ORGANISME | 82 | 0.80 | 0.94 | 0.87 |
| CamemBERT NER + dictionnaires | CULTURE | 75 | 0.93 | 1.00 | 0.96 |
| CamemBERT NER + dictionnaires | ensemble | 318 | 0.87 | 0.95 | 0.91 |

**region_souss** : précision 1.00, rappel 0.83, F1 0.91 (5 vrais positifs, 0 faux positifs, 1 faux négatifs, 34 vrais négatifs).
- faux négatif : Grand oral de Fatima Ezzahra El Mansouri: «Les intermédiaires captent 45% du prix final, contre 20% pour les producteurs»

### Écarts du modèle retenu (CamemBERT NER + dictionnaires, test)

- En trop, LIEU (21) : Abdelkarim Kahttabi, Ambassadrice de France, Budget, Casablanca-Settat, Casablancais, Code des, Direction régionale de l'agricultu, Doukkala, IMBE, Ibn Battouta, Institut méditerranéen de biodiversité et d'écologie marine et continentale, Intérieur, Lahraouiyine Nord, Lundi, Oued El Abid, PDRMA, Rabat, Rajab, Rouge, Société régionale, Sud-est
- En trop, ORGANISME (19) : Académie de l'Eau, Comité national de lutte antiacridienne du Maroc, Commerce, DSA, Eau, Fonds Hassan II, Forum mondial pour l'agriculture (WAF) World Agriculture Forum, Fret, Géographie, Ingénieur agronome, Institut Marocain d'Intelligence Stratégique, Intérieur, Mutuelle agricole, Office britannique, PAMistes, Responsable, Transport, direction régionale de l'Agriculture, multiservices (SRM
- En trop, CULTURE (6) : bovins, céréales, fruits, fruits, fruits, fruits
- Manqués, LIEU (8) : Doukkala-Abda, El Abid, France, Fès, Lahraouiyine, M'Jaara, Meknès, mer Rouge
- Manqués, BARRAGE (2) : Abdelkrim Khattabi, Ibn Battouta
- Manqués, ORGANISME (5) : Chambre des représentants, Comité national de lutte antiacridienne, Direction des services agricoles, Fonds Hassan II pour le développement économique et social, IMBE
