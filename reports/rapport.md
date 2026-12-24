# AgriClimat Maroc : veille automatique sur l'eau, le climat et l'agriculture

Rapport de projet NLP, décembre 2026.

## 1. Contexte et objectif

L'eau, le climat et l'agriculture sont liés au Maroc : une année sèche vide les
barrages, réduit les récoltes et fait monter les prix. L'information existe, mais
elle est dispersée dans des dizaines d'articles par jour.

AgriClimat Maroc porte sur tout le pays. Une vue du dashboard est consacrée à la
région Souss-Massa, très concernée : elle exporte des fruits et légumes et dépend de
l'irrigation, des nappes et du dessalement.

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

État du corpus utilisé pour les évaluations de ce rapport (23 décembre 2026,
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
prédictions des modèles. Le guide des types (version 1.1) a été validé par l'auteur du projet.

| tâche | articles annotés | vérification humaine |
|---|---:|---|
| pertinence | 1 035, dont 18 par un humain | échantillon de 30 relu ; accord de 16 sur 18 avec les étiquettes humaines (kappa 0,78), que l'annotateur avait déjà vues |
| type d'événement | 372 | 30 types relus ; 29 validés, 1 corrigé |
| entités et faits, première version | 60 (20 réglage, 40 test) | 20 entités extraites relues, 20 validées ; aucune pour ces faits |
| faits fiables, seconde version | 100 (60 réglage, 40 nouveau test) | 20 faits extraits contrôlés avec leur phrase source, 0 erreur |

Conséquence : les scores mesurent surtout l'accord avec ce modèle de langue, pas
avec un expert humain.

**Relecture par l'auteur** (23 décembre 2026 ; types et entités tirés au hasard
dans `dashboard/relecture.py`, faits contrôlés à la main).

| élément relu | validés | taux d'accord | intervalle à 95 % |
|---|---:|---:|---|
| types d'événement | 29 sur 30 | 97 % | 83 à 99 % |
| entités extraites | 20 sur 20 | 100 % | 84 à 100 % |
| faits fiables extraits | 20 sur 20 | 100 % | 84 à 100 % |

Ces résultats sont à lire avec prudence :

- **Les échantillons sont petits** : 20 sur 20 reste compatible avec environ 16 %
  d'erreurs.
- **Les oublis ne sont pas mesurés** : on a relu ce que le programme a extrait, pas
  les entités ni les faits qu'il a manqués. Seul le rappel du test en donne une
  idée (0,96 pour les entités, 0,75 pour les faits fiables).
- La proposition était affichée avant la réponse, ce qui pousse à l'accepter.

Pour les types, 28 articles sur 30 avaient été annotés (27 validés) et 2 classés par
CamemBERT (2 validés). Le seul désaccord de toute la relecture :

| désaccord | proposé | réponse de l'auteur |
|---|---|---|
| « Récession, sécheresse, psychose collective... le CMC dissèque » | production agricole | sécheresse et ressources |

Cet article est dans le jeu de test. L'étiquette et les scores n'ont pas été
modifiés. Un seul désaccord ne montre pas d'erreur systématique.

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
seul jeu. Train 232, validation 44, test 95 (le seul article « autre » est mis de côté).

| modèle | F1 macro validation | F1 macro test | exactitude test |
|---|---:|---:|---:|
| catégorie majoritaire | 0,05 | 0,09 | 0,37 |
| zero-shot NLI (mDeBERTa, sans entraînement) | 0,49 | 0,45 | 0,47 |
| TF-IDF + régression logistique | 0,92 | 0,75 | 0,73 |
| **CamemBERT, moyenne de 3 graines** | 0,84 ± 0,01 | **0,83 ± 0,04** | 0,84 ± 0,03 |
| CamemBERT, graine choisie sur la validation (43) | 0,83 | 0,80 | 0,81 |

**CamemBERT est adopté**, selon une règle fixée avant la comparaison : une
moyenne supérieure à 0,75, et une graine choisie qui a plus souvent raison que
TF-IDF quand ils sont en désaccord. Sur 21 désaccords, elle a raison 13 fois,
TF-IDF 5 fois, aucun des deux 3 fois.

