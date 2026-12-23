# Veille NLP : eau, climat et agriculture dans le Souss-Massa

Projet étudiant d'apprentissage du traitement automatique des langues (NLP).
Il construit un pipeline qui collecte l'actualité marocaine francophone et en
extrait de l'information sur l'eau (barrages, nappes, dessalement), le climat
(sécheresse, pluies) et l'agriculture dans la région Souss-Massa.

**Livrable final : un tableau de bord Streamlit** (dossier `dashboard/`) qui lit
les résultats dans MySQL et présente les articles, les entités, les faits
chiffrés et les thèmes. Le projet ne comporte ni chatbot ni RAG.

## Modules du pipeline

| # | Module | Dossier | État |
|---|--------|---------|------|
| 0 | Constitution du corpus (RSS → texte complet → MongoDB) | `src/collect/` | ✅ fait |
| 1 | Prétraitement (langue, nettoyage, segmentation, tokenisation, lemmatisation, mots vides, normalisation nombres/unités, statistiques) | `src/preprocessing/` | ✅ fait |
| 2 | Classification de pertinence (TF-IDF + régression logistique, puis CamemBERT) | `src/classification/` | ✅ fait (CamemBERT v2 adopté) |
| 3 | Classification du type d'événement | `src/classification/` | ✅ fait (CamemBERT adopté) |
| 4 | Entités : LIEU, BARRAGE, ORGANISME, CULTURE, et `region_souss` | `src/ner/` | ✅ fait |
| 5 | Faits chiffrés (sujet, indicateur, valeur, unité, date, lieu, phrase source) | `src/extraction/` | ✅ fait |
| 6 | Thèmes (LDA et BERTopic) | `src/analysis/` | ✅ fait (BERTopic) |
| – | Base MySQL des résultats | `sql/`, `src/pipeline/` | ✅ fait |
| – | Tableau de bord Streamlit (livrable) | `dashboard/` | ✅ fait |

Le rapport du projet est dans [reports/rapport.md](reports/rapport.md), le
détail des choix dans [reports/journal.md](reports/journal.md).

**Stockage** : MongoDB (local) pour les articles, les textes nettoyés, les
annotations et les prédictions ; MySQL (local) pour les résultats structurés
lus par le dashboard, sans texte complet.

Chaque module met à jour le champ `statut` des articles dans MongoDB
(`brut` → étapes suivantes), ce qui permet de reprendre le traitement là où il
s'est arrêté.

## Arborescence

```
projet-nlp-souss/
├── config/                 # sources.yaml (flux), dictionnaires.yaml (entités), themes.yaml (noms)
├── data/
│   ├── raw/                # journaux de collecte (collecte.log)
│   ├── processed/
│   ├── annotated/          # exports des données annotées (pour Colab)
│   └── predictions/        # prédictions des classifieurs (comparaison)
├── src/                    # code importable (package Python "src")
│   ├── config.py           # chemins, lecture de .env et de sources.yaml
│   ├── collect/            # module 0
│   └── preprocessing/ classification/ ner/ extraction/ analysis/ pipeline/
├── scripts/                # commandes à lancer (décrites plus bas)
├── sql/                    # schéma MySQL
├── notebooks/  models/  dashboard/  reports/
├── requirements.txt  pyproject.toml  .env.example
```

## Installation (en local)

Prérequis : Linux, Python ≥ 3.10, [MongoDB Community](https://www.mongodb.com/docs/manual/administration/install-on-linux/)
et ses outils (`mongodump`, `mongorestore`), Docker (pour MySQL), et environ
10 Go libres.

```bash
# 0. Récupérer le code (dépôt privé : il faut un accès GitHub)
git clone https://github.com/ismailoubraim/projet-nlp-souss.git
cd projet-nlp-souss

# 1. Environnement virtuel
python3 -m venv .venv
source .venv/bin/activate

# 2. Dépendances + installation du projet en mode "éditable"
#    (permet `from src... import ...` depuis n'importe où, notebooks compris).
#    torch d'abord, en version CPU : sinon pip prend la version GPU, bien plus lourde.
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
pip install -e .

# 3. Configuration : copier le modèle, puis choisir un mot de passe dans
#    MYSQL_PASSWORD (avant de lancer MySQL : il est fixé à la création)
cp .env.example .env

# 4. Démarrer MongoDB (Ubuntu)
sudo systemctl start mongod
# (optionnel) le démarrer automatiquement au boot :
sudo systemctl enable mongod

# 5. Télécharger une fois les deux modèles de Hugging Face (entités et thèmes).
#    La chaîne quotidienne travaille ensuite hors ligne : sans cette étape, elle
#    écrit « ÉCHEC » pour les entités et les thèmes.
python -c "from transformers import pipeline; pipeline('ner', model='Jean-Baptiste/camembert-ner')"
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')"
```

Le fichier `.env` n'est jamais versionné (il est dans `.gitignore`).

### Récupérer les données et les modèles

GitHub ne contient ni les articles, ni les annotations, ni les modèles entraînés.
**Sans eux, seuls la collecte et le prétraitement fonctionnent.** Les annotations
n'existent que dans MongoDB : il faut les sauvegarder.

Sur l'ancien ordinateur (`data/raw/` n'est pas versionné) :

