# Journal de bord — Veille NLP Souss-Massa

Ce journal sert de mémoire du projet et de base pour la rédaction du rapport final.

---

## Décisions du projet

### D1. Sujet
Veille sur l'actualité de l'eau, du climat et de l'agriculture dans la région
Souss-Massa (Maroc). C'est un projet éducatif dont le but est d'apprendre le NLP
en pratique, de la collecte à la restitution.

### D2. MongoDB local pour les articles, les textes nettoyés et les annotations
- **Choix** : une base MongoDB installée en local (base `nlp_souss`, collection
  `articles`).
- **Justification** : le schéma est flexible. Chaque module enrichit le même
  document (langue, texte nettoyé, labels, entités…) sans migration de schéma.
  Le champ `statut` indique où en est chaque article dans le pipeline.
- **Anti-doublon** : un index unique sur `url`, avec des URL normalisées (sans
  `utm_*`, sans `#fragment`, sans slash final).

### D3. MySQL local pour les résultats structurés finaux
- **Choix** : les faits, entités et événements extraits seront stockés dans
  MySQL.
- **Justification** : ces données sont tabulaires et liées entre elles
  (barrage, indicateur, valeur, date). Un schéma relationnel facilite les
  requêtes d'agrégation pour le dashboard.
- **À faire** : définir le schéma après les modules 4 (NER) et 5 (extraction).

### D4. Deux versions du texte
- **Texte propre** : nettoyé, mais avec la casse, la ponctuation et les mots
  vides conservés. Il sert à CamemBERT, au NER et à l'extraction de faits, qui
  ont besoin du contexte complet.
- **Texte normalisé** : en minuscules, lemmatisé, sans mots vides, avec les
  nombres et unités normalisés. Il sert à TF-IDF et LDA, qui sont des modèles
  « sac de mots ».

### D5. Classification de pertinence
Une baseline TF-IDF + régression logistique d'abord (rapide, interprétable),
puis le fine-tuning de CamemBERT sur Google Colab (GPU). Les deux résultats
seront comparés.

### D6. Colab n'accède pas à la base locale
Les données annotées seront exportées en fichier (JSON ou CSV) dans
`data/annotated/`, puis chargées sur Colab. Le script d'export reste à écrire
au module 2. Le code de `src/` est installable (`pip install -e .`) pour être
importé tel quel depuis un notebook Colab.

### D7. Livrable final
Un dashboard Streamlit qui lit les bases, sans RAG ni chatbot. Il sera
accompagné d'un rapport rédigé à la fin à partir de ce journal.

### D8. Collecte (module 0)
- **Sources** : flux RSS de médias marocains francophones, listés dans
  `config/sources.yaml`. Chaque flux a été testé et n'est activé que s'il
  fonctionne réellement.
- **Google News RSS désactivé** : les liens sont des redirections Google
  opaques. Depuis 2024, l'identifiant encodé ne contient plus l'URL de
  l'article, et le décodage passe par une API interne non documentée. Sans
  URL réelle, on n'a pas de texte complet, et on risque des doublons avec les
  flux des médias.
- **Extraction du texte** : trafilatura, une bibliothèque spécialisée dans le
  texte principal d'une page, réglée avec `favor_precision=True`.
- **Politesse** : user-agent explicite, délai de 2 s par domaine, respect de
  `robots.txt`, timeout de 20 s. Pas de contournement des refus, comme le 403
  de Le Desk.
- **Pas de filtrage de pertinence** à la collecte : les articles hors sujet
  servent d'exemples négatifs au classifieur.
- **Champ `requete`** : il ne doit jamais servir de feature à un classifieur,
  car il crée une fuite d'information.
- **Statut** : `brut` si un texte a été extrait, `echec_extraction` sinon.

### D9. Collecte automatique et journaux
- **Choix** : cron lance la collecte à 7 h et 19 h, avec des chemins absolus
  (Python du venv et script).
- **Justification** : les flux RSS ne gardent que les 10 à 100 derniers
  articles. Il faut donc collecter souvent pour ne pas en perdre.
- **Journaux** :
  - `data/raw/collecte.log` garde l'historique, avec une rotation par
    `RotatingFileHandler` (1 Mo × 5 archives). Cette rotation n'a pas besoin
    des droits root, contrairement à logrotate, et elle est définie dans le
    code.
  - `data/raw/cron.log` est écrasé à chaque exécution : il ne contient que la
    dernière, ce qui permet de repérer un plantage.

---

## Avancement

### 2026-12-17 — Session 1 : mise en place et module 0 (collecte)

