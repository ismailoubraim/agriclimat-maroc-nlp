# Veille automatique sur l'eau, le climat et l'agriculture au Maroc, avec un zoom sur Souss-Massa

Rapport de projet NLP, décembre 2026.

## 1. Contexte et objectif

L'eau, le climat et l'agriculture sont liés au Maroc : une année sèche vide les
barrages, réduit les récoltes et fait monter les prix. La région Souss-Massa
est très concernée, car elle exporte des fruits et légumes et dépend de l'irrigation,
des nappes et du dessalement. L'information existe, mais elle est dispersée
dans des dizaines d'articles par jour.

Le projet construit une chaîne qui collecte la presse francophone marocaine,
garde les articles utiles, en extrait des informations structurées et les
présente dans un dashboard. C'est un projet d'apprentissage : chaque module
compare une méthode simple à une méthode plus lourde, et garde la meilleure
d'après une mesure.

```
collecte → nettoyage → pertinence → type d'événement → entités → faits chiffrés → thèmes
  (0)         (1)          (2)            (3)             (4)         (5)          (6)
        MongoDB (articles, annotations)       →       MySQL       →       dashboard Streamlit
```

## 2. Corpus

Deux origines, toujours distinguées :

- **le flux quotidien** : 15 flux RSS de médias marocains, collectés chaque jour
  depuis le 17 décembre 2026 ;
- **une archive** (2016 à 2026) tirée des plans de site de quatre médias : une
  partie choisie par mots-clés (« ciblée »), une partie au hasard
  (« aléatoire »). Sans elle, il n'y aurait presque pas d'articles pertinents
  pour entraîner un modèle.

La collecte respecte `robots.txt`, avec un délai entre deux requêtes.

État du corpus utilisé pour tous les résultats de ce rapport (23 décembre 2026,
avant la collecte du soir ; le dashboard, lui, continue de grandir) :

| origine | gardés | écartés | échec d'extraction |
|---|---:|---:|---:|
| flux quotidien | 1 381 | 164 | 28 |
| archive ciblée | 292 | 5 | 3 |
| archive aléatoire | 136 | 10 | 4 |
| **total (2 023)** | **1 809** | **179** | **35** |

Les articles écartés sont surtout des quasi-doublons (142) : une même dépêche
reprise par plusieurs médias. On garde l'article le plus ancien et on y note les
reprises.