```bash
mongodump --db nlp_souss --gzip --archive=data/raw/sauvegarde_nlp_souss.gz
```

Copier ensuite ce fichier et les dossiers `models/`, `data/annotated/` et
`data/predictions/` sur un disque ou un Drive **privé** (textes de presse
complets), puis aux mêmes endroits sur le nouvel ordinateur. Là :

```bash
mongorestore --gzip --archive=data/raw/sauvegarde_nlp_souss.gz
bash scripts/demarrer_mysql_docker.sh        # attendre environ 30 s la première fois
python scripts/transferer_mysql.py
streamlit run dashboard/app.py               # http://localhost:8501
bash scripts/installer_collecte_systemd.sh   # chaîne quotidienne à 19 h
```

**Sans sauvegarde**, il faut tout refaire dans l'ordre des modules : collecte et
archive (0), prétraitement (1), annotation puis entraînement (2 et 3, CamemBERT sur
Colab), entités et faits (4 et 5), thèmes (6). Les articles et les annotations
seront différents, donc les scores aussi.

## Module 0 : collecte du corpus

```bash
# Tester les flux déclarés dans config/sources.yaml (n'écrit rien en base)
python -m src.collect.test_feeds

# Collecter (relançable à volonté : aucun doublon n'est créé)
python scripts/collecter.py
python scripts/collecter.py --max 5           # test rapide : 5 articles par flux
python scripts/collecter.py --source agri     # seulement les flux dont le nom contient "agri"

# Archive (2016 à 2026) : --simulation montre la sélection sans rien collecter
python scripts/archiver.py --simulation
python scripts/archiver.py

# État du corpus : total, sources, dates, longueurs, textes vides, exemples
python scripts/verifier_corpus.py

# Ré-extraire uniquement les articles en échec (rss et archive : erreur réseau,
# robots.txt illisible, amélioration de fetch.py...). Complète aussi un titre
# ou une date manquants.
python scripts/reextraire.py --simulation   # liste les articles ciblés
python scripts/reextraire.py
```

### Chaîne quotidienne automatique (timer systemd)

Une fois par jour, à 19 h, un **timer systemd utilisateur** lance
`scripts/chaine_quotidienne.sh` :

1. collecte, puis prétraitement (module 1) si la collecte a réussi ;
2. pertinence (CamemBERT), type d'événement, entités et faits, thèmes,
   transfert MySQL.

Chaque étape d'analyse tourne même si la précédente a échoué ; un échec écrit
une ligne « ÉCHEC » dans `cron.log` et ne bloque pas la collecte (D35, D42).
Chaque étape ne traite que ce qui est nouveau : un article manqué est repris le
lendemain. Grâce à `Persistent=true`, une exécution manquée parce que le PC
était éteint est **rattrapée au démarrage suivant**.

```bash
bash scripts/installer_collecte_systemd.sh   # installe et active le timer (sans sudo)
```

Le script écrit `~/.config/systemd/user/collecte-nlp-souss.{service,timer}`
et retire l'ancienne tâche cron du projet.

- `systemctl --user list-timers collecte-nlp-souss.timer` : prochaine et
  dernière exécution.
- `journalctl --user -u collecte-nlp-souss.service` : historique des lancements.
- `systemctl --user start collecte-nlp-souss.service` : lancer une collecte
  tout de suite.