**Ce qui a été fait**
- Création de l'arborescence du projet, du venv (Python 3.10), de
  `requirements.txt`, `pyproject.toml` (installation éditable), `.gitignore`,
  `.env.example` (`MONGO_URI=mongodb://localhost:27017`) et `README.md`.
- `src/config.py` : chemins du projet, lecture de `.env` et de
  `config/sources.yaml`.
- `src/collect/` :
  - `db.py` : connexion MongoDB et index (unique sur `url`, simples sur
    `statut` et `source`) ;
  - `schema.py` : structure d'un article ;
  - `urls.py` : normalisation des URL ;
  - `fetch.py` : téléchargement poli et extraction trafilatura ;
  - `rss.py` : lecture des flux ;
  - `collecteur.py` : orchestration ;
  - `test_feeds.py` : test des flux.
- Scripts `scripts/collecter.py` (options `--source` et `--max`) et
  `scripts/verifier_corpus.py`.

**Résultats**
- Recherche de flux : 16 flux fonctionnels trouvés et testés. 15 sont actifs :
  Le360, Médias24, Hespress FR, MAP Express, MAP Régional, MAP Économie, MAP
  Général, SNRTnews, TelQuel, LesEco, Challenge, La Vie Éco, Aujourd'hui le
  Maroc, Yabiladi, Agrimaroc. Le seizième, Le Desk, est désactivé.
- Test à 3 articles par flux : 45 articles avec texte et 3 échecs (Le Desk).
- Relance immédiate : 44 articles reconnus comme déjà présents et 0 doublon.
  Le seul nouvel article avait été publié entre les deux passages.
- Collecte complète sur la base de test (`verifier_corpus.py`) :
  - 487 articles, dont 483 `brut` et 4 `echec_extraction` (3 Le Desk, 1
    Aujourd'hui le Maroc) ;
  - 0 erreur et 0 flux en erreur ;
  - dates de publication du 2026-04-15 au 2026-12-17, aucune date manquante ;
  - longueur moyenne de 3 823 caractères (~571 mots) ;
  - 4 textes vides et 31 textes trop courts (moins de 300 caractères) ;
  - forte disparité entre sources : Le360 et TelQuel 100 chacun, SNRTnews 81,
    Agrimaroc et Hespress 10 chacun ; elle vient de la taille de leurs flux ;
  - comme prévu, la plupart des articles sont hors sujet (santé, faits
    divers…).

- **Première collecte sur la base réelle** (MongoDB local, 18 h 19) :
  - 482 articles provenant de 15 sources, dont 481 `brut` et 1
    `echec_extraction` ;
  - dates du 2026-04-15 au 2026-12-17, aucune date manquante ;
  - longueur moyenne de 3 797 caractères (~567 mots) ;
  - 1 texte vide et 32 textes trop courts (moins de 300 caractères) ;
  - l'unique échec est une page « journal électronique » d'Aujourd'hui le
    Maroc : une liseuse, pas un article, donc l'échec est normal.

**Problèmes rencontrés et solutions**
- **Adresses de flux** : plusieurs adresses « classiques » ne marchent pas
  (L'Economiste, Le Matin, L'Opinion : 404 ou page HTML ; H24info : flux vide).
  Je les ai testées une par une et j'ai cherché les balises
  `<link rel="alternate">` sur les pages d'accueil. Les échecs sont documentés
  dans `sources.yaml`.
- **MAP** : le flux global `mapnews.ma/fr/rss.xml` est abandonné (dernier
  article en 2022). J'utilise à la place les flux par rubrique, trouvés sur la
  page d'accueil.
- **Google News** : les liens ne sont pas décodables de façon fiable, donc le
  flux est désactivé (voir D8).
- **Le Desk** : les pages d'articles renvoient 403 à notre user-agent. Le flux
  est désactivé, et on ne se fait pas passer pour un navigateur.
- **MongoDB local arrêté** : son démarrage demande `sudo`. Les tests ont été
  faits sur une instance MongoDB temporaire (port 27018, données jetables).
  Pour la base réelle, il faut lancer `sudo systemctl start mongod`.

- **Collecte automatique** : tâche cron installée pour 7 h et 19 h (voir D9).
  Elle a été testée depuis `/` avec sortie redirigée : code retour 0, le
  bilan est bien journalisé, et la barre de progression est masquée hors
  terminal (`tqdm(disable=None)`).

**Prochaines étapes**
- Vérifier le 18/12 que les collectes de 7 h et 19 h ont bien tourné
  (`cron.log`, bilan dans `collecte.log`).
- Module 1 : prétraitement linguistique. Examiner les 31 textes courts :
  brèves réelles ou extraction incomplète ?
- Penser au déséquilibre entre sources au moment de constituer le jeu
  d'annotation, par exemple en échantillonnant par source.