**Nettoyage.** Le texte d'origine n'est jamais modifié. Deux versions sont
ajoutées : `texte_propre` (sans publicités ni signatures, pour CamemBERT et
l'extraction) et `texte_normalise` (lemmes sans mots vides, pour TF-IDF et LDA).
Les noms de médias sont retirés : sinon, un modèle apprend à reconnaître le
site plutôt que le sujet.

## 3. Annotation

**L'annotation est faite surtout par un modèle de langue** (Claude Code), avec
un guide écrit pour chaque tâche, sans voir la source, la date ni les
prédictions des modèles.

| tâche | articles annotés | vérification humaine |
|---|---:|---|
| pertinence | 1 035, dont 18 par un humain | échantillon de 30 relu ; accord de 16 sur 18 avec les étiquettes humaines (kappa 0,78) |
| type d'événement | 372 | aucune |
| entités et faits | 60 (20 réglage, 40 test) | aucune |

Conséquence : les scores mesurent surtout l'accord avec ce modèle de langue, pas
avec un expert humain.

## 4. Méthode et résultats par module

Règle commune : les réglages et le choix du modèle se font hors du test, et le
test sert une fois, à la fin.

### 4.1 Pertinence

Question : l'article parle-t-il d'eau, de climat ou d'agriculture au Maroc ?
Comparaison entre TF-IDF + régression logistique (baseline) et CamemBERT
fine-tuné sur 394 articles. Test : 370 articles du flux réel, dont 30
pertinents.

| modèle | précision | rappel | F1 |
|---|---:|---:|---:|
| TF-IDF + régression logistique | 0,51 | 0,90 | 0,65 |
| CamemBERT v2, moyenne de 3 graines | 0,73 ± 0,18 | 0,79 ± 0,15 | 0,75 ± 0,13 |
| CamemBERT v2, graine retenue sur la validation (43) | 0,85 | 0,93 | 0,89 |

**CamemBERT varie beaucoup selon la graine** : le 0,89 est celui du modèle
utilisé, mais la moyenne (0,75) décrit mieux la méthode. Contrôle sur des
articles nouveaux : 70 des 85 articles du flux classés pertinents l'étaient
vraiment (précision 0,82).

### 4.2 Type d'événement

Six catégories (et « autre », presque vide) : météo et inondations, sécheresse
et ressources, infrastructures de l'eau, production agricole, marchés et prix,
politiques et aides. Les articles qui racontent le même événement sont dans un
seul jeu. Train 232, validation 44, test 95.

| modèle | F1 macro validation | F1 macro test | exactitude test |
|---|---:|---:|---:|
| catégorie majoritaire | 0,05 | 0,09 | 0,37 |
| **TF-IDF + régression logistique** | 0,92 | **0,75** | 0,73 |
| zero-shot NLI (mDeBERTa, sans entraînement) | 0,49 | 0,45 | 0,47 |

Le modèle simple gagne nettement. Son exactitude sur le test est comprise entre
0,63 et 0,81 (intervalle à 95 %) : la validation, trop petite, était trop
optimiste. Sur les premiers articles nouveaux, la
probabilité donnée par le modèle est basse (0,18 à 0,29) : ses choix sont peu sûrs.
Un notebook CamemBERT est prêt pour ces mêmes jeux, mais il n'a pas encore été
lancé.

### 4.3 Entités

Quatre types : lieu, barrage, organisme, culture (élevage compris). F1 sur les
40 articles de test (318 noms) :

| modèle | lieu | barrage | organisme | culture | ensemble |
|---|---:|---:|---:|---:|---:|
| spaCy seul | 0,68 | 0,00 | 0,46 | 0,00 | 0,49 |
| CamemBERT NER seul | 0,76 | 0,00 | 0,58 | 0,00 | 0,58 |
| **CamemBERT NER + dictionnaires** | 0,89 | 0,97 | 0,87 | 0,96 | **0,91** |

Les modèles génériques ne connaissent ni les barrages ni les cultures. Les
dictionnaires apportent ces deux types et réunissent les variantes d'un nom.

Le champ `region_souss` indique si l'article porte sur Souss-Massa : précision
1,00 et rappel 0,83, mais sur 6 cas positifs seulement.

### 4.4 Faits chiffrés

Des règles repèrent un nombre et son unité, en déduisent l'indicateur, puis
cherchent le sujet, la date et le lieu les plus proches. La phrase source est
toujours gardée.

| jeu | mesure | précision | rappel | F1 |
|---|---|---:|---:|---:|
| réglage (20 articles, 92 faits) | fait complet | 0,79 | 0,77 | 0,78 |
| test (40 articles, 165 faits) | indicateur + valeur + unité | 0,89 | 0,81 | 0,85 |
| test (40 articles, 165 faits) | **fait complet** | 0,38 | 0,35 | **0,36** |

Le bon chiffre est en général trouvé, mais seul un fait sur trois environ est entièrement
juste. **Le point faible est le sujet**, correct dans 60 % des cas (date 89 %,
lieu 92 %). L'écart avec le jeu de réglage montre un surajustement : 20
articles ne suffisent pas pour écrire des règles générales.

### 4.5 Thèmes

LDA et BERTopic sont lancés avec 3 graines sur les 371 articles pertinents.

| méthode | nombre de thèmes | cohérence NPMI | stabilité entre graines |
|---|---|---|---:|
| LDA | 8 / 8 / 8 | 0,213 / 0,159 / 0,202 | 0,39 |
| **BERTopic** | 14 / 11 / 14 | 0,287 / 0,289 / 0,288 | 0,68 |

BERTopic est retenu. Ses thèmes sont aussi plus faciles à nommer : remplissage
des barrages, dessalement, exportations de fruits et légumes, Aïd al-Adha et
cheptel, Génération Green… En contrepartie, il laisse environ 80 articles sans
thème ; on les rattache au thème le plus proche, avec moins de certitude.

## 5. Analyse des erreurs

- **Pertinence** : 9 des 15 faux positifs du flux parlent d'énergie ou de
  biodiversité. Plusieurs citent un organisme dont le nom contient « eau »
  (Agence nationale des eaux et forêts) : le modèle semble réagir au mot.
- **Type d'événement** : la catégorie « politiques et aides » attire trop
  d'articles (précision 0,42), surtout sur la production agricole. La moitié
  des articles sur la sécheresse sont manqués (rappel 0,47), souvent rangés dans
  les infrastructures : le vocabulaire de l'eau est le même.
- **Entités** : noms coupés ou trop longs (« Institut méditerranéen de
  biodiversité… » classé comme lieu), organismes rares absents du
  dictionnaire, barrages au nom ambigu (Ibn Battouta, Abdelkrim Khattabi).
- **Faits** :
  - un mot générique remplace le vrai sujet (« budget » au lieu de
    « irrigation ») ;
  - les listes « X à 63,5 %, Y à 85,6 % » décalent les noms et les chiffres ;
  - les tableaux par barrage ne sont pas lus ;
  - un volume d'eau dessalée est pris pour celui d'un barrage.

## 6. Dashboard

Le dashboard Streamlit lit MySQL, qui contient les titres, un court extrait, le lien et
les résultats, mais pas le texte complet. Il a six pages : vue générale,
Souss-Massa, barrages et faits chiffrés (avec phrase source et lien), thèmes et
entités (avec une carte), recherche, méthode et limites.

Le flux quotidien et l'archive ne sont jamais confondus, et les reprises ne
comptent pas comme de nouveaux articles. Chaque soir à 19 h, une tâche planifiée
collecte, analyse et met à jour MySQL. L'échec d'une étape d'analyse ne bloque pas
la collecte.

## 7. Limites

1. **Annotation par un modèle de langue**, avec peu de relecture humaine, et
   aucune pour les types, les entités et les faits.
2. **Petits jeux de test** (40 à 370 articles) : quelques articles suffisent à
   déplacer un score.
3. **CamemBERT dépend de la graine** (± 0,13 de F1 pour la pertinence).
4. **Même annotateur pour le test et les règles** (entités et faits) : ces
   scores sont probablement un peu optimistes.
5. **L'archive est surtout choisie par mots-clés** et vient de quatre médias.
   Les évolutions avant décembre 2026 ne mesurent pas toute l'actualité.
6. **Presse francophone seulement** : la presse arabophone est absente.
7. **Faits chiffrés à vérifier** : ils aident à trouver une information, pas à la
   certifier.

## 8. Perspectives

- Faire relire par un humain un échantillon de types, d'entités et de faits.
- Entraîner CamemBERT sur les types d'événement (notebook 03, prêt).
- Refaire la règle du sujet des faits (listes, tableaux, sujets génériques) et la
  mesurer sur un nouveau jeu de test.
- Réentraîner la pertinence avec les faux positifs du flux.
- Accumuler plusieurs mois de flux pour mesurer de vraies évolutions.
- Ajouter la presse arabophone.