- `systemctl --user disable --now collecte-nlp-souss.timer` : arrêter.
- Un timer utilisateur ne tourne que lorsque la session est ouverte. Pour
  qu'il tourne aussi sans session ouverte : `loginctl enable-linger $USER`.

Les deux fichiers de journal :
- `data/raw/cron.log` : la sortie de la **dernière** exécution seulement
  (bilan de chaque étape)
  (écrasée à chaque fois avec `>`). On y voit aussi un éventuel plantage
  complet du script.
- `data/raw/collecte.log` : l'**historique** de toutes les collectes, bilans
  compris. La rotation est automatique : au-delà de 1 Mo, le fichier est
  archivé en `collecte.log.1` … `.5`, soit environ 6 Mo au maximum.

### Fonctionnement

1. Lecture des flux RSS actifs de `config/sources.yaml` (feedparser).
2. Normalisation de l'URL de chaque article : minuscules pour le domaine,
   suppression des `utm_*` et autres paramètres de suivi, du `#fragment` et du
   slash final.
3. Si l'URL est déjà en base, on passe : rien n'est re-téléchargé.
4. Sinon, la page est téléchargée et son texte principal extrait avec
   **trafilatura**.
5. Insertion dans MongoDB (base `nlp_souss`, collection `articles`). Un
   **index unique sur `url`** garantit l'absence de doublons.

Politesse envers les sites : user-agent explicite, délai de 2 s entre deux
requêtes vers un même site (ou le `Crawl-delay` de `robots.txt` s'il est plus
long), respect de `robots.txt`, timeout. Si `robots.txt` est illisible (coupure
réseau, erreur serveur), la page n'est pas téléchargée : l'article passe en
`echec_extraction` et sera retenté par `scripts/reextraire.py`. Une erreur sur un
flux ou un article est journalisée (`data/raw/collecte.log`) et n'arrête pas la
collecte.

**Aucun filtrage de pertinence** n'est fait à ce stade : les articles hors
sujet sont conservés pour servir d'exemples négatifs au classifieur (module 2).

### Schéma d'un article

| Champ | Description |
|-------|-------------|
| `titre`, `texte` | titre et texte complet extrait |
| `date_publication` | date du flux RSS (ou, à défaut, de la page) |
| `source` | nom du flux (ex. `Hespress FR`) |
| `url` | URL normalisée, **unique** |
| `date_collecte` | date de collecte (UTC) |
| `langue` | vide pour l'instant (rempli au module 1) |
| `statut` | `brut`, ou `echec_extraction` si le texte est vide ou inutilisable (texte parasite, paywall) |
| `erreur_extraction` | raison de l'échec (`None` si tout va bien) |
| `type_source` | `rss`, `archive_ciblee` ou `archive_aleatoire` |
| `requete` | mot-clé à l'origine de l'article, s'il y en a un. **Ne jamais l'utiliser comme feature d'un classifieur** (fuite d'information). |
| `resume_rss` | description fournie par le flux |

### Sources

16 flux ont été testés le 17/12/2026 : 15 sont actifs, Le Desk est désactivé
(voir plus bas). Il s'agit de Le360, Médias24, Hespress FR, MAP Express, MAP
(rubriques Régional, Économie, Général), SNRTnews, TelQuel, LesEco, Challenge,
La Vie Éco, Aujourd'hui le Maroc, Yabiladi, Agrimaroc et Le Desk.

Flux non retenus (détails dans `config/sources.yaml`) :
- **L'Economiste, Le Matin, L'Opinion** : aucun flux RSS fonctionnel trouvé.
- **H24info** : le flux renvoie un contenu vide à notre user-agent.
- **Le Desk** : le flux marche, mais les articles renvoient 403 (site payant).
- **Google News RSS** (recherche par mots-clés) : désactivé. Les liens fournis
  sont des redirections Google opaques qu'on ne peut pas décoder de façon
  fiable : on n'obtient ni l'URL réelle ni le texte de l'article.

## Module 1 : prétraitement

```bash
python scripts/pretraiter.py          # traite les nouveaux articles (relançable)
python scripts/pretraiter.py --tout   # retraite tout le corpus
```

Le champ `texte` n'est jamais modifié : le prétraitement **ajoute** des champs.