| catégorie (articles de test) | TF-IDF | CamemBERT, moyenne | graine 43 |
|---|---:|---:|---:|
| infrastructures de l'eau (10) | 0,77 | 0,76 ± 0,04 | 0,72 |
| marchés et prix (16) | 0,83 | 0,90 ± 0,02 | 0,91 |
| météo et inondations (5) | 1,00 | 0,97 ± 0,05 | 0,91 |
| politiques et aides (10) | 0,55 | 0,72 ± 0,07 | 0,67 |
| production agricole (35) | 0,74 | 0,90 ± 0,02 | 0,88 |
| sécheresse et ressources (19) | 0,64 | 0,74 ± 0,07 | 0,69 |

Le gain se voit surtout sur l'archive (exactitude de 0,67 à 0,83 en moyenne, 64
articles). Sur le flux, les deux modèles se valent (0,84 et 0,86, 31 articles).

**Pourquoi TF-IDF passait-il de 0,92 en validation à 0,75 au test ?**

- Le réglage du modèle (C) a été choisi sur ces mêmes 44 articles, parmi 7
  valeurs : on garde la plus flatteuse (les autres donnent de 0,82 à 0,90).
- Les articles de validation sont plus faciles. En validation croisée, sans
  aucun choix de réglage, ils donnent 0,86 et ceux du test 0,77.
- Le test contient deux fois plus de production agricole (37 % contre 18 %), une
  catégorie que TF-IDF confond avec les politiques agricoles.
- Le hasard seul n'explique pas l'écart : parmi 5 000 tirages de 44 articles dans le
  test, 0,4 % atteignent 0,92.

Le score du test est donc le bon ordre de grandeur, pas celui de la validation.

**Une probabilité basse annonce souvent une erreur** (AUC de 0,83 en validation
et 0,72 au test). Sous 0,44, seuil choisi sur la validation, le dashboard affiche
« incertain ». Sur le test, l'exactitude est de 0,73 sous ce seuil et de 0,87
au-dessus. L'indication est utile mais large : elle touche 41 articles sur 95.

### 4.3 Entités

Quatre types : lieu, barrage, organisme, culture (élevage compris). F1 sur les
40 articles de test (318 noms) :

| modèle | lieu | barrage | organisme | culture | ensemble |
|---|---:|---:|---:|---:|---:|
| spaCy seul | 0,68 | 0,00 | 0,46 | 0,00 | 0,49 |
| CamemBERT NER seul | 0,77 | 0,00 | 0,59 | 0,00 | 0,58 |
| **CamemBERT NER + dictionnaires** | 0,90 | 0,97 | 0,87 | 0,96 | **0,91** |

Les modèles génériques ne connaissent ni les barrages ni les cultures. Les
dictionnaires apportent ces deux types et réunissent les variantes d'un nom.
Ces scores ont été recalculés après la correction des sigles (partie 5), sur un
test déjà vu : ils montrent l'absence de régression, pas un progrès.

Le champ `region_souss` indique si l'article porte sur Souss-Massa : précision
1,00 et rappel 0,83, mais sur 6 cas positifs seulement.

### 4.4 Faits chiffrés

**Première version : tous les indicateurs.** Des règles repèrent un nombre et son
unité, en déduisent l'indicateur (taux, volume, pluie, surface, production, prix,
montant), puis cherchent le sujet, la date et le lieu les plus proches. Au test,
le nombre est en général juste, mais le fait complet est rarement bon : le sujet
n'est correct que dans 60 % des cas. Un tel résultat ne peut pas être affiché.

**Seconde version : les faits « fiables ».** On se limite au taux de remplissage
et au volume stocké d'un barrage **nommé**, dans la même proposition que le
nombre. Les gains, capacités, dotations par habitant, comparaisons et totaux sont
exclus. Le lieu est le bassin du barrage, pris dans le dictionnaire. Un taux
hors de 0 à 100 % ou un volume supérieur à la capacité connue est refusé. Un
nouveau test de 40 articles a été annoté avant d'écrire les règles, et l'ancien
test est devenu un jeu de réglage.

| version | test | faits annotés | précision | rappel | F1 |
|---|---|---:|---:|---:|---:|
| 1. tous les faits | 40 articles | 165 | 0,38 | 0,35 | 0,36 |
| **2. faits fiables** | 40 autres articles, citant un barrage | 159 | **0,99** | **0,75** | **0,86** |

Les deux lignes ne mesurent pas la même tâche : la seconde est plus étroite et
plus facile. Le progrès vient surtout du choix de ne garder que ce qui est sûr.

À lire avec prudence :

- sur 121 faits trouvés, 85 viennent de quatre articles rédigés sur le même
  modèle ; en dehors d'eux, la précision est de 0,97 (35 sur 36) ;
- l'annotateur a lu le test avant d'écrire les règles : un test annoté par une
  autre personne serait plus sévère.