| Champ | Description | Utilisé par |
|-------|-------------|-------------|
| `texte_propre` | texte nettoyé : encarts « Lire aussi », signatures, intertitres fixes d'un média, tweets intégrés, URL, noms de médias et formules de reprise retirés. Casse, ponctuation et nombres conservés | CamemBERT, NER, extraction, résumé, BERTopic |
| `titre_propre` | titre sans marqueurs de rubrique (« Revue du web. », « Interview360. », « [Tribune] », « (VIDEO) », « (Bulletin d'alerte) »…) ni noms de médias | export, tous les classifieurs |
| `texte_normalise` | lemmes en minuscules, sans mots vides ni ponctuation, nombres → `NUM`, unités unifiées (`m3`, `hm3`, `pourcent`, `ha`, `dh`, `mm`, `degre`) | TF-IDF, LDA |
| `langue` | détectée avec langdetect | filtre |
| `exclusion` | `None` si l'article est gardé, sinon `{"raison", "doublon_de"}` | filtre |
| `reprises` | autres médias ayant publié le même texte (`source`, `url`) | dashboard |
| `tronque` | `true` si l'article est coupé par un paywall : seul le début est disponible | annotation, résumé |
| `statut` | `pretraite` (gardé) ou `ecarte` | suivi du pipeline |

Raisons d'exclusion : `texte_vide`, `extraction_invalide`, `texte_trop_court`
(moins de 150 caractères), `langue_non_fr`, `doublon_exact`, `quasi_doublon`.

**Doublons.** Deux articles publiés à 3 jours d'écart au plus sont des
doublons si leurs suites de 5 mots se recouvrent (Jaccard ≥ 0,5 ou
inclusion ≥ 0,8). Dans chaque groupe, le plus ancien est gardé et reçoit la
liste des `reprises`.

**Noms de médias** (règles version 4). Les noms de médias (Le360, Hespress,
MAP…), les adresses de sites et les formules de reprise (« rapporte le
quotidien X », « selon X », « (avec MAP) », « Source : X », lignes de
signature) sont retirés de `texte_propre`, donc aussi de `texte_normalise`.
Sinon, un classifieur apprendrait à reconnaître le site plutôt que le sujet
(fuite de source, D28). Les noms ambigus (Challenge, Le Matin, SNRT) ne sont
retirés que dans une formule de reprise. Les titres sont nettoyés de la même
façon, avec en plus les marqueurs de rubrique propres à chaque média, dans
`titre_propre` (règles version 5, D31) ; le champ `titre` reste intact.

Les règles de nettoyage propres à chaque média sont dans
`src/preprocessing/nettoyage.py` (dictionnaire `REGLES_SOURCES`). Après une
modification des règles, augmente `VERSION` dans `scripts/pretraiter.py` : le
script retraitera alors tout le corpus.

## Module 2 : classification de pertinence

**Guide d'annotation** : [docs/guide_annotation.md](docs/guide_annotation.md).
Il définit un article pertinent (eau, climat ou agriculture **au Maroc**),
les règles pour les cas limites et la procédure. Sa version est enregistrée
avec chaque étiquette ; toute nouvelle règle passe par une nouvelle version
du guide.

**Jeux de données** (champ `split`, tirage fixe avec la graine 42). Ils ont
été faits en deux temps :

```bash
python scripts/creer_splits.py      # version 1, avant l'annotation (gardée dans "split_v1")
python scripts/refaire_splits.py    # version 2, après l'annotation (--simulation pour voir)
python scripts/creer_test_naturel_2.py   # second test « flux réel » (--simulation pour voir)
```

| split | contenu |
|---|---|
| `train` | le reste des articles |
| `validation` | ~15 % du reste, stratifié par type de source et par étiquette |
| `test_naturel` | l'ancien test : 120 articles rss tirés au hasard, le flux réel |
| `test_naturel_2` | 250 articles rss gardés et sans split tirés au hasard le 22/12/2026 (21 pertinents), le flux réel |
| `test_archive` | ~15 % des articles d'archive, stratifié par type de source et par étiquette |

Les scripts refusent de refaire des splits existants. Les articles collectés
ensuite n'ont pas de split. Les modèles sont aussi évalués sur la réunion
`test_naturel` + `test_naturel_2` (`test_naturel_reunis` : 370 articles,
30 pertinents), plus stable que chacun des deux (D32).

**Toujours évaluer séparément par type de source et par site**, en plus du
score global (D25).

**Interface d'annotation** :

```bash
streamlit run scripts/annoter.py
```

- Elle affiche le titre et le début du texte (« Lire la suite » pour le
  reste), mais **jamais la source, le type de source, l'URL ni la date**.
- Trois boutons : Pertinent, Non pertinent, À revoir, plus une note
  facultative.
- L'ordre est aléatoire mais fixe, et on reprend là où l'on s'est arrêté.
- Le mode « Trancher les À revoir » (barre latérale) sert à décider des
  cas laissés en suspens.

Chaque étiquette est enregistrée dans l'article, champ `annotation` :
`etiquette`, `note`, `date`, `version_guide`, `annotateur` (`humain` depuis
l'interface, `claude_code` pour les annotations faites par Claude Code, qui
ajoutent `regle` et `justification`). Pour une étiquette existante,
l'interface affiche la règle, la justification et l'annotateur.

**Export pour Colab** :

```bash
python scripts/exporter_annotations.py
```

Il écrit un fichier JSON Lines par split dans `data/annotated/`
(`train.jsonl`, `validation.jsonl`, `test_naturel.jsonl`,
`test_naturel_2.jsonl`, `test_archive.jsonl`), avec `id`, `titre_propre` (le titre brut n'est pas
exporté), `texte_propre`,
`texte_normalise`, `etiquette`, `type_source` et `source`. `type_source` et
`source` servent **uniquement** à l'évaluation par groupe, jamais de
caractéristiques (D8). Ces fichiers ne sont pas versionnés : on les dépose
sur Google Drive.

**Baselines** (en local, à partir de `data/annotated/`) :

```bash
python scripts/entrainer_baseline.py
```

Règle par mots-clés, puis TF-IDF + régression logistique (C et seuil choisis
sur la validation). Le modèle est enregistré dans
`models/baseline_tfidf_lr.joblib` (non versionné) et les résultats dans
[reports/resultats_baseline.md](reports/resultats_baseline.md). Les
prédictions (probabilité par article) sont écrites dans `data/predictions/`.

**CamemBERT** (sur Colab, GPU) :
[notebooks/02_camembert_pertinence.ipynb](notebooks/02_camembert_pertinence.ipynb).
`camembert-base`, entrée `titre_propre` + `texte_propre` (256 jetons), lr 2e-5,
lots de 16, 10 époques au plus avec arrêt anticipé (patience 3). Version 2
(D33) : époque et graine choisies sur la **perte de validation**, puis seuil
choisi sur la validation à l'époque retenue (la version 1 choisissait
l'époque au F1 de validation, sur 4 époques). 3 entraînements (graines 42, 43,
44), scores en moyenne ± écart-type. Même évaluation que la baseline
(`src/classification/evaluation.py`). Le meilleur modèle et les prédictions
sont sauvegardés sur Google Drive, dans des dossiers `v2` (voir plus bas).

**Comparaison** de la baseline et des deux versions de CamemBERT (en local,
après avoir copié les prédictions de Drive dans `data/predictions/`) :

```bash
python scripts/comparer_modeles.py
```

Il écrit `reports/comparaison_modeles.md` : scores des trois modèles sur
`test_naturel`, `test_naturel_2`, leur réunion et `test_archive`, scores par
type de source et par site, et articles où la baseline et CamemBERT v2
divergent. CamemBERT v1 n'a pas de prédictions sur `test_naturel_2` (il a été
entraîné avant). Les prédictions de la baseline sont recréées par
`python scripts/entrainer_baseline.py` (résultat identique).

**Classement du flux** (en local, sur CPU) :

```bash
python scripts/classer_flux.py
```

Classe avec les deux modèles (baseline et CamemBERT v2) tous les articles
gardés sans split qui n'ont pas encore de prédiction : le script est
relançable et ne traite que les nouveaux articles. Il écrit dans chaque
article un champ `prediction` (classe, probabilité, seuil et version de
chaque modèle, date), sans toucher au champ `annotation`. CamemBERT lit le
modèle dans `models/camembert-pertinence-v2/` (copié depuis Drive, non
versionné) et son seuil dans `parametres.json`, avec la même entrée que le
notebook. Il faut `torch` (version CPU) et `transformers`, voir
`requirements.txt`. Comptez environ 1 s par article. Après confirmation sur
des articles nouveaux (D34), CamemBERT v2 est le modèle retenu ; la collecte
quotidienne lance `python scripts/classer_flux.py --camembert-seul` (sans la
baseline).

**Vérification des positifs du flux** (D35) : les 85 articles du flux classés
pertinents ont été annotés (précision 0,82). Les faux positifs portent un
champ `negatif_difficile` (modèle, probabilité, date), à utiliser comme
exemples négatifs pour une future v3 ; ils n'ont pas de split.

## Module 3 : type d'événement

**Guide** : [docs/guide_types_evenement.md](docs/guide_types_evenement.md).
Chaque article pertinent reçoit une seule catégorie, celle de son sujet
principal : `meteo_inondations`, `secheresse_ressources`,
`infrastructures_eau`, `production_agricole`, `marches_prix`,
`politiques_aides` ou `autre`. Des règles tranchent les cas à cheval sur deux
catégories.