La précision dépasse le seuil de 0,80 fixé à l'avance : le dashboard affiche donc
ces faits, et eux seuls. Les autres restent en base, sans être montrés.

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
- **Type d'événement** : avec CamemBERT, la principale confusion reste entre
  sécheresse et infrastructures (5 articles sur 19) : le vocabulaire de l'eau est
  le même. TF-IDF rangeait aussi 9 articles de production agricole dans les
  politiques ; CamemBERT n'en garde que 2.
- **Entités** : noms coupés ou trop longs (« Institut méditerranéen de
  biodiversité… » classé comme lieu), organismes rares absents du
  dictionnaire, barrages au nom ambigu (Ibn Battouta, Abdelkrim Khattabi).
- **Sigles** : des sigles étaient pris pour des lieux (STEP, station d'épuration ;
  RN1, une route). Un sigle inconnu n'est plus jamais un lieu.
- **Chiffres romains** : « Hassan II » était confondu avec « Hassan 1er », deux
  barrages différents. Erreur trouvée en relisant les faits, puis corrigée.
- **Faits fiables** : la seule erreur du test prend la capacité d'un barrage en
  construction (M'dez, 700 millions de m³) pour un volume stocké. Les oublis
  viennent surtout de phrases que les règles ne savent pas lire : 33 des 39 faits
  manqués concernent un barrage connu. Les 6 autres portent un nom absent du
  dictionnaire (Rkiza, Daourat…).
- **Faits, première version** :
  - un mot générique remplace le vrai sujet (« budget » au lieu de
    « irrigation ») ;
  - les listes « X à 63,5 %, Y à 85,6 % » décalent les noms et les chiffres ;
  - les tableaux par barrage ne sont pas lus ;
  - un volume d'eau dessalée est pris pour celui d'un barrage.

## 6. Dashboard

Le dashboard Streamlit lit MySQL, qui contient les titres, un court extrait, le lien et
les résultats, mais pas le texte complet. Il a six pages : vue générale,
Souss-Massa, barrages (faits fiables, avec phrase source et lien), thèmes et
entités (avec une carte), recherche, méthode et limites.

Le flux quotidien et l'archive ne sont jamais confondus, et les reprises ne
comptent pas comme de nouveaux articles. Une page séparée (`dashboard/relecture.py`)
permet à un humain de relire 30 types et 20 entités, et calcule le taux d'accord.
Chaque soir à 19 h, une tâche planifiée collecte, analyse et met à jour MySQL.
L'échec d'une étape d'analyse ne bloque pas la collecte.

## 7. Limites

1. **Annotation surtout par un modèle de langue**, avec peu de relecture humaine :
   30 types, 20 entités et 20 faits. Elle ne mesure ni les entités ni les faits
   oubliés (partie 3).
2. **Petits jeux de test** (40 à 370 articles) : quelques articles suffisent à
   déplacer un score. Certaines catégories n'y ont que 5 ou 10 articles.
3. **CamemBERT dépend de la graine** (± 0,13 de F1 pour la pertinence, ± 0,04
   pour les types).
4. **Test des faits lu avant d'écrire les règles.** Le même modèle de langue a
   annoté le test, puis écrit les règles (entités et faits). La précision de 0,99
   est donc probablement optimiste ; de plus, 85 des 121 faits trouvés viennent
   de quatre articles au même format.
5. **Peu d'articles sur Souss-Massa** : 55 sur 393 (14 %) dans le dashboard au 23
   décembre, et 13 faits fiables sur ses barrages. La détection de la région n'a
   été testée que sur 6 cas positifs. La vue régionale donne des exemples, pas des
   tendances.
6. **L'archive est surtout choisie par mots-clés** et vient de quatre médias.
   Les évolutions avant décembre 2026 ne mesurent pas toute l'actualité.
7. **Presse francophone seulement** : la presse arabophone est absente.
8. **Faits limités aux barrages nommés** : pluie, prix, surfaces et montants
   restent en base, mais leur extraction n'est pas assez sûre pour être montrée.

## 8. Perspectives

- Faire annoter un test complet par une autre personne, pour mesurer aussi les
  oublis.
- Étendre les faits fiables à un autre indicateur (les prix, par exemple), avec un
  nouveau test annoté par une autre personne.
- Réentraîner la pertinence avec les faux positifs du flux.
- Accumuler plusieurs mois de flux pour mesurer de vraies évolutions.
- Ajouter la presse arabophone.