L'étiquette est enregistrée dans l'article, champ `type_evenement` :
`{categorie, justification, annotateur, date, version_guide}`. Les 372 articles
pertinents sont annotés.

```bash
python scripts/creer_split_m3.py        # jeux train / validation / test (un événement = un seul jeu)
python scripts/exporter_annotations.py  # écrit aussi types_{train,validation,test}.jsonl
python scripts/entrainer_types.py       # comparaison des modèles -> reports/resultats_types.md
python scripts/comparer_types.py        # CamemBERT ou TF-IDF ? -> reports/comparaison_types.md
python scripts/classer_types.py         # articles pertinents non annotés -> champ prediction_type
```

`notebooks/03_camembert_types.ipynb` entraîne CamemBERT sur les mêmes jeux
(Colab, GPU). Copier ensuite depuis Drive `models/camembert-types/` dans `models/`
et `predictions/types/` dans `data/predictions/types/`. **CamemBERT est adopté**
(F1 macro 0,83 ± 0,04, contre 0,75 pour TF-IDF). `comparer_types.py` écrit le modèle
retenu et le seuil « incertain » dans `config/modele_types.json`, lu par
`classer_types.py` et par le dashboard.

À partir de ce module, seuls les articles pertinents sont traités : ceux
annotés pertinents ou, sans annotation, ceux que CamemBERT v2 classe pertinents
(`src/pipeline/selection.py`).

## Modules 4 et 5 : entités et faits chiffrés

**Guide** : [docs/guide_entites_faits.md](docs/guide_entites_faits.md).
60 articles annotés (champ `annotation_ner`) : 20 pour les réglages, 40 pour le
test.

```bash
python scripts/evaluer_entites.py --test     # reports/resultats_entites.md
python scripts/evaluer_faits.py --test       # première version : reports/resultats_faits.md
python scripts/evaluer_faits_fiables.py      # faits fiables, jeu de réglage
python scripts/evaluer_faits_fiables.py --test   # test et reports/resultats_faits_fiables.md
python scripts/extraire_entites_faits.py     # tous les articles pertinents (--tout pour refaire)
```

- **Entités** : CamemBERT NER (`Jean-Baptiste/camembert-ner`) complété par
  `config/dictionnaires.yaml`, qui réunit aussi les variantes d'un même nom.
  Champs `entites` et `region_souss`.
- **Faits** : règles (`src/extraction/faits.py`). Champ `faits`, toujours avec
  la phrase source ; la date reste vide si l'article ne la donne pas.
- **Faits fiables** : taux de remplissage ou volume stocké d'un barrage nommé
  (`src/extraction/faits_fiables.py`, guide partie 5). Champ `faits_fiables`.
  Précision 0,99 et rappel 0,75 sur un nouveau test ; la première version avait
  0,38 et 0,35 sur tous les faits. Ce sont les seuls faits affichés, et
  seulement tant que la précision atteint 0,80 (`config/faits_fiables.json`).
  Ne pas relancer `--test` pour régler les règles : il ne serait plus un test.

## Module 6 : thèmes

```bash
python scripts/comparer_themes.py    # LDA et BERTopic -> reports/comparaison_themes.md, models/themes/
python scripts/attribuer_themes.py   # champ theme de chaque article
```

Les noms des thèmes sont dans `config/themes.yaml`. Relancer la comparaison
change le modèle : il faut alors relire les thèmes et corriger ce fichier.

## MySQL et dashboard

```bash
bash scripts/demarrer_mysql_docker.sh   # MySQL 8.4 dans Docker, port 3307
python scripts/transferer_mysql.py      # MongoDB -> MySQL, relançable sans doublon
streamlit run dashboard/app.py          # http://localhost:8501
```

Les identifiants sont lus dans `.env` (`MYSQL_*`, voir `.env.example`). Pour
utiliser le MySQL de la machine à la place de Docker : exécuter
`sql/creer_utilisateur.sql` en administrateur, puis changer le port et le mot
de passe dans `.env`.

**Relecture humaine** : valider ou corriger 30 types et 20 entités tirés au
hasard. Les réponses vont dans la collection MongoDB `relectures`, sans toucher
aux annotations, et l'onglet « Résultats » donne le taux d'accord.

```bash
streamlit run dashboard/relecture.py --server.port 8502
```

Le dashboard distingue le flux quotidien de l'archive et ne compte pas les
reprises comme de nouveaux articles. La carte a besoin d'internet pour son fond.

## Utilisation sur Google Colab

Les entraînements lourds (fine-tuning de CamemBERT) se font sur Colab, avec
un GPU. **Colab n'a pas accès à la base MongoDB locale** : il travaille sur
les données annotées, exportées en fichiers (JSON ou CSV) puis déposées sur
Google Drive.

### 1. Une seule fois : un jeton GitHub pour le dépôt privé

1. Sur GitHub : *Settings → Developer settings → Personal access tokens →
   Fine-grained tokens*. Crée un jeton limité au dépôt `projet-nlp-souss`,
   avec la seule permission *Contents : Read-only*.
2. Dans Colab : icône 🔑 *Secrets* dans la barre latérale. Ajoute un secret
   nommé `GITHUB_TOKEN` et autorise le notebook à y accéder.

Ne colle jamais le jeton en clair dans une cellule : il resterait dans le
notebook.

### 2. Dans chaque notebook : cloner et installer

```python
from google.colab import userdata
jeton = userdata.get("GITHUB_TOKEN")

!git clone -q https://x-access-token:{jeton}@github.com/ismailoubraim/projet-nlp-souss.git
%cd /content/projet-nlp-souss
# On retire le jeton de la configuration git du clone :
!git remote set-url origin https://github.com/ismailoubraim/projet-nlp-souss.git

!pip install -q -r requirements.txt
!pip install -q -e .
```

Le notebook CamemBERT n'installe pas tout `requirements.txt` (spaCy,
MongoDB… inutiles sur Colab) : il ajoute simplement le dossier cloné à
`sys.path` pour importer `src/classification/evaluation.py`.

Après `pip install -e .`, le code de `src/` s'importe comme en local, par
exemple `from src.config import DOSSIER_ANNOTATED`. Le dossier courant étant
la racine du projet, l'import marche sans redémarrer la session.

Pour récupérer les dernières modifications du code : `!git pull`.

### 3. Données annotées, modèles et prédictions sur Google Drive

Organisation sur Drive :

```
MyDrive/projet-nlp-souss/
├── annotated/     # copie de data/annotated/ (jeux du module 2 et types_*.jsonl)
├── models/        # camembert-pertinence/ (v1), camembert-pertinence-v2/ et camembert-types/
└── predictions/   # camembert_*.jsonl (v1), v2/ (pertinence) et types/
```

1. En local : `python scripts/exporter_annotations.py`, puis dépose le
   contenu de `data/annotated/` dans `MyDrive/projet-nlp-souss/annotated/`.
2. Pousse le code sur GitHub : le notebook clone le dépôt pour importer
   `src/classification/evaluation.py`, il lui faut la dernière version.
3. Sur Colab : ouvre `notebooks/02_camembert_pertinence.ipynb` (GPU) et lance
   toutes les cellules. Le notebook lit directement les fichiers sur Drive et
   écrit dans `models/camembert-pertinence-v2/` et `predictions/v2/`, sans
   toucher à la version 1.
4. En local : copie `MyDrive/projet-nlp-souss/predictions/camembert_*` (v1)
   dans `data/predictions/` et `MyDrive/projet-nlp-souss/predictions/v2/`
   dans `data/predictions/v2/`, et le contenu de
   `MyDrive/projet-nlp-souss/models/camembert-pertinence-v2/` dans
   `models/camembert-pertinence-v2/` (pour `classer_flux.py`), puis lance
   `python scripts/comparer_modeles.py`.

Le disque de Colab est effacé à la fermeture de la session : tout ce qui
doit être gardé est écrit sur Drive.
