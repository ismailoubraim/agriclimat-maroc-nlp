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

### D10. Extraction : données structurées d'abord, puis détection des échecs
- **Pages Arc** (Le360) : le texte est lu dans le JSON intégré
  `Fusion.globalContent`. Ce bloc contient les paragraphes et les intertitres,
  mais pas les encarts « Lire aussi » ni les publications Instagram intégrées.
  trafilatura reste utilisé pour les autres sites.
- **Justification** : la donnée structurée est exactement le corps de
  l'article affiché par le site. Elle est plus fiable qu'une heuristique sur
  le HTML. Vérifié sur un article qui marchait déjà : on obtient le même texte
  que trafilatura (4 147 caractères).
- **Un texte non vide n'est pas forcément valide.** `diagnostic_echec()`
  reconnaît les textes vides, les textes parasites connus et les messages
  « réservé aux abonnés ». Dans ces cas, le statut est `echec_extraction` et la
  raison va dans `erreur_extraction`.
- **Ré-extraction** : `scripts/reextraire.py` retélécharge seulement les
  articles en échec. L'ancien texte est conservé dans
  `texte_extraction_initiale`.

### D11. Choix validés pour le module 1 (prétraitement)
- Le texte brut (`texte`) n'est jamais modifié. Les résultats vont dans de
  nouveaux champs du même document (`texte_propre`, `texte_normalise`,
  `exclusion`…).
- Un article écarté est marqué avec sa raison, jamais supprimé.
- Seuil « texte trop court » : **150 caractères** après nettoyage. Le filtre
  paywall reste actif indépendamment de la longueur.
- Nettoyage avant dédoublonnage, car les encarts « Lire aussi » de Médias24
  créent de fausses similarités.
- **Quasi-doublons** :
  - critère : Jaccard des 5-grammes de mots d'au moins 0,5, ou inclusion d'au
    moins 0,8, entre articles publiés à 3 jours d'écart au plus ;
  - on garde **le plus ancien** (date de publication), souvent la dépêche
    MAP d'origine ;
  - l'article gardé reçoit un champ `reprises` qui liste les autres
    publications (`source`, `url`).
- Version normalisée (spaCy : lemmes, sans mots vides, `NUM`, unités
  unifiées) uniquement pour TF-IDF et LDA.
- Langue détectée avec `langdetect` (graine fixe).
- *Révision du 17/12/2026* : les choix initiaux (seuil de 300 caractères,
  quasi-doublon le plus long gardé) ont été remplacés par les valeurs
  ci-dessus avant le début du module 1.

### D12. Redéfinition de la pertinence (décidée le 17/12/2026)
- **Pertinent** = « l'article traite de l'eau, du climat ou de l'agriculture
  **au Maroc** ».
- **Justification** : le comptage de la session 2 donne environ 10 %
  d'articles du thème au niveau Maroc (52 centrés sur 495), contre environ 1 %
  au niveau Souss (6 sur 495). Avec une définition limitée au Souss, il n'y
  aurait pas assez d'exemples positifs pour entraîner un classifieur.
- **Le Souss devient un filtre géographique**, appliqué au module 4 (NER) à
  partir des lieux détectés, et une vue dédiée dans le dashboard.

### D15. Règles pour le module 2 (classification de pertinence)
- **Pas de caractéristique liée à la collecte** : `type_source`, `requete`,
  `source` et la date ne sont jamais des caractéristiques (features) du
  classifieur. Ils sont liés à la manière dont l'article a été trouvé, pas à
  son contenu : ce serait une fuite d'information.
- **Annotation manuelle** de tous les articles, y compris ceux de l'archive
  ciblée. Un article trouvé par mot-clé n'est pas forcément pertinent.
- **Jeu de test issu uniquement du flux RSS naturel** (collecte quotidienne).
  Il reflète la vraie proportion d'articles du thème et sert à mesurer les
  performances réelles. L'archive ne sert qu'à l'entraînement.
- **Archive aléatoire contre le biais de date.** Dans les plans de site des
  mêmes mois que l'archive ciblée, on tire aussi des articles **au hasard,
  sans mot-clé** (`type_source = "archive_aleatoire"`), à raison d'environ 1
  article aléatoire pour 2 articles ciblés. Raison : sans eux, presque tous
  les articles anciens seraient pertinents, et la date (ou l'époque d'écriture)
  permettrait de deviner la classe. Avec eux, l'archive contient des articles
  anciens pertinents **et** non pertinents.

### D16. Extension du module 0 : archive ciblée et archive aléatoire
- **Principe** : Google News fournit le titre, le domaine et la date d'articles
  du thème. L'URL est retrouvée **sur le site d'origine**, via son plan de
  site (sitemap), en respectant `robots.txt` et son `Crawl-delay`. On ne
  décode pas les liens Google.
- **Période** : à partir du 1er janvier 2020.
- **Volume** : environ 300 articles ciblés et environ 150 articles aléatoires.
- **Sources** : celles qui ont un plan de site exploitable (Le360, LesEco,
  Hespress FR, Médias24, Agrimaroc, La Vie Éco). TelQuel et Le Matin n'en ont
  pas et ne sont pas couverts.
- **Mots-clés (niveau Maroc, D12)** :
  - barrage Maroc, sécheresse Maroc, stress hydrique, dessalement Maroc ;
  - irrigation Maroc, campagne agricole, pluviométrie Maroc ;
  - nappe phréatique Maroc, pénurie d'eau, eau potable Maroc ;
  - ressources hydriques, inondations Maroc, agrumes Maroc, cheptel Maroc ;
  - Génération Green, ORMVA, changement climatique Maroc ;
  - plus les mots-clés Souss existants.
- **Correspondance titre ↔ URL** : similarité de Jaccard entre les mots du
  titre et ceux du slug de l'URL. Une URL est acceptée si son score est d'au
  moins 0,6 et nettement meilleur que le deuxième. Sinon, le candidat est
  marqué `ambigu` ou `introuvable`. Un échantillon d'environ 30
  correspondances est vérifié à la main avant la vraie collecte.
- **Suivi** : les candidats sont stockés dans une collection MongoDB à part,
  avec un statut. On peut reprendre le processus et compter les pertes à
  chaque étape.
- **Révision du 17/12/2026 (validée)** : le `robots.txt` de Google News
  interdit ses flux aux robots. L'inventaire Google News est donc remplacé
  par une **recherche de termes dans les URL (slugs) des plans de site**.
  Il n'y a plus de correspondance titre ↔ URL à deviner, ni de collection
  de candidats : la sélection est écrite dans
  `data/raw/archive_selection.json`. Sites retenus : LesEco, Hespress FR,
  Agrimaroc et Le360. Médias24 et La Vie Éco ne le sont pas, car leurs plans
  de site coûtent trop cher à lire.
- **Limites connues de l'archive** :
  - **Le360 sans 2020-2021** (et peu d'articles en 2022) : son plan de site
    s'arrête à 10 000 articles par rubrique.
  - **Dates approximatives pour Agrimaroc et Le360** dans les plans de site :
    `<lastmod>` est une date de modification. La sélection par mois s'appuie
    sur cette date, mais la vraie date de publication est lue dans la page
    lors de la collecte, et c'est elle qui est enregistrée.
  - **Articles arabes d'Agrimaroc** : ce site publie aussi en arabe. Ces
    articles sont écartés par le filtre de langue du module 1
    (`langue_non_fr`).

### D13. Choix de mise en œuvre du module 1
- **Champs ajoutés au même document** : `texte_propre`, `texte_normalise`,
  `langue`, `exclusion`, `reprises`, `pretraitement` (version et date). Les
  statuts possibles sont `pretraite` et `ecarte`. Les articles en
  `echec_extraction` ne sont pas traités.
- **Nettoyage par lignes entières**, avec des règles génériques et des règles
  propres à chaque média (`REGLES_SOURCES`). On ne réécrit jamais une
  phrase :
  - Médias24 : le texte est coupé à « à lire aussi », car le bloc va toujours
    jusqu'à la fin du texte ;
  - TelQuel : ses intertitres fixes sont retirés, car ils trahiraient la
    source pour TF-IDF.
- **Version des règles** : `VERSION` dans `scripts/pretraiter.py`. Un article
  traité avec une version plus ancienne est retraité automatiquement.
- **Doublons incrémentaux** : chaque nouvel article est comparé aux articles
  déjà gardés dans la fenêtre de ±3 jours. Si un article plus ancien arrive
  après (cas des archives ciblées), c'est lui qui devient l'original : les
  reprises lui sont transférées.
- **Mots vides filtrés sur la forme et sur le lemme** : « était » n'est pas
  dans la liste de spaCy, mais son lemme « être » l'est.
- **Pas de suppression des nombres** : ils deviennent `NUM` dans la version
  normalisée et restent intacts dans `texte_propre`.

### D14. Articles tronqués par un paywall : gardés et marqués
- Un article dont le texte s'arrête sur une mention d'abonnement (« Je
  m'abonne » chez Médias24) est **gardé** s'il dépasse 150 caractères, car
  son début (le chapeau) est du vrai contenu. Il reçoit `tronque: true`.
- Le champ `tronque` (vrai ou faux) est rempli pour tous les articles
  traités. La détection porte sur le texte brut et s'applique aux futurs
  articles (`MARQUEURS_TRONCATURE` dans `nettoyage.py`, règles en version 3).
- À distinguer du paywall complet (Agrimaroc), où il n'y a aucun contenu :
  ces articles restent en `echec_extraction`.
- **Utilité** : on pourra exclure ou pondérer ces textes partiels pour
  l'annotation, le résumé ou l'extraction de faits.

### D17. Règles du guide d'annotation (pertinence)
Reprises dans le guide d'annotation **`docs/guide_annotation.md`** (version
1.0 du 17/12/2026), qui fait référence. Le guide ajoute les règles 3 à 9
(météo, prix, entreprises, énergie, agroalimentaire, sport et tourisme,
textes incomplets) et la procédure d'annotation.
- **Définition (D12)** : un article est pertinent s'il traite de l'eau, du
  climat ou de l'agriculture **au Maroc**.
- **Règle 1 (étranger)** : un article sur l'eau, le climat ou l'agriculture
  **à l'étranger** est **NON pertinent**, sauf s'il traite **explicitement
  du Maroc** : comparaison avec le Maroc, impact sur le Maroc ou coopération
  avec le Maroc.
  - Exemples non pertinents : inondations à Kinshasa, barrage de la
    Renaissance en Éthiopie, sécheresse en Espagne sans lien avec le Maroc.
  - Exemples pertinents : sécheresse en Espagne et exportations marocaines
    de fruits et légumes, coopération maroco-espagnole sur l'eau.
- **Règle 2 (sens du mot)** *(validée le 17/12/2026)* : on juge le sujet,
  pas les mots-clés. Sens figurés et homonymes sont non pertinents : les
  « barrages » d'une compétition de football, le « climat des affaires »…

### D18. Jeux train / validation / test (module 2)
- Champ **`split`** dans MongoDB, sur les articles gardés uniquement
  (`statut: pretraite`), créé par `scripts/creer_splits.py`, graine 42.
- **test** : 120 articles **rss** tirés au hasard, **jamais d'archive**
  (D15). Le test doit ressembler au flux réel que le modèle classera chaque
  jour, où les articles pertinents sont minoritaires.
- **train / validation** : tous les articles d'archive gardés + 100
  articles rss différents de ceux du test. Validation = 20 %, tirée dans
  chaque type_source séparément (même proportion de rss, ciblés et
  aléatoires dans les deux jeux).
- Les splits sont fixés **avant l'annotation** et ne sont jamais refaits :
  les refaire après avoir vu les étiquettes fausserait l'évaluation.
- Les quasi-doublons ont déjà été écartés au module 1 : une même dépêche ne
  peut pas se retrouver à la fois dans le train et dans le test.

### D19. robots.txt illisible : on ne télécharge pas
- Avant : si `robots.txt` ne pouvait pas être lu, la collecte continuait.
- Maintenant : en cas d'erreur réseau ou d'erreur serveur (5xx), la page
  **n'est pas téléchargée**, faute de savoir si elle est autorisée. C'est la
  règle de la norme RFC 9309 pour les erreurs serveur. Un 404 reste « tout
  est autorisé ».
- L'échec n'est pas mémorisé : `robots.txt` est relu à la page suivante.
  L'article passe en `echec_extraction` et `scripts/reextraire.py` le
  retentera.
- `reextraire.py` couvre désormais tous les types de source (il ne visait
  que les articles rss) et complète un titre ou une date de publication
  manquants.

### D20. Interface d'annotation (Streamlit)
- `streamlit run scripts/annoter.py`. Elle porte sur les 651 articles qui
  ont un `split`.
- **Aucun indice sur l'origine** : la source, le type de source, l'URL et
  la date ne sont jamais affichés, et ne sont même pas lus pour
  l'affichage. L'URL révèle le site, et la date distingue l'archive du flux
  récent (D15).
- **Ordre aléatoire mais fixe** : tri sur md5(graine 42 + identifiant).
  L'ordre mélange tous les splits et types de source.
- **Reprise** : on ouvre le premier article non annoté dans cet ordre.
  MongoDB est la seule mémoire, rien n'est stocké ailleurs.
- **Affichage** : le titre et environ 1 500 caractères de `texte_propre`
  (2 à 3 paragraphes, comme le demande le guide), coupés en fin de
  paragraphe. La suite est dans un bloc « Lire la suite ».
- **Stockage** : champ `annotation` {etiquette (`pertinent`,
  `non_pertinent`, `a_revoir`), note, date, version_guide}. La version est
  lue dans `docs/guide_annotation.md`. Une étiquette corrigée garde
  l'ancienne dans `annotations_precedentes`.
- **Deux modes** : « Annoter », avec un bouton « Article précédent » pour
  corriger, et « Trancher les À revoir ». Ce second mode montre la note et
  propose seulement pertinent ou non pertinent, pour décider vraiment.
- **Compteurs** : l'avancement global et le nombre d'articles par
  étiquette. Pas de détail par split, qui dirait où l'on se trouve.

### D21. Annotation faite par Claude Code (décidée le 19/12/2026)
- **Changement de méthode** : les 651 articles qui ont un split sont
  annotés par Claude Code, qui applique strictement
  `docs/guide_annotation.md`.
- **Règle d'aveuglement** : Claude Code ne lit que le titre et
  `texte_propre`, jamais la source, l'URL, la date, le type de source ni le
  split. Les lots sont extraits avec ces seuls champs.
- **Format** : dans le champ existant `annotation` : {etiquette, regle
  (numéro de règle du guide, ou null si l'article est clair), justification
  (une phrase), annotateur: "claude_code", date, version_guide}.
- **Contrôle** :
  - travail par lots d'environ 50 articles, avec un bilan à chaque lot ;
  - vérification humaine du premier lot, puis d'un tirage de 30 articles à
    la fin ;
  - les articles « à revoir » sont tranchés par l'utilisateur.
- **Limite à noter dans le rapport** : les étiquettes de référence, y
  compris celles du jeu de test, viennent d'un modèle de langage. Les
  scores du module 2 mesurent donc l'accord avec ces étiquettes, pas avec
  un annotateur humain. Les vérifications humaines servent à estimer
  l'écart entre les deux.
- **18 articles** avaient été annotés à la main par l'utilisateur dans
  l'interface. Ils sont conservés et marqués `annotateur: "humain"`, comme
  toute annotation faite depuis l'interface.

### D22. Guide 1.1 et mesure d'accord humain / Claude (19/12/2026)
- **Règle 10** (guide 1.1) : un incident sur un ouvrage hydraulique ou
  agricole est pertinent si l'article parle de l'ouvrage (avancement,
  retard, impact sur l'eau). Il n'est pas pertinent s'il ne raconte qu'un
  fait divers.
- **Correction humaine** : « Inondations à Casablanca » passe en
  pertinent (règle 3). L'ancienne étiquette est gardée dans
  `annotations_precedentes`.
- **Mesure d'accord** dans `reports/accord_humain_claude.json`. Les
  étiquettes de Claude Code sur ces 18 articles sont dans ce fichier
  seulement, pas dans MongoDB.
  - 16/18 avec les étiquettes humaines initiales (88,9 %, kappa 0,78).
  - 17/18 après la correction (94,4 %, kappa 0,89).
- **Biais** : la mesure n'est pas strictement à l'aveugle, car Claude
  Code avait vu les 18 étiquettes humaines avant d'annoter. Il faudra la
  refaire proprement : l'utilisateur annote des articles que Claude Code
  n'a pas encore vus, puis Claude Code les annote sans voir ces étiquettes.
- L'interface affiche maintenant la règle, la justification et
  l'annotateur d'une étiquette existante.

### D23. Guide 1.2 (19/12/2026)
- **Règle 1, précision** : la coopération qui compte est une coopération
  sur l'eau, le climat ou l'agriculture. L'aide humanitaire du Maroc après
  une catastrophe à l'étranger n'est pas pertinente.
- **Règle 11** : une fiche pratique ou un article pédagogique est
  pertinent seulement s'il parle explicitement du Maroc (pratiques,
  chiffres ou acteurs marocains). Un contenu générique n'est pas
  pertinent.
- Les 3 articles « à revoir » du lot 2 sont tranchés avec ce guide : tous
  non pertinents (règle 11 deux fois, règle 1 une fois). Leur ancienne
  annotation est gardée dans `annotations_precedentes`.

### D24. Annotation complète par Claude Code, relecture humaine par échantillon (19/12/2026)
- **Décision** : Claude Code annote tous les articles restants d'un seul
  tenant, sans validation entre les lots. L'utilisateur relit le résultat
  à la fin, sur un tirage de 30 articles et sur la liste des cas
  nouveaux.
- **Garde-fous** :
  - même aveuglement que D21 : titre et `texte_propre` seulement ;
  - les annotations `humain` ne sont jamais modifiées (le script de
    sauvegarde n'écrit que sur les articles sans annotation) ;
  - « à revoir » seulement si le guide ne permet vraiment pas de décider ;
  - le guide n'est pas modifié pendant l'annotation : les cas nouveaux
    sont notés, avec une proposition de règle, pour une décision humaine.
- **Limite** : la vérification humaine est un échantillon (30 sur 633),
  pas une relecture complète. Elle permet de repérer des erreurs
  systématiques, pas de garantir chaque étiquette.
- **Résultat de la relecture** : l'échantillon de 30 articles est validé
  par l'utilisateur (19/12/2026).

### D25. Deux jeux de test et évaluation par groupe (19/12/2026)
- **Problème** : avec les splits de D18, le test ne contient que 9
  pertinents sur 120 et la validation aucun rss pertinent. Le F1 de la
  classe pertinente serait trop instable.
- **Nouveaux splits** (`scripts/refaire_splits.py`, graine 42) :
  - `test_naturel` : l'ancien test, inchangé (120 rss). **Rôle** : mesurer
    le modèle sur le flux réel qu'il classera chaque jour, avec sa vraie
    proportion de pertinents (environ 7 %). C'est le score qui compte pour
    l'usage, surtout la précision et le nombre de faux positifs.
  - `test_archive` : environ 15 % des articles d'archive (ciblée et
    aléatoire), stratifié par type de source et par étiquette. **Rôle** :
    mesurer la capacité à reconnaître les pertinents sur assez d'exemples
    (40 pertinents). Il dit si le modèle comprend le sujet ; il ne dit pas
    comment il se comporte sur le flux réel.
  - `validation` : environ 15 % du reste, avec la même stratification.
    Elle sert à régler les modèles (seuil, hyperparamètres).
  - `train` : tout le reste.
  - L'ancien split est gardé dans `split_v1`.
- **Limite** : il n'y a que 7 rss pertinents hors du test. La validation
  n'en reçoit qu'un seul : le réglage sur les rss pertinents reste fragile.
- **Règle d'évaluation, toujours appliquée** : en plus du score global,
  donner les scores **séparément par type_source et par site** (source).
  Raison : la part de pertinents dépend très fortement de la provenance
  (rss 7 %, archive ciblée 82 %, archive aléatoire 18 % ; Agrimaroc presque
  toujours pertinent, SNRTnews et TelQuel presque jamais). Un bon score
  global peut cacher un modèle qui reconnaît la provenance au lieu du
  sujet.
- **Export** (`scripts/exporter_annotations.py`) : un fichier JSON Lines
  par split dans `data/annotated/`. `type_source` et `source` y sont
  présents **uniquement** pour cette évaluation par groupe, jamais comme
  caractéristiques (D8).

### D26. Guide 1.3 (19/12/2026)
- Sept règles validées par l'utilisateur, à partir des cas notés pendant
  l'annotation :
  - règle 3 : toute inondation au Maroc compte comme un épisode marquant ;
  - règle 6 : énergie et transport seuls ne sont pas pertinents, même
    contre le CO2 ; la politique climatique elle-même reste pertinente ;
  - règle 9 : une revue de presse se juge sur la majorité de ses titres ;
  - règle 10 : la sécurité des personnes seule ne suffit pas ;
  - règle 12 (nouvelle) : nominations et élections, non pertinentes sauf
    programme ou action décrits ;
  - règle 13 (nouvelle) : cultures réglementées, traitées comme des
    cultures ;
  - règle 14 (nouvelle) : pêche et aquaculture, pertinentes seulement si
    l'eau douce ou le climat est au centre.
- Les annotations concernées sont revérifiées (détail dans l'Avancement du
  19/12). Les annotations humaines ne sont pas modifiées : une décision est
  proposée à l'utilisateur.

### D27. Baselines de pertinence (19/12/2026)
- **Entrée** : titre normalisé (même fonction `normaliser` que le
  module 1) + `texte_normalise`. `type_source` et `source` ne sont jamais
  des caractéristiques (D8) ; ils servent seulement à l'évaluation par
  groupe (D25).
- **Règle par mots-clés** : pertinent si le texte contient un lemme de
  `MOTS_THEME` (`src/classification/baseline.py`). La liste est fixée à
  l'avance à partir de la section 2 du guide, sans réglage sur les données.
  Elle sert de plancher : elle montre ce que le modèle apprend en plus de
  la présence d'un mot.
- **TF-IDF + régression logistique** : mots et paires de mots, `min_df=2`,
  `max_df=0.9`, `sublinear_tf` (fixés à l'avance) ;
  `class_weight="balanced"`. C (9 valeurs de 0,01 à 100) et le seuil (0,05
  à 0,95) sont choisis sur la validation uniquement, au meilleur F1 de la
  classe pertinente. Les tests ne servent qu'une fois, à la fin.
- **Sorties** : `models/baseline_tfidf_lr.joblib` (modèle, seuil, C ; non
  versionné) et `reports/resultats_baseline.md`, réécrit à chaque
  lancement de `scripts/entrainer_baseline.py`.
- **Contrôle du style** : le rapport donne les 20 mots les plus influents
  de chaque classe et le poids des mots propres aux sites (noms de médias,
  formules de reprise).

### D28. Fuite de source : noms de médias retirés du texte (19/12/2026)
- **Problème** : la baseline donnait un poids à des mots propres aux sites
  (`map` 1,00, `assabah` 0,64, `quotidien` 0,56, `agrimaroc` 0,60,
  `hespress` 0,46). Un modèle qui reconnaît le site au lieu du sujet
  généralise mal à un site nouveau ou à un site dont la ligne change.
- **Décision** : le module 1 retire de `texte_propre` (donc aussi de
  `texte_normalise`) les noms de médias, les adresses de sites, les formules
  de reprise (« rapporte le quotidien X », « selon X », « (avec MAP) »,
  « cité par X », « dans une déclaration à X ») et les lignes de signature
  (« Par X », « Source : X », date et heure seules). Règles version 4 de
  `scripts/pretraiter.py` (la version 3 existait déjà).
- **Noms ambigus** (Challenge, Le Matin, Aujourd'hui le Maroc, SNRT) : retirés
  seulement dans une formule de reprise, car ce sont aussi des mots courants.
- **Prudence** : une ligne sans nom de média n'est pas touchée (ni espaces,
  ni majuscules). Le champ `texte` brut reste intact.
- **Titres non nettoyés** : quelques marqueurs de rubrique restent dans les
  titres (« Revue du web », « (VIDEO) », « Interview360 »). À surveiller.
- **Export** : seuls les articles `pretraite` sont exportés. Un article
  annoté qui devient trop court après nettoyage garde son split et son
  étiquette dans MongoDB, mais sort des fichiers.

### D29. Collecte par un timer systemd au lieu de cron (19/12/2026)
- **Problème** : cron ne rattrape pas une tâche manquée ; l'ordinateur était
  éteint aux collectes de 7 h des 18 et 19/12.
- **Décision** : timer systemd **utilisateur** (pas de sudo), une fois par
  jour à 19 h, avec `Persistent=true` : si le PC était éteint à 19 h, la
  collecte part au démarrage suivant. Une collecte par jour suffit : les flux
  donnent assez d'articles pour couvrir 24 h (voir l'Avancement du 19/12).
  Installation par `scripts/installer_collecte_systemd.sh`, qui retire aussi
  l'ancienne ligne cron. anacron n'a pas été retenu : il demande en général les droits
  root et ne gère que des périodes d'un jour au moins, sans heure précise.
- **Limite** : un timer utilisateur ne tourne que si la session est ouverte,
  sauf avec `loginctl enable-linger`.

### D30. CamemBERT et comparaison avec la baseline (19/12/2026)
- **Modèle** : `camembert-base`, entrée titre + `texte_propre` (paire du
  tokenizer : le texte est coupé, jamais le titre), 256 jetons au plus.
- **Réglages de départ** : lr 2e-5, 4 époques, lots de 16, AdamW avec 10 %
  de pas d'échauffement puis décroissance linéaire, calcul en float16 sur GPU.
- **Choix sur la validation uniquement** : après chaque époque, seuil au
  meilleur F1 ; on garde l'époque au meilleur F1 (la plus précoce en cas
  d'égalité). La meilleure des graines est aussi choisie sur la validation.
- **3 graines** (42, 43, 44) : le jeu est petit (394 articles
  d'entraînement), les résultats varient d'un entraînement à l'autre. On
  donne la moyenne ± l'écart-type ; le détail par groupe et les erreurs
  sont ceux de la meilleure graine.
- **Évaluation commune** : `src/classification/evaluation.py` (scores,
  choix du seuil, tableaux par groupe, erreurs) est utilisé par la baseline,
  le notebook et `scripts/comparer_modeles.py` : les scores sont calculés de
  la même façon pour les deux modèles.
- **Fichiers** : le notebook lit `annotated/` et écrit le modèle et les
  prédictions (une ligne par article et par graine) sur Google Drive ; la
  baseline écrit ses prédictions dans `data/predictions/`. La comparaison
  se fait en local.

### D31. Titres nettoyés : champ titre_propre (19/12/2026)
- **Problème** : les titres gardaient les étiquettes de rubrique de chaque
  média (Le360 : « Revue du web. », « Interview360. » ; TelQuel :
  « [Tribune] », « [Exclusif] » ; Challenge : « [Vidéo] » ; LesEco :
  « (VIDEO) », « (Edito) » ; MAP : « (Bulletin d'alerte) »). Elles disent qui
  publie, pas de quoi parle l'article (même fuite que D28).
- **Décision** : le module 1 (règles version 5) ajoute le champ
  `titre_propre` : marqueurs de rubrique entre crochets ou parenthèses, en
  tête de titre (« Revue du web. », « Interview360: ») ou en « …360 », puis
  noms de médias et formules de reprise (mêmes règles que D28). Le champ
  `titre` n'est pas modifié.
- **Export** : seul `titre_propre` est exporté (champ du même nom) ; le
  titre brut ne l'est plus, pour qu'aucun modèle ne l'utilise par erreur.
  La baseline, le notebook CamemBERT et la comparaison lisent `titre_propre`.

### D32. Second test « flux réel » : test_naturel_2 (22/12/2026)
- **Problème** : test_naturel ne compte que 120 articles, dont 9 pertinents.
  Un article de plus ou de moins bien classé change le F1 de plusieurs points
  (CamemBERT v1 : 0,63 ± 0,05) ; on ne peut pas départager des modèles
  proches sur ce jeu.
- **Décision** : nouveau split `test_naturel_2`, 250 articles tirés au hasard
  (graine 42, `scripts/creer_test_naturel_2.py`) parmi les 1 161 articles
  rss gardés et sans split au 22/12/2026. Pas de stratification : le jeu doit
  garder la proportion réelle de pertinents du flux. Aucun split existant
  n'est modifié ; le script refuse de tourner une seconde fois.
- **Annotation** : par Claude Code, guide 1.3, à l'aveugle : seuls
  `titre_propre` et `texte_propre` sont lus, sous un numéro d'ordre (pas
  l'identifiant MongoDB, qui contient la date de collecte), sans la source,
  l'URL, la date ni les prédictions des modèles.
- **Évaluation** : les modèles sont évalués sur test_naturel, test_naturel_2,
  leur réunion `test_naturel_reunis` (370 articles, 30 pertinents) et
  test_archive. La liste des jeux est dans `src/classification/evaluation.py`
  (`TESTS`, `JEUX_EVALUES`), commune à la baseline, au notebook et à la
  comparaison.

### D33. CamemBERT version 2 : choix sur la perte de validation (22/12/2026)
- **Diagnostic de la version 1** : test_naturel F1 0,63 ± 0,05,
  test_archive 0,91 ± 0,04. Le modèle retenu (graine 44, époque 1) avait une
  perte d'entraînement de 0,68, presque celle d'un modèle qui répond au
  hasard (ln 2 ≈ 0,69) : il est **sous-entraîné**. Cause : l'époque était
  choisie au meilleur F1 de validation, avec un seuil réglé à chaque époque.
  Sur 69 articles, le F1 prend peu de valeurs et plusieurs époques sont à
  égalité ; la plus précoce était gardée. Un seuil bien placé suffit à donner
  un bon F1 de validation à un modèle qui sépare encore mal les classes.
- **Décision** : 10 époques au plus, arrêt anticipé après 3 époques sans
  baisse de la perte de validation. L'époque et la graine retenues sont
  celles qui ont la plus petite **perte de validation** (elle varie de façon
  continue et mesure la confiance du modèle, pas seulement le côté du seuil).
  Le seuil est choisi ensuite, sur la validation, à l'époque retenue. Les
  pertes d'entraînement et de validation sont affichées à chaque époque.
- **Autres réglages inchangés** : lr 2e-5, lots de 16, 256 jetons, 10 %
  d'échauffement, graines 42, 43, 44. Le taux d'apprentissage décroît sur les
  10 époques prévues : en cas d'arrêt anticipé, il n'atteint pas zéro.
- **Sorties** : `models/camembert-pertinence-v2/` et `predictions/v2/` sur
  Drive ; la version 1 n'est pas écrasée. `scripts/comparer_modeles.py`
  compare la baseline, la v1 et la v2.

### D34. Adoption de CamemBERT v2 après confirmation sur le flux (22/12/2026)
- **Problème** : la règle fixée avant l'entraînement (F1 moyen de CamemBERT
  supérieur à celui de la baseline de plus d'un écart-type) n'est **pas
  respectée** sur test_naturel_reunis : 0,75 ± 0,13 contre 0,65
  (0,75 − 0,13 = 0,62 < 0,65). Les graines varient beaucoup (0,63, 0,89,
  0,72). Le modèle retenu sur la validation (graine 43) obtient 0,89, mais ce
  chiffre seul ne suffit pas : on l'a choisi parmi trois.
- **Décision** : confirmer sur des articles nouveaux avant d'adopter.
  1. `scripts/classer_flux.py` classe avec les deux modèles tous les
     articles gardés sans split (911 au 22/12/2026) et enregistre un champ
     `prediction` (classe, probabilité, seuil, version de chaque modèle,
     date). CamemBERT tourne sur CPU, avec la même entrée que le notebook et
     le seuil de `parametres.json` ; vérifié sur la validation : écart de
     probabilité au plus 0,0003 avec Colab, aucune classe différente.
  2. Échantillon : les articles où les deux modèles sont en désaccord,
     150 au plus, tirés au hasard (graine 42) et mélangés. Il n'y en a que
     53 : tous sont pris.
  3. Annotation par Claude Code, guide 1.3, à l'aveugle (numéro d'ordre,
     `titre_propre` et `texte_propre` seulement, sans source ni
     prédictions). Les annotations portent la marque
     `echantillon: "desaccords_v2"` et ne reçoivent pas de split : ces
     articles restent dans le flux, et aucun jeu de test n'est modifié.
  4. **Règle fixée d'avance** : on adopte CamemBERT s'il a raison dans au
     moins 2 désaccords sur 3 ; sinon on garde TF-IDF.
- **Limite de l'aveugle** : les totaux (130 pertinents pour la baseline, 85
  pour CamemBERT) laissaient deviner que la plupart des désaccords étaient
  des « pertinent selon la baseline », sans dire lesquels.
- **Résultat** : CamemBERT a raison **47 fois sur 53 (89 %)**, la baseline 6
  fois. Règle respectée : **CamemBERT v2 (graine 43) est adopté**. Le
  résultat tient même si l'on inverse les 5 cas limites (44 sur 53, 83 %).
- **Portée de la mesure** : un désaccord n'évalue que les articles où les modèles
  diffèrent ; il ne mesure ni les erreurs communes ni le rappel global.

### D35. Classement quotidien par CamemBERT et négatifs difficiles (22/12/2026)
- **Collecte quotidienne** : le service systemd enchaîne collecte,
  prétraitement puis `classer_flux.py --camembert-seul` (CamemBERT v2 seul,
  la baseline n'est plus calculée). Le classement tourne même si la collecte
  échoue (il ne traite que les articles prétraités pas encore classés). S'il
  échoue, une ligne « ÉCHEC du classement » est écrite dans `cron.log`, et le
  service renvoie le statut de la collecte : un échec du classement ne
  bloque ni ne masque la collecte.
- **Vérification des positifs** : tous les articles du flux classés
  pertinents par CamemBERT sont annotés selon le guide 1.3 (à l'aveugle :
  numéro, titre et texte), avec la marque `echantillon: "positifs_flux_v2"`.
  Cela mesure la **précision réelle** sur le flux. Le rappel n'est pas
  mesuré (il faudrait annoter des articles classés non pertinents).
- **Négatifs difficiles** : les faux positifs reçoivent un champ
  `negatif_difficile: {modele, proba, date}`. Ce sont des exemples négatifs
  sur lesquels le modèle se trompe avec assurance ; ils serviront à une
  future v3. Ils n'ont pas de split : aucun jeu de test n'est modifié, et le
  modèle n'est pas réentraîné.

### D36. Module 3 : guide des types d'événement (22/12/2026)
- **Catégories** (une seule par article pertinent, selon le sujet
  principal) : `meteo_inondations`, `secheresse_ressources`,
  `infrastructures_eau`, `production_agricole`, `marches_prix`,
  `politiques_aides`, `autre`. Guide `docs/guide_types_evenement.md`,
  version 1.0, règles A à J pour les cas à cheval (le sujet plutôt que les
  causes ; épisode ou état ; niveau de l'eau ou ouvrage ; production ou
  vente ; décision publique ou résultat concret ; recherche ; entreprises ;
  accords ; articles à plusieurs sujets).
- **Champ** : `type_evenement: {categorie, justification, annotateur, date,
  version_guide}`.
- **Essai** avant d'annoter davantage : 50 articles pertinents du train,
  tirés au hasard (graine 42, tri par URL), annotés à l'aveugle par Claude
  Code. Les catégories seront ajustées d'après cet essai (guide 1.1).

### D37. Module 3 : guide 1.1 et jeux propres au module (23/12/2026)
- **Guide 1.1** : les cinq propositions tirées de l'essai sont adoptées par
  Claude Code, l'utilisateur ayant demandé de terminer sans validation entre
  les étapes. `politiques_aides` est réduit aux cadres généraux ; financer un
  ouvrage précis relève de `infrastructures_eau` ; sécheresse vue par les
  cultures ou par la ressource : règle K ; un colloque suit son thème.
- **`split_m3`** : jeux séparés de ceux du module 2 (champ `split` intact).
  Les articles qui racontent le même événement (titres et textes proches,
  5 jours d'écart au plus) reçoivent un `groupe_evenement` et restent dans un
  seul jeu. Sinon le test contiendrait des quasi-copies du train.

### D38. Module 3 : modèle retenu (23/12/2026)
- **Choix** : TF-IDF + régression logistique (C = 0,3), retenu sur la
  validation (F1 macro 0,92, contre 0,49 pour le zero-shot NLI et 0,05 pour la
  catégorie majoritaire). C'est aussi le modèle le plus léger : il classe un
  article en une fraction de seconde.
- **Application** : `scripts/classer_types.py`, champ `prediction_type`,
  seulement pour les articles pertinents non annotés. L'annotation reste
  prioritaire.
- CamemBERT pourra le remplacer s'il fait mieux sur la validation, en moyenne
  sur 3 graines (`notebooks/03_camembert_types.ipynb`, pas encore lancé).


### D39. Module 4 : CamemBERT NER complété par des dictionnaires (23/12/2026)
- **Choix** : `Jean-Baptiste/camembert-ner`, meilleur que spaCy sur les 20
  articles de réglage (F1 0,50 contre 0,46), complété par
  `config/dictionnaires.yaml` et quelques motifs.
- **Pourquoi des dictionnaires** : un modèle générique ne connaît ni les
  barrages ni les cultures (F1 0 sur ces deux types), et ils donnent un seul
  nom aux variantes (« Ben Tachfine », « Ibn Tachfin »).
- **`region_souss`** : une phrase doit apporter une information sur un lieu ou
  un barrage de la région. Une énumération de 4 lieux ou plus ne compte pas,
  sauf pour la météo.

### D40. Module 5 : règles, avec phrase source (23/12/2026)
- **Choix** : des règles lisibles (nombre + unité → indicateur, puis sujet,
  date et lieu les plus proches), sur `texte_propre`.
- La phrase source est toujours gardée. La date du fait reste vide si elle
  n'est pas écrite ; la date de publication reste à part.
- **Limite acceptée** : le sujet est souvent faux (voir les scores). Le
  dashboard affiche un avertissement et la phrase source à côté du chiffre.

### D41. Module 6 : BERTopic (23/12/2026)
- **Choix** : BERTopic (14 thèmes) plutôt que LDA (8 thèmes) : meilleur en
  cohérence, en stabilité et à la lecture.
- **Prix à payer** : environ 80 articles sur 371 sont jugés « sans thème » par
  BERTopic. On les rattache au thème le plus proche, donc leur thème est moins sûr.
- **Modèle fixe** : un nouvel article va au thème le plus proche, sans
  réentraînement. Les noms (`config/themes.yaml`) restent valables, mais un
  sujet vraiment nouveau ne créera pas de thème.

### D42. MySQL dans Docker, dashboard et chaîne quotidienne (23/12/2026)
- **MySQL 8.4 dans un conteneur** (port 3307, volume gardé, redémarrage
  automatique) : le MySQL de la machine demande un mot de passe administrateur.
  `sql/creer_utilisateur.sql` permet d'y revenir en changeant `.env`.
- **Transfert** : une transaction ; l'article est mis à jour, ses entités, faits
  et thème sont remplacés. Pas de texte complet, seulement 300 caractères.
- **Dashboard** : lit MySQL ; les scores sont lus dans les rapports, jamais
  recopiés. Flux et archive sont séparés, les reprises ne sont pas comptées.
- **Chaîne quotidienne** : un script (`scripts/chaine_quotidienne.sh`) lancé
  par le timer. Un échec d'analyse écrit « ÉCHEC » et n'empêche ni la collecte
  ni les étapes suivantes.

### D43. Faits fiables : la précision avant le rappel (23/12/2026)
- **Choix** : n'afficher que le taux de remplissage ou le volume stocké d'un
  barrage nommé, dans la même proposition que le nombre (guide des faits 1.1,
  partie 5 ; `src/extraction/faits_fiables.py`). Remplace la limite acceptée en D40.
- **Contrôles** : taux entre 0 et 100 %, volume au plus égal à la capacité connue
  (25 barrages dans `config/dictionnaires.yaml`, 5 % de tolérance). Lieu = bassin du
  dictionnaire ; date vide si elle n'est pas liée au chiffre.
- **Règle d'affichage** fixée avant la mesure : précision d'au moins 0,80 au
  test. Le dashboard lit la décision dans `config/faits_fiables.json`. Les autres
  faits restent en base (`faits.fiable = 0`), sans être chargés par le dashboard.

### D44. Types : CamemBERT remplace TF-IDF (23/12/2026)
- Guide des types 1.1 validé par l'utilisateur. Remplace le choix de D38.
- **Règle fixée d'avance**, remplie : moyenne de 0,83 (plus que 0,75) et 13
  désaccords gagnés contre 5. Graine 43, choisie sur la validation, même si la
  graine 44 fait mieux au test.
- **« Incertain »** sous une probabilité de 0,44, seuil choisi sur la validation.
- `config/modele_types.json` donne le modèle et le seuil : la chaîne quotidienne
  n'a pas changé, elle utilise CamemBERT par ce fichier.

### D45. Relecture humaine à part (23/12/2026)
- `dashboard/relecture.py`, 30 types et 20 entités (graine 42), collection
  `relectures`. L'échantillon est figé au premier lancement ; les annotations ne
  sont jamais modifiées.

### D46. Sigles et chiffres romains (23/12/2026)
- Un sigle inconnu n'est plus un lieu (STEP, RN1) ; il devient un organisme s'il
  en a la forme (ORMVA, ABH…). Les lieux connus sous un sigle (TTA) sont dans le
  dictionnaire.
- « Hassan II » n'est plus confondu avec « Hassan 1er ».

### D47. La relecture ne change ni les étiquettes ni les scores (23/12/2026)
- Les corrections de l'auteur restent dans la collection `relectures`. Changer une
  étiquette de test après avoir vu les prédictions fausserait la mesure.
- **Sauvegarde** : GitHub ne contient ni la base ni les modèles ; le README explique
  comment les sauvegarder (`mongodump`) et les restaurer.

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

### 2026-12-17 — Session 2 : analyse avant prétraitement et correctif Le360

**Ce qui a été fait**
- Dépôt git initialisé. Le `.gitignore` exclut `.venv`, le contenu de
  `data/`, les journaux (`*.log*`) et les secrets. Premier commit `550baa0`
  (état du module 0).
- Analyse du corpus en lecture seule, pour préparer le module 1 (482
  articles au moment de l'analyse).
- Correctif du module 0 :
  - `fetch.py` : lecture de `Fusion.globalContent` et `diagnostic_echec()` ;
  - nouveau champ `erreur_extraction` ;
  - nouveau script `scripts/reextraire.py`.

**Résultats de l'analyse (482 articles)**
- **Échecs non détectés : 30 articles Le360.**
  - 26 ont le texte parasite `default-output-block.skip-main` mais le statut
    `brut`. Il s'agit surtout de la rubrique sports.
  - 4 caricatures ont pour texte le chapeau d'un autre article.
- 2 articles Agrimaroc sont réservés aux abonnés, avec un titre brouillé.
  Il y a aussi 1 page vide et 2 textes TelQuel tronqués.
- Langues : 3 articles en anglais (TelQuel), aucun en arabe.
- Aucun doublon exact réel. **Quasi-doublons : 21 groupes, 53 articles, soit
  32 en trop.** Ce sont presque toujours des dépêches MAP reprises par La Vie
  Éco, SNRTnews, LesEco, Challenge ou TelQuel.
- Aucune balise HTML restante. **Boilerplate** :
  - les blocs « à lire aussi » de Médias24 (8 articles) contiennent le chapeau
    d'autres articles : c'est une contamination du texte ;
  - « Lire aussi | … » chez Challenge (17 articles) ;
  - « Articles en relation » chez SNRTnews ;
  - « (Avec MAP) » ;
  - les signatures de LesEco.

**Résultats du correctif** (après la collecte de 19 h : 502 articles)
- 34 articles ciblés et retéléchargés.
- **27 articles Le360 réparés**, de 612 à 12 434 caractères.
- Restent en échec, cette fois avec le bon statut : 4 caricatures Le360 (de
  l'image seule, sans texte), 2 articles Agrimaroc réservés aux abonnés et 1
  journal électronique d'Aujourd'hui le Maroc.
- Corpus : 495 articles `brut` et 7 `echec_extraction`.
  - Longueur moyenne : de 3 797 à **4 002 caractères**.
  - Textes de moins de 300 caractères : de 32 à **2**.
  - 31 articles gardent leur ancien texte dans `texte_extraction_initiale`.

**Problèmes rencontrés et solutions**
- trafilatura ne lit pas le corps des articles Le360 de certaines rubriques.
  Le texte est pourtant présent dans les données JSON intégrées à la page :
  on lit ces données (voir D10).
- Avant le correctif, le statut ne dépendait que d'un texte non vide. Il
  dépend maintenant d'un diagnostic du contenu.

**Prochaines étapes**
- Module 1 : nettoyage, filtres, langue, dédoublonnage, puis normalisation,
  selon les choix de D11.
- ~~Un article Le360 est en espagnol~~ *(corrigé en session 3 : seul son
  titre, « Mundial 2030: ¡Señora Cristina Cubero… », est en espagnol ; le
  texte est en français, et l'article est donc gardé à juste titre).*

### 2026-12-17 — Session 2 (suite) : pertinence par mots-clés et état de Google News

**Ce qui a été fait**
- Commit du correctif Le360 (`fc1cd48`). Une règle de commit à la fin de
  chaque étape validée a été ajoutée dans `CLAUDE.md`.
- D11 révisée : seuil de 150 caractères ; on garde le quasi-doublon le plus
  ancien, avec un champ `reprises`.
- Comptage des articles potentiellement pertinents par mots-clés : une
  analyse ponctuelle, sans fichier ajouté au projet.
- Nouveau test de Google News RSS.

**Comptage par mots-clés** (495 articles `brut`, titre et texte)

Deux niveaux de comptage :
- « mention » : le mot apparaît au moins une fois ;
- « centré » : le mot est dans le titre, ou apparaît au moins 3 fois.

Le niveau Souss demande en plus un terme régional : Souss, Massa, Agadir,
Chtouka, Taroudant, Tiznit, Inezgane, Aït Melloul, Tata, Biougra, Oulad Teima,
ou un barrage de la région.

| Thème | Maroc mention | Maroc centré | Souss mention | Souss centré |
|---|---:|---:|---:|---:|
| eau (ressource, hydrique) | 30 | 13 | 5 | 4 |
| barrage | 5 | 1 | 0 | 0 |
| sécheresse | 8 | 0 | 2 | 0 |
| pluie / précipitations | 15 | 10 | 5 | 2 |
| irrigation | 3 | 1 | 3 | 1 |
| dessalement | 7 | 1 | 3 | 1 |
| nappe / eaux souterraines | 1 | 0 | 0 | 0 |
| agriculture (dont agrumes, élevage, récoltes) | 69 | 31 | 7 | 1 |
| climat | 35 | 3 | 2 | 0 |
| **Au moins un thème** | **122** | **52** | **14** | **6** |

- 30 articles citent la région, quel que soit le sujet.
- Les 6 articles « Souss centré » :
  - 2 bulletins météo nationaux (Le360) ;
  - l'introduction en Bourse de Watec (dessalement) ;
  - la sécurité hydrique dans le Souss-Massa (La Vie Éco) ;
  - l'eau potable à Tiznit (Aujourd'hui le Maroc) ;
  - l'eau et la clémentine (Agrimaroc).
- **Conclusion** : les flux généralistes donnent environ 10 % d'articles du
  thème au niveau Maroc, et **environ 1 % au niveau Souss**. Pour le
  classifieur (module 2), il faudra beaucoup plus d'exemples positifs que ce
  que la collecte quotidienne apporte.
- **Limites** :
  - « eau » et « agriculture » ratissent large (Bourse, export, Aïd) ;
  - les blocs « à lire aussi » de Médias24 n'étaient pas encore nettoyés ;
  - les reprises (quasi-doublons) sont comptées plusieurs fois.

**Google News RSS** (10 mots-clés)
- **Les flux fonctionnent** : HTTP 200 et de 18 à 100 résultats par mot-clé,
  soit 444 résultats uniques. ~~Le `robots.txt` de Google News n'interdit pas les flux RSS.~~
  **Erreur corrigée le 17/12/2026** : ce `robots.txt` contient
  `User-agent: *` puis `Disallow: /`. **Tous les chemins `/rss/…` sont
  interdits aux robots**, y compris la recherche. Mon contrôle ne cherchait
  que les règles contenant « rss » et a manqué ce `Disallow: /` général.
  Voir l'entrée « Archive : Google News interdit par robots.txt ».
- **Les liens ne sont toujours pas décodables.** Le contenu en base64 est un
  jeton opaque (`AU_yqL…`), et la redirection reste sur une page JavaScript.
  Le flux reste donc désactivé.
- **Ce sont surtout des archives** : 172 résultats datent de 2026, mais
  environ 25 seulement des 30 derniers jours ; les autres remontent de 2008
  à 2025.
- **Environ 59 % viennent de nos propres sources** (262 sur 444 : Le360 91,
  LesEco 38, Médias24 32, Agrimaroc 27, La Vie Éco 26, TelQuel 22,
  Hespress 20). Les autres viennent de Le Matin (25), Le Desk, L'Opinion,
  H24info, Atalayar, Jeune Afrique…
- Aucun de ces 444 titres n'est dans notre corpus : nos flux ne remontent
  que quelques jours en arrière.
- **Piste à décider** : Google News donne le titre, la source et la date
  d'articles pertinents anciens. On pourrait les retrouver directement sur le
  site du média d'origine, par exemple via son plan de site (sitemap), plutôt
  qu'en décodant le lien Google. Cela fournirait des exemples positifs pour
  le module 2.

### 2026-12-17 — Session 3 : module 1 (prétraitement)

**Ce qui a été fait**
- Commit `9e97b81` : comptage par mots-clés, D11 révisée, D12.
- `src/preprocessing/` :
  - `nettoyage.py` : texte propre, langue, filtres ;
  - `doublons.py` : 5-grammes de mots, Jaccard et inclusion, regroupement en
    groupes, original le plus ancien ;
  - `normalisation.py` : spaCy `fr_core_news_sm`, `NUM`, unités.
- `scripts/pretraiter.py` : script relançable avec bilan chiffré.
  `scripts/reextraire.py` remet à zéro le prétraitement d'un article réparé.
- Dépendances ajoutées : langdetect 1.0.9, spaCy 3.8 et fr_core_news_sm 3.8.0.

**Résultats** (502 articles, dont 7 en `echec_extraction` non traités)
- **456 articles gardés** (`pretraite`) et **39 écartés**, soit 35
  quasi-doublons, 1 doublon exact et 3 articles en anglais (TelQuel).
- Aucun article sous 150 caractères. Le texte gardé le plus court fait 251
  caractères (TelQuel).
- **24 groupes de doublons** (60 articles). Aucun groupe ne contient deux
  articles d'une même source, et l'original est toujours le plus ancien.
  - L'unique doublon exact est la même dépêche publiée mot pour mot par
    SNRTnews (11 h 10) puis Le360 (13 h 31).
  - 1 seule paire n'est retenue que par le critère d'inclusion (J = 0,44,
    I = 0,81) : c'est bien la même dépêche, avec un paragraphe ajouté.
- **Nettoyage** : 2,6 % du texte retiré en moyenne. Le détail par source :
  - Médias24 : 30,6 %, à cause des blocs « à lire aussi » ;
  - Challenge : 4,1 % ;
  - Le360 : 0,8 % ;
  - TelQuel : 0,5 % ;
  - MAP, Yabiladi, Hespress, La Vie Éco : 0 %.
- **Texte normalisé** : 331 jetons par article en moyenne, avec un
  vocabulaire de 12 099 lemmes. Lemmes les plus fréquents : NUM, maroc,
  pourcent, national, marocain, santé, public, ministre, projet…
- Tests :
  - une relance immédiate traite 0 article ;
  - 3 reprises remises à `brut` sont retrouvées comme doublons du même
    original, sans doublon dans `reprises`.
- Durée : environ 1 minute pour 495 articles, surtout à cause de spaCy.

**Problèmes rencontrés et solutions**
- Lemmes « être » et « nouveau » parmi les plus fréquents : les formes
  conjuguées ou accordées ne sont pas dans la liste des mots vides. On filtre
  désormais aussi sur le lemme.
- Article au titre espagnol : la détection se fait sur le texte, qui est en
  français. Il est donc gardé, ce qui corrige la note de la session 2.
- Petite erreur du modèle spaCy : « stocke » donne le lemme « stock ». C'est
  acceptable pour TF-IDF et LDA. On pourra essayer `fr_core_news_md` si
  besoin.

**Vérification de Médias24** (30,6 % du texte retiré, à la demande de
l'utilisateur)
- 3 articles ont été inspectés, avant et après nettoyage. Le texte retiré
  est uniquement le bloc « à lire aussi » : 5 ou 6 titres d'**autres**
  articles, chacun suivi de son chapeau. Il représente en moyenne 44 % des 15
  articles concernés. Aucun paragraphe de l'article lui-même n'est supprimé.
- Deux éléments d'interface restaient en fin de texte :
  - « Je m'abonne », qui signale 2 articles réservés aux abonnés et tronqués
    (environ 400 et 600 caractères : le chapeau seul est gardé) ;
  - « À découvrir ».
- Ces deux lignes ont été ajoutées aux coupures de Médias24. Les règles sont
  passées en **version 2**, et le corpus a été retraité automatiquement : on
  obtient les mêmes chiffres, et il ne reste plus aucune de ces deux lignes.
- Les autres lignes courtes répétées sont du vrai contenu :
  - « Mesdames et Messieurs, » ouvre des discours officiels (SNRTnews) ;
  - les intertitres variables de TelQuel.

**Validation du module 1**
- Module 1 validé.
- Les 2 articles Médias24 tronqués sont gardés avec `tronque: true` (D14).
  Après la version 3 des règles, ce sont les 2 seuls articles marqués.

**Prochaines étapes**
- Décider si le prétraitement doit suivre automatiquement chaque collecte
  dans la tâche cron.
- Extension du module 0, « archive ciblée » (voir l'étape prévue).
- Puis annotation et module 2.

### 2026-12-17 — Dépôt GitHub et utilisation sur Colab

**Ce qui a été fait**
- **`.gitignore` vérifié** avec `git check-ignore` sur des chemins de test.
  Sont bien ignorés : `.env`, `data/raw/*`, `data/processed/*`,
  `data/annotated/*`, `models/*`, `venv/` et `.venv/`, `__pycache__/`,
  `.ipynb_checkpoints/` et `*.log`.
- **Historique vérifié** (`git log --all --name-only`) : aucun secret, aucune
  donnée et aucun journal n'a été commité. Dans `data/` et `models/`, seuls
  les fichiers vides `.gitkeep` sont versionnés, pour garder l'arborescence.
- **Remote** `origin` = dépôt GitHub privé `ismailoubraim/projet-nlp-souss`.
  Branche `main` poussée avec ses 3 commits validés.
- **README** : section « Utilisation sur Google Colab », avec :
  - un jeton GitHub en lecture seule, stocké dans les Secrets de Colab ;
  - le clonage puis le retrait du jeton de la configuration git ;
  - `pip install -e .` ;
  - les données annotées et les modèles sur Google Drive.
- Le module 1 n'est pas inclus dans ce commit : il attend encore d'être
  validé.

### 2026-12-17 — Module 1 validé et prétraitement automatique

**Ce qui a été fait**
- Module 1 commité et poussé (`93c5f75`), avec le champ `tronque` (D14).
- `CLAUDE.md` : « commit et push à la fin de chaque étape validée ».
- **cron** : `(collecter.py && pretraiter.py) > cron.log`, à 7 h et 19 h.
  - `&&` : le prétraitement ne tourne que si la collecte réussit.
  - `cron.log` contient les deux bilans de la dernière exécution.

**Résultats**
- Test de la commande exacte de cron, lancée depuis `/` avec `sh` : code
  retour 0.
- 19 nouveaux articles collectés, puis prétraités dans la foulée : 15
  gardés, 3 quasi-doublons et 1 doublon exact, rattachés à 3 groupes.
- Corpus : 521 articles, dont 471 `pretraite`, 43 `ecarte`, 7
  `echec_extraction` et 0 `brut` en attente.

**Prochaines étapes**
- Plan de l'extension « archive ciblée » du module 0 (D12), à valider avant
  de coder.

### 2026-12-17 — Étape 0 de l'archive : respect du Crawl-delay

**Ce qui a été fait**
- Plan de l'archive validé (D15, D16).
- **Correctif du module 0** : `Telechargeur.get()` vérifie toujours
  `robots.txt`, puis applique le plus grand délai entre celui de la
  configuration (2 s) et le `Crawl-delay` du site.

**Problème corrigé**
- La Vie Éco demande `Crawl-delay: 10` à tous les robots. Jusqu'ici, notre
  collecte quotidienne n'appliquait que 2 s entre deux requêtes. Le code
  vérifiait bien les `Disallow`, mais ignorait le `Crawl-delay`.

**Résultat**
- Deux requêtes vers La Vie Éco prennent maintenant 20,1 s : 10 s après
  `robots.txt`, puis 10 s entre les deux pages. Médias24 reste à 2 s.

### 2026-12-17 — Archive : Google News interdit par robots.txt (plan suspendu)

**Constat**
- `robots.txt` de news.google.com : `User-agent: *` puis `Disallow: /`, avec
  seulement l'accueil, `/topics/`, `/publications/`, `/stories/` et `/about`
  autorisés. Tous les flux `/rss/…`, y compris la recherche, sont **interdits
  aux robots**.
- L'erreur a été détectée grâce au correctif de l'étape 0 : `get()` vérifie
  maintenant `robots.txt` pour **chaque** requête, et il a refusé la
  recherche Google News.
- Ce qui a été fait jusqu'ici en dehors de cette règle :
  - le module 0 avait testé les flux Google News ;
  - les sessions 1 et 2 les avaient analysés : environ 30 requêtes au total,
    sans rien collecter en base.
- Désormais, le `Telechargeur` refuse ces URL, et `test_feeds.py` les
  affichera en échec (KO).
- L'étape 1 du plan D16 (inventaire Google News) **n'est pas réalisable dans
  les règles**, et elle n'a pas été lancée.

**Alternative étudiée : les mots-clés dans les URL des plans de site**
- Les URL des 6 sources contiennent le titre de l'article sous forme de slug.
  On peut donc chercher les mots-clés (`barrage`, `secheresse`,
  `dessalement`…) directement dans les URL des plans de site autorisés, sans
  Google News et sans correspondance titre ↔ URL à deviner.
- Coût d'une première lecture des plans de site de 2020 à 2026, avec le
  délai de chaque site (mis en cache ensuite) :

| Site | Organisation des plans de site | Estimation |
|---|---|---|
| LesEco | mensuels, environ 640 URL par mois | 84 fichiers, environ 3 min |
| Hespress FR | mensuels | 84 fichiers, environ 3 min |
| Agrimaroc | 79 fichiers de 200 URL, du plus récent au plus ancien | environ 3 min |
| Le360 | par rubrique, paginés, profondeur limitée | à mesurer |
| Médias24 | 2 477 fichiers de 50 URL, classés par date de modification (la date de publication est dans l'URL) | environ 80 min |
| La Vie Éco | 431 fichiers de 200 URL, `Crawl-delay` de 10 s | environ 70 min |

- En attente de la décision de l'utilisateur.

### 2026-12-17 — Archive : simulation sur les plans de site

**Ce qui a été fait**
- `src/collect/archive.py` :
  - lecture des plans de site avec cache dans `data/raw/sitemaps/` ;
  - trois types de plans de site : mensuel, Yoast, Arc ;
  - recherche des termes dans le slug ;
  - sélection des articles.
- `scripts/archiver.py` : mode `--simulation` (sélection écrite dans
  `data/raw/archive_selection.json`) et mode collecte. `extraire_article()`
  renvoie maintenant aussi le titre de la page.
- Section `archive` ajoutée à `config/sources.yaml` : 18 termes de slug, 4
  sites, période du 01/2020 au 11/2026, objectif de 300 articles et ratio
  de 0,5.
- Simulation en environ 35 minutes, sans aucune erreur. Rien n'a été écrit
  dans MongoDB.

**Résultats**
- URL lues : 217 567 au total.
  - LesEco 46 912, Hespress 99 018, Agrimaroc 10 244, Le360 61 393.
  - Le360 ne remonte presque pas avant 2023 : sa pagination est limitée à
    10 000 articles par rubrique.
- Candidates ciblées (au moins un terme dans le slug) : 3 387.
  - Hespress 1 016, Agrimaroc 902, Le360 866, LesEco 603.
  - Termes les plus fréquents : barrage (809), inondation (402),
    sécheresse (376), agrume (338), dessalement (283).
- Sélection : 300 articles ciblés et 150 aléatoires, répartis de 2020 à 2026.
  Chaque article aléatoire a été tiré dans le même site et le même mois
  qu'un article ciblé, sans aucun repli sur l'année.
- **Vérification manuelle de 30 URL ciblées**, jugées sur le slug :
  - 24 pertinentes selon D12 ;
  - 2 limites : une caricature (« L'œil de Gueddar »), qui donnera
    probablement un échec d'extraction, et un article technique sur le jus
    d'agrumes ;
  - 4 hors sujet : 3 hors du Maroc (inondations à Kinshasa, sécheresse en
    Espagne, barrage de la Renaissance) et 1 faux sens (« barrages » de la
    Coupe du monde, en football).
  - Précision estimée : environ 80 à 87 %. Les erreurs sont acceptables, car
    l'annotation reste manuelle (D15). Elles feront même de bons exemples
    négatifs difficiles.

**Limites constatées**
- **Dates d'Agrimaroc et de Le360** : leur `<lastmod>` est une date de
  modification. Agrimaroc a rafraîchi beaucoup d'anciens articles en
  2026-11, d'où 477 candidates « 2026 ». La vraie date de publication sera
  lue dans la page lors de la collecte.
- Agrimaroc publie aussi en arabe (slugs encodés `%d8…`). Ces articles
  seront écartés par le filtre de langue du module 1.

### 2026-12-17 — Archive : collecte réelle et prétraitement

**Ce qui a été fait**
- `archiver.py` sur les 450 URL sélectionnées (environ 20 minutes), puis
  `pretraiter.py`.

**Résultats par type_source** (après prétraitement)

| | Total | Gardés | Écartés | Échecs d'extraction |
|---|---:|---:|---:|---:|
| rss | 521 | 471 | 43 | 7 |
| archive_ciblee | 300 | 288 | 4 | 8 |
| archive_aleatoire | 150 | 138 | 8 | 4 |
| **Corpus** | **971** | **897** | **55** | **19** |

- **Raisons des écarts** :
  - rss : 38 quasi-doublons, 2 doublons exacts, 3 articles non français ;
  - archive ciblée : 3 textes trop courts (des caricatures de Le360), 1
    quasi-doublon ;
  - archive aléatoire : 7 articles en arabe (Agrimaroc), 1 texte trop court.
- **Échecs de l'archive** (12) :
  - 5 erreurs réseau passagères (connexion coupée), à retenter avec
    `reextraire.py` ;
  - 5 caricatures de Le360 (de l'image seule) ;
  - 2 articles Agrimaroc réservés aux abonnés.
- **Répartition par vraie année de publication** (articles gardés, aucune
  date manquante) :

| Année | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|
| ciblée | 40 | 45 | 41 | 42 | 39 | 42 | 29 |
| aléatoire | 18 | 19 | 22 | 18 | 20 | 19 | 16 |

  Le rapport d'environ 2 ciblés pour 1 aléatoire est respecté **chaque
  année**, ce qui atteint l'objectif de D15 : la date ne permet pas de
  deviner le type d'article.
- **Par site** (articles gardés, ciblés et aléatoires) : Hespress 95 + 46,
  Agrimaroc 82 + 35, Le360 57 + 33, LesEco 54 + 24.
- **Précision des dates des plans de site**, comparées à la vraie date de
  publication :
  - LesEco, Hespress et Le360 : 100 % dans le même mois ;
  - Agrimaroc : 101 sur 126 dans le même mois, mais **22 avec plus de 12
    mois d'écart**, car le `lastmod` est une date de modification. C'est la
    vraie date qui est enregistrée.
- **Corpus total** : 897 articles prétraités, avec un vocabulaire de 16 498
  lemmes. « eau », « barrage » et « agricole » entrent maintenant dans les
  lemmes les plus fréquents.

**Problèmes rencontrés**
- Une coupure réseau a rendu le `robots.txt` de Le360 momentanément
  illisible. Le code continue dans ce cas, ce qui est une convention
  courante. Le `robots.txt` de Le360 n'interdit que `/recherche`, donc il n'y
  a pas eu d'impact. Une amélioration possible serait de réessayer plus tard
  plutôt que de continuer.

**Prochaines étapes**
- Retenter les 5 erreurs réseau (`python scripts/reextraire.py`).
- Module 2 : script d'export pour l'annotation, guide d'annotation (D17),
  annotation, puis baseline TF-IDF + régression logistique.

### 2026-12-17 — Module 2 : préparation de l'annotation

**Ce qui a été fait**
- **Guide d'annotation** ajouté dans `docs/guide_annotation.md` (version
  1.0). La règle 2 de D17 (le sujet, pas le mot-clé) est validée. Le guide
  est cité dans D17 et dans le README.
- **robots.txt illisible** (D19) : la page n'est plus téléchargée, et
  robots.txt sera relu au prochain essai. Testé dans trois cas : domaine
  injoignable et réponse 503 (page refusée, rien mémorisé), Médias24
  (autorisé, mémorisé).
- **Ré-extraction** (`reextraire.py`, désormais aussi sur l'archive) :
  23 articles ciblés, 9 réparés.
  - Les **5 erreurs réseau de l'archive sont réparées** et gardées après
    prétraitement, avec leur titre et leur vraie date complétés depuis la
    page (Le360 ×2, Agrimaroc, Hespress, LesEco).
  - 14 restent en échec, et c'est normal : 9 caricatures Le360 (image
    seule), 4 articles Agrimaroc réservés aux abonnés, 1 « journal électronique »
    d'Aujourd'hui le Maroc (page sans texte).
  - Le360 sert le même texte pour deux articles différents (Barik et le
    PSU) : le site renvoie vraiment ce texte pour les deux adresses. L'un
    est écarté comme doublon exact.
  - Après prétraitement : **902 gardés**, 55 écartés, 14 en échec (971).
- **Jeux de données** (D18), 651 articles :

| split | rss | archive_ciblee | archive_aleatoire | total |
|---|---:|---:|---:|---:|
| train | 80 | 234 | 110 | 424 |
| validation | 20 | 59 | 28 | 107 |
| test | 120 | 0 | 0 | 120 |

  Les 251 autres articles rss gardés n'ont pas de split : ils restent
  disponibles pour plus tard.

**Prochaines étapes**
- Plan de l'interface d'annotation Streamlit, à valider avant de coder.
- Annotation, puis baseline TF-IDF + régression logistique.

### 2026-12-18 — Module 2 : interface d'annotation

**Ce qui a été fait**
- Plan validé, avec deux ajouts : la date et l'URL sont masquées aussi, et
  un mode « Trancher les À revoir » est disponible (D20).
- `scripts/annoter.py` est écrit, et `streamlit` a été ajouté à
  `requirements.txt`.
- **Test automatique** avec l'outil de test de Streamlit (`AppTest`), sur
  une base de test temporaire (5 articles copiés) qui a été supprimée
  ensuite. La base réelle n'a pas été touchée : 0 annotation.
  - La source et l'URL sont absentes de la page.
  - « Lire la suite » est présent.
  - Une étiquette fait passer à l'article suivant, et la note est vidée.
  - Les compteurs sont justes.
  - « Précédent » permet de corriger, et l'ancienne étiquette est
    conservée.
  - La version 1.0 du guide est enregistrée.
  - Le mode « Trancher » affiche la note et ne propose que les deux
    décisions.
  - Une nouvelle session reprend sur un article non annoté.

**Prochaines étapes**
- Annoter les 651 articles avec le guide.
- Script d'export vers `data/annotated/` pour Colab, puis baseline TF-IDF +
  régression logistique.

### 2026-12-19 — Module 2 : annotation par Claude Code, lot 1

**Ce qui a été fait**
- Nouvelle méthode d'annotation (D21).
- **Lot 1** : 50 articles annotés dans l'ordre de l'interface, en lisant
  le titre et environ 1 800 caractères de `texte_propre`.
  - Résultat : 23 pertinents, 27 non pertinents, 0 à revoir.
  - Règles appliquées : règle 8 (sport, tourisme) 4 fois, règles 3 (météo)
    et 7 (agroalimentaire) 3 fois chacune, règles 1 (étranger), 4 (prix)
    et 5 (entreprises) 2 fois chacune.
- **Avancement** : 68 articles annotés sur 651 (18 par l'utilisateur, 50
  par Claude Code).

**Prochaines étapes**
- Vérification du lot 1 par l'utilisateur, puis les lots suivants.

### 2026-12-19 — Module 2 : guide 1.1, accord, lot 2

**Ce qui a été fait**
- Les 18 annotations humaines sont marquées `humain`, et Casablanca est
  corrigé (D22).
- Règle 10 ajoutée au guide (version 1.1). L'article « Explosion sur le
  chantier du barrage Mokhtar Soussi » serait non pertinent selon cette
  règle. L'annotation humaine n'est pas modifiée, et elle est déjà non
  pertinente.
- Mesure d'accord : 88,9 % (kappa 0,78), avec un biais signalé en D22.
- Interface : affichage de la règle, de la justification et de
  l'annotateur. Testé sur une base temporaire.
- **Lot 2** (guide 1.1) : 23 pertinents, 24 non pertinents, **3 à
  revoir**. L'annotation est arrêtée sur deux types de cas que le guide ne
  couvre pas :
  - les **contenus techniques généraux**, sans actualité marocaine
    (techniques d'irrigation, insectes des céréales) ;
  - l'**aide humanitaire du Maroc** à un pays étranger après une
    catastrophe climatique (inondations en Espagne).
- **Avancement** : 118 / 651.

### 2026-12-19 — Module 2 : guide 1.2 et annotation complète

**Ce qui a été fait**
- Guide passé en version 1.2 : précision de la règle 1 et règle 11 (D23).
  Les 3 « à revoir » du lot 2 sont tranchés (non pertinents).
- Annotation de tous les articles restants par Claude Code, lots 3 à 13,
  sans arrêt entre les lots (D24).

| Lot | Pertinents | Non pertinents | Guide |
|---|---:|---:|---|
| 3 | 18 | 32 | 1.2 |
| 4 | 21 | 29 | 1.2 |
| 5 | 19 | 31 | 1.2 |
| 6 | 26 | 24 | 1.2 |
| 7 | 20 | 30 | 1.2 |
| 8 | 22 | 28 | 1.2 |
| 9 | 16 | 34 | 1.2 |
| 10 | 22 | 28 | 1.2 |
| 11 | 27 | 23 | 1.2 |
| 12 | 21 | 29 | 1.2 |
| 13 | 14 | 19 | 1.2 |

- **Résultat** : 651 / 651 annotés (633 par Claude Code, 18 à la main).
  281 pertinents, 370 non pertinents, 0 à revoir.

| Split | Pertinents | Non pertinents | Total |
|---|---:|---:|---:|
| train | 224 | 200 | 424 |
| validation | 48 | 59 | 107 |
| test | 9 | 111 | 120 |

- **Part de pertinents par type de source**, ce qui confirme le biais
  prévu en D15 :
  - rss : 16 sur 220 (7,3 %) ;
  - archive_ciblee : 240 sur 293 (81,9 %) ;
  - archive_aleatoire : 25 sur 138 (18,1 %).
- **Règles les plus utilisées** : 8 (sport, tourisme ; 46 non
  pertinents), 1 (étranger ; 41 non pertinents, 6 pertinents), 3 (météo ;
  21 pertinents, 7 non pertinents), 7 (agroalimentaire ; 14 pertinents),
  2 (mot-clé trompeur ; 11 non pertinents). 459 articles clairs n'ont pas
  eu besoin d'une règle.
- Les 115 annotations faites avec les guides 1.0 et 1.1 ont été
  contrôlées sur leurs titres. Aucune n'est contredite par les règles
  ajoutées en 1.2.

**Problèmes constatés**
- **Jeu de test** : seulement 9 pertinents sur 120 (les rss sont rarement
  pertinents). Le F1 sur la classe pertinente reposera sur 9 exemples :
  il sera très instable. La validation n'a aucun rss pertinent sur 20.
- **Biais de D15** : la part de pertinents dépend très fortement du type
  de source. Un modèle peut apprendre le style des archives ciblées plutôt
  que le sujet. Il faudra le vérifier dans l'évaluation (scores séparés
  par type de source).
- **Cas nouveaux**, notés mais sans changer le guide : nominations dans
  des institutions agricoles (traitées de façon inégale), cultures
  réglementées (cannabis), petites inondations face à la règle 3, revues
  de presse, sécurité autour des ouvrages, aquaculture, mesures
  climatiques hors eau et agriculture (fiscalité CO2).

**Prochaines étapes**
- Relecture de l'échantillon de 30 articles par l'utilisateur, et décision
  sur les règles proposées.
- Décider quoi faire du jeu de test, qui est déséquilibré.
- Script d'export vers `data/annotated/` pour Colab, puis baseline TF-IDF +
  régression logistique.

### 2026-12-19 — Module 2 : guide 1.3, splits version 2 et export

**Ce qui a été fait**
- Échantillon de 30 articles validé par l'utilisateur.
- **Guide 1.3** (D26). Revérification des articles touchés par les sept
  règles :
  - AMIMA (élection d'un président) : pertinent → non pertinent (règle 12) ;
  - « Revue du web. Aïd al-Adha… » : pertinent → non pertinent (règle 9 :
    un titre sur trois porte sur l'agriculture) ;
  - loi sur le cannabis : reste pertinent, règle 13 ;
  - aquaculture et stress hydrique : reste pertinent, règle 14 ;
  - 4 nominations déjà non pertinentes reçoivent la règle 12 ;
  - inondations, sécurité des ouvrages, énergie et transport : aucune
    étiquette ne change ;
  - les anciennes annotations sont gardées dans `annotations_precedentes`.
- **Annotations humaines** non modifiées. Décision proposée : « ORMVA de la
  Moulouya : Mohamed Yacoubi directeur » passerait en non pertinent (règle
  12 : simple nomination, sans programme). Les autres annotations humaines
  restent conformes au guide 1.3.
- Après corrections : 279 pertinents, 372 non pertinents.
- **Splits version 2** (D25) :

| split | rss | archive_ciblee | archive_aleatoire | total |
|---|---|---|---|---|
| train | 6 P / 79 NP | 173 P / 39 NP | 17 P / 82 NP | 196 P / 200 NP |
| validation | 1 P / 14 NP | 30 P / 7 NP | 3 P / 15 NP | 34 P / 36 NP |
| test_naturel | 9 P / 111 NP | — | — | 9 P / 111 NP |
| test_archive | — | 36 P / 8 NP | 4 P / 17 NP | 40 P / 25 NP |

- **Export** dans `data/annotated/` : train 396, validation 70,
  test_naturel 120, test_archive 65 articles. Relecture vérifiée avec
  `pandas.read_json(..., lines=True)`.

**Prochaines étapes**
- Décision de l'utilisateur sur l'article ORMVA.
- Baseline TF-IDF + régression logistique, avec scores par type de source
  et par site.

### 2026-12-19 — Module 2 : article ORMVA, articles du cron et baselines

**Ce qui a été fait**
- **ORMVA de la Moulouya** : passé en non pertinent (règle 12) par décision
  de l'utilisateur, noté dans la justification ; l'ancienne étiquette est
  dans `annotations_precedentes`. Export relancé (test_archive : 39
  pertinents, 26 non pertinents).
- **Vérification des « 601 nouveaux articles »** : ce chiffre compte tous
  les articles sans split, pas seulement les nouveaux.
  - 320 ont été collectés le 17/12, avant les splits : 251 rss gardés mais
    non tirés (les splits ne prennent que 220 rss), 50 rss écartés ou en
    échec, et 19 articles d'archive écartés ou en échec.
  - 281 seulement sont nouveaux : une seule collecte, le 18/12 à 19 h
    (Le360 52, TelQuel 35, LesEco 35, Yabiladi 29, SNRTnews 27, La Vie Éco
    24, Challenge 16, 10 chacun pour Médias24, Hespress, MAP Express, MAP
    Régional et Aujourd'hui le Maroc, Agrimaroc 6, MAP Économie 4, MAP
    Général 3). 244 gardés, 31 écartés, 6 échecs. Publication : 261 le
    18/12, 20 le 17/12.
  - **Pourquoi 281 d'un coup** : les flux donnent leurs derniers articles
    (jusqu'à 100 pour Le360). Les collectes du 17/12 étaient rapprochées
    (17 h, 18 h, 19 h) : presque tout était « déjà présent » (19 insérés
    pour 463 déjà vus à la dernière). Le 18/12, la collecte de 19 h est
    arrivée environ 24 h après la précédente : 275 insérés, 205 déjà vus.
    C'est le volume normal d'une journée, pas une anomalie.
  - **Collectes manquées** : l'ordinateur était éteint à 7 h le 18/12 et le
    19/12 (journal système). cron ne rattrape pas une tâche manquée. Avec
    une seule collecte par jour, les flux les plus longs (Le360 : 100
    articles) suffisent, mais un flux court très actif peut perdre des
    articles.
- **Baselines** (D27), résultats dans `reports/resultats_baseline.md` :

| jeu | modèle | précision | rappel | F1 |
|---|---|---:|---:|---:|
| test_naturel (9 P / 120) | mots-clés | 0,31 | 1,00 | 0,47 |
| test_naturel | TF-IDF + LR | 0,57 | 0,89 | 0,70 |
| test_archive (39 P / 65) | mots-clés | 0,76 | 1,00 | 0,87 |
| test_archive | TF-IDF + LR | 0,90 | 0,90 | 0,90 |

  - C = 30, seuil 0,3 (F1 validation 0,93). Tous les C donnent entre 0,90
    et 0,93 sur la validation : la différence n'est pas significative sur
    70 articles.
  - **Apport sur les mots-clés** : sur le flux réel, les faux positifs
    passent de 20 à 6 pour 1 pertinent manqué. La règle trouve tous les
    pertinents (rappel 1,00), mais un article sur trois qu'elle retient
    l'est vraiment.
  - **Mots influents** : côté pertinent, des mots du sujet (eau, agricole,
    hydrique, sécheresse, cheptel, campagne agricole, eau potable, m3) ;
    côté non pertinent, surtout des pays étrangers (Tunisie, Algérie,
    Espagne, Europe), ce qui correspond à la règle 1, et des mots généraux
    (santé, numérique, administration). Aucun nom de site dans les 20
    premiers.
  - **Style des sites** : quelques mots liés aux sites ont un poids faible
    mais réel : `map` 1,00, `assabah` 0,64 et `quotidien` 0,56 (revues de
    presse de Le360), `agrimaroc` 0,60, `hespress` 0,46. Les 20 premiers
    ont un poids de plus de 2,1.
  - **Erreurs** : faux positifs sur des sujets proches (hydrogène, déchets,
    port, Tunisie et barrage de la Renaissance : règle 1, nomination ORMVA :
    règle 12) ; faux négatifs surtout sur des **inondations au Maroc**
    (Safi, aéroport d'Oujda, Casablanca) et la neige à Oujda. Le mot
    « inondation » apparaît aussi dans les inondations à l'étranger, non
    pertinentes : le modèle ne sait pas séparer les deux avec si peu
    d'exemples.

**Prochaines étapes**
- Décider s'il faut retirer les noms de médias et les formules de reprise
  du texte avant l'entraînement.
- CamemBERT sur Colab, comparé à cette baseline sur les mêmes jeux.
- Faire tourner la collecte même quand l'ordinateur est éteint à 7 h
  (anacron, ou un horaire où il est allumé).

### 2026-12-19 — Module 2 : fuite de source, timer systemd, préparation de CamemBERT

**Ce qui a été fait**
- **Règles du module 1, version 4** (D28) : noms de médias et formules de
  reprise retirés de `texte_propre` et `texte_normalise`. Sauvegarde de la
  collection avant retraitement (`sauvegarde_articles_v3`, 1 252 articles),
  puis `pretraiter.py --tout`.
  - 1 232 articles retraités : 1 142 gardés, 70 quasi-doublons, 10 non
    français, 7 trop courts, 3 doublons exacts. 231 `texte_propre` changent.
  - Seulement 4 changements de statut par rapport à la version 3 : 3 articles
    annotés deviennent trop courts (« 10 milliards de dirhams pour contrer
    les effets de la sécheresse… », « CAN 2025 : les supporters
    gabonais… », « Offre d'emploi : ARBOR… ») : leur texte n'était que le
    titre et le texte type de Hespress ou d'Agrimaroc. Une alerte météo de
    Le360 non annotée devient quasi-doublon.
  - Export : train 394 (195 P / 199 NP), validation 69 (34 / 35),
    test_naturel 120 (9 / 111), test_archive 65 (39 / 26).
- **Baseline avant / après** (même C = 30, même seuil 0,3, F1 validation 0,93) :

| jeu | modèle | règles v3 (P / R / F1) | règles v4 (P / R / F1) |
|---|---|---|---|
| test_naturel | mots-clés | 0,31 / 1,00 / 0,47 | 0,31 / 1,00 / 0,47 |
| test_naturel | TF-IDF + LR | 0,57 / 0,89 / 0,70 | 0,53 / 0,89 / 0,67 |
| test_archive | mots-clés | 0,76 / 1,00 / 0,87 | 0,76 / 1,00 / 0,87 |
| test_archive | TF-IDF + LR | 0,90 / 0,90 / 0,90 | 0,90 / 0,90 / 0,90 |

  - Seul changement : un faux positif de plus sur test_naturel
    (« Investissements touristiques : la SMIT… », probabilité 0,30, juste au
    seuil). Les scores tenaient donc au sujet, pas au nom des sites.
  - **Poids des mots liés aux sites** : agrimaroc, le360, hespress, telquel,
    medias24, snrtnews, leseco, yabiladi, map et assabah ont disparu.
    `quotidien` passe de 0,56 à 0,08. Restent `challenge` (−0,29, nom
    commun), `lire` (−0,27) et `vidéo` (−0,17). Les 20 mots les plus
    influents ne changent presque pas.
- **Collecte** (D29) : la tâche cron est remplacée par un timer systemd
  utilisateur (`Persistent=true`, 19 h chaque jour). Installé et actif ; la
  crontab est vide. Première exécution prévue le 19/12 à 19 h.
- **CamemBERT** (D30) : `notebooks/02_camembert_pertinence.ipynb`, prêt pour
  Colab, **pas encore exécuté**.
- **Évaluation commune** : `src/classification/evaluation.py`, utilisé par
  la baseline (rapport identique à avant), le notebook et
  `scripts/comparer_modeles.py`. La baseline écrit maintenant ses
  prédictions dans `data/predictions/`. Le script de comparaison a été testé
  sur de fausses prédictions CamemBERT.

**Prochaines étapes**
- Déposer `data/annotated/` sur Drive, exécuter le notebook sur Colab,
  rapatrier les prédictions, lancer `python scripts/comparer_modeles.py`.
- Vérifier la collecte de 19 h (`systemctl --user list-timers`).
- Supprimer `sauvegarde_articles_v3` une fois la version 4 validée.
- Éventuellement nettoyer les marqueurs de rubrique dans les titres.

### 2026-12-19 — Module 2 : titres nettoyés (titre_propre)

**Ce qui a été fait**
- Version 4 validée par l'utilisateur ; `sauvegarde_articles_v3` est gardée
  pour l'instant.
- **Règles du module 1, version 5** (D31) : nouveau champ `titre_propre`.
  29 titres changent sur 1 232, sans retrait à tort repéré (relecture des 29) :
  « Revue du web. » (Le360, 5), « [Tribune] » et « [Exclusif] » (TelQuel, 7),
  « (Bulletin d'alerte) » (MAP et SNRTnews, 4), « [Vidéo] » (Challenge, 3),
  « (VIDEO) » et « (Edito) » (LesEco, 4), « Interview360. » (1), noms de médias
  (SNRTnews, AgriMaroc, 5).
- `pretraiter.py --tout` : aucun statut, aucun `texte_propre` ni
  `texte_normalise` ne change ; seul `titre_propre` est ajouté. 13 titres
  d'articles exportés changent (7 train, 3 validation, 3 test_naturel,
  0 test_archive).
- **Baseline avant / après** : scores identiques (même C = 30, seuil 0,3,
  F1 validation 0,93) ; test_naturel P 0,53, R 0,89, F1 0,67 ; test_archive
  0,90 / 0,90 / 0,90 ; mêmes erreurs. Seuls changent de très petits poids :
  `vidéo` passe de −0,17 à −0,13 et deux paires de mots échangent leur rang
  dans le top 20.
  - Poids des marqueurs : `web`, `interview360`, `édito` absents ; `revue`
    0,15, `tribune` 0,09, `exclusif` −0,18 restent, faibles, car ces mots
    existent aussi dans les textes.
  - `bulletin alerte` (0,89) vient du texte des alertes météo (« un bulletin
    d'alerte de la DGM ») : c'est du contenu, pas une marque de site.
  - Conclusion : les marqueurs de titre ne portaient presque rien dans la
    baseline (13 articles concernés), mais le nettoyage compte davantage
    pour CamemBERT, qui lit le titre en entier.

**Prochaines étapes**
- Déposer le nouvel export `data/annotated/` sur Drive (le champ s'appelle
  maintenant `titre_propre`), puis lancer le notebook CamemBERT.

### 2026-12-22 — Module 2 : diagnostic de CamemBERT v1, test_naturel_2, notebook v2

**Ce qui a été fait**
- **Résultats de CamemBERT v1** (Colab, par l'utilisateur) : F1 0,63 ± 0,05
  sur test_naturel et 0,91 ± 0,04 sur test_archive (baseline : 0,67 et
  0,90). Modèle retenu : graine 44, époque 1, perte 0,68 : sous-entraîné
  (diagnostic et cause dans D33).
- **Collecte** : le timer systemd fonctionne (dernière collecte le 22/12 à
  19 h).
- **test_naturel_2** (D32) : 250 articles tirés parmi 1 161 candidats,
  annotés à l'aveugle selon le guide 1.3 : **21 pertinents, 229 non
  pertinents** (8,4 %, contre 7,5 % dans test_naturel). Les pertinents :
  agriculture (exportations de tomates, haricot vert, céréales et pluies,
  taille du pommier, olivier, Cosumar, pomme de terre et oignon), cheptel
  (bétail importé, ovins pour l'Aïd), eau (barrage Aïn Ksob, bassin du Sebou,
  prêts allemands pour l'eau et le climat, eaux partagées avec l'Algérie),
  climat (alerte pluie et neige, pluies à Tanger, nomadisme et sécheresse),
  cannabis licite (règle 13).
  - Cas limites tranchés et notés dans la justification : maîtrise des prix
    par la suspension des exportations agricoles (P, règle 4), maisons de la
    médina de Fès fragilisées par la pluie (NP, le sujet est le bâti), eaux
    partagées avec l'Algérie (P, coopération sur l'eau), cannabis à usage
    seulement médical (NP, règle 13).
  - Export relancé : test_naturel_2.jsonl (250 articles).
- **Baseline** relancée (même C = 30, seuil 0,3) :

| jeu | modèle | précision | rappel | F1 |
|---|---|---:|---:|---:|
| test_naturel (9 P / 120) | TF-IDF + LR | 0,53 | 0,89 | 0,67 |
| test_naturel_2 (21 P / 250) | mots-clés | 0,35 | 1,00 | 0,52 |
| test_naturel_2 | TF-IDF + LR | 0,50 | 0,90 | 0,64 |
| test_naturel_reunis (30 P / 370) | mots-clés | 0,34 | 1,00 | 0,50 |
| test_naturel_reunis | TF-IDF + LR | 0,51 | 0,90 | 0,65 |
| test_archive (39 P / 65) | TF-IDF + LR | 0,90 | 0,90 | 0,90 |

  - Le nouveau jeu confirme le niveau de test_naturel. Faux positifs
    surtout sur l'inflation (le mot « prix » et les produits alimentaires,
    règle 4), le tourisme, les transports et un faux positif sur la pêche ;
    faux négatifs : la taille du pommier et les eaux partagées avec
    l'Algérie.
- **Notebook CamemBERT v2** (D33), non exécuté : arrêt anticipé, choix sur la
  perte de validation, évaluation sur les quatre jeux, ancien clone supprimé
  avant le `git clone`, sorties dans des dossiers `v2`. Les cellules sans
  GPU (données, réunion, tableaux, sauvegarde) ont été testées en local avec
  un faux entraînement.
- **`scripts/comparer_modeles.py`** : compare la baseline, CamemBERT v1
  (`data/predictions/`) et v2 (`data/predictions/v2/`) ; une version absente
  est signalée, et la v1 n'a pas de prédictions sur test_naturel_2. Testé
  sur de fausses prédictions.

**Prochaines étapes**
- Pousser le code (le notebook clone le dépôt), déposer le nouvel export sur
  Drive, lancer le notebook v2 sur Colab.
- Copier les prédictions v1 et v2 de Drive dans `data/predictions/`, puis
  lancer `python scripts/comparer_modeles.py`.


### 2026-12-22 — Module 2 : comparaison des trois modèles, classement du flux, adoption de CamemBERT v2

**Ce qui a été fait**
- **CamemBERT v2** entraîné sur Colab par l'utilisateur. Graine 43 retenue
  (perte de validation 0,124, époque 7 sur 10, seuil 0,5). Les graines 42 et
  44 se sont arrêtées tôt (7 et 8 époques).
- **Comparaison** (`reports/comparaison_modeles.md`). Les prédictions de la
  baseline, absentes de `data/predictions/`, ont été recréées par
  `entrainer_baseline.py` (rapport identique).

| jeu | baseline | v1 (moyenne) | v2 (moyenne) | v2 graine 43 |
|---|---:|---:|---:|---:|
| test_naturel (9 P / 120) | 0,67 | 0,63 ± 0,05 | 0,73 ± 0,20 | 0,89 |
| test_naturel_2 (21 P / 250) | 0,64 | – | 0,76 ± 0,12 | 0,89 |
| test_naturel_reunis (30 P / 370) | 0,65 | – | 0,75 ± 0,13 | 0,89 |
| test_archive (39 P / 65) | 0,90 | 0,91 ± 0,04 | 0,92 ± 0,04 | 0,96 |

  - **Règle fixée avant** (F1 moyen supérieur à la baseline de plus d'un
    écart-type) : **non respectée**, 0,75 ± 0,13 contre 0,65. Le modèle
    retenu sur la validation (graine 43) obtient 0,89 : on le confirme sur
    des articles nouveaux avant de l'adopter (D34).
  - Sur la réunion, la graine 43 fait 5 faux positifs et 2 faux négatifs
    (baseline : 26 et 3). Sur les divergences entre la baseline et la v2,
    CamemBERT v2 a raison 33 fois sur 39 (tous tests confondus). La baseline
    garde l'avantage sur quelques sujets : biodiversité (faucon relâché),
    financement des télécoms, Aïd Al-Adha, cannabis licite.
- **Modèle en local** : copié par l'utilisateur dans `models/`, puis rangé
  dans `models/camembert-pertinence-v2/` (non versionné, `.gitignore`).
  `torch` 2.14 (CPU) et `transformers` 5.20 installés dans le `.venv` et
  ajoutés à `requirements.txt`.
- **`scripts/classer_flux.py`** : 911 articles du flux classés (environ
  20 min sur CPU). Pertinents : **85 pour CamemBERT, 130 pour la baseline**,
  81 en commun, 53 désaccords. Une seconde exécution ne trouve aucun article
  à classer. Le script n'est pas encore dans le timer.
- **Confirmation** (D34) : 53 désaccords annotés à l'aveugle, 4 pertinents.
  **CamemBERT a raison 47 fois, la baseline 6 fois** : CamemBERT v2 est
  adopté.
  - Dans 46 cas, la baseline disait pertinent à tort : inflation, pouvoir
    d'achat et carburants, tourisme, trafic aérien, CO2 des véhicules,
    commande publique.
  - Erreurs de CamemBERT : 3 faux positifs (faucon relâché, formation aux
    droits environnementaux, pêche du poulpe : règles 6 et 14) et 3 faux
    négatifs (alerte neige et fortes pluies à 0,47, juste sous le seuil ;
    deux débats politiques avec un paragraphe sur l'agriculture ou le
    cheptel).
  - Cas limites notés dans la justification : forte houle avec alerte de la
    DGM (P, règle 3), mer agitée sans alerte (NP), agences commerciales
    d'un distributeur d'eau (NP), importations de viandes dans un discours
    sur le pouvoir d'achat (NP), formation aux droits environnementaux (NP).
- **Flux classé par CamemBERT, par source** (pertinents / articles) :
  Agrimaroc 17/17, Le360 16/198, LesEco 9/112, La Vie Eco 8/63, TelQuel
  8/121, Yabiladi 7/85, Medias24 5/38, MAP Express 4/36, Hespress FR 3/41,
  SNRTnews 3/100, MAP Général 2/6, Aujourd'hui le Maroc 1/24, Challenge 1/45,
  MAP Régional 1/21, MAP Economie 0/4.
- **20 titres classés pertinents, tirés au hasard** : la plupart sont
  justes (alertes neige, barrages, bassin du Sebou, avocat, huile d'olive,
  agrumes, tourteaux). Environ 6 sur 20 semblent hors thème à la lecture du
  titre : biodiversité (plan de financement, faucon, gazelle), pêche
  maritime (poulpe), eau à l'étranger (Cameroun, Mauritanie). C'est le même
  défaut que dans les désaccords : règles 1, 6 et 14 encore mal apprises
  (estimation sur les titres, pas une annotation).

**Prochaines étapes**
- Décider s'il faut ajouter `classer_flux.py` au timer après la collecte.
- Pistes pour les faux positifs (biodiversité, pêche, étranger) : quelques
  exemples de plus dans train, pris parmi les articles déjà annotés.

### 2026-12-22 — Module 2 terminé (classement quotidien, précision réelle) et module 3 (guide, essai)

**Ce qui a été fait**
- **Module 2 validé** par l'utilisateur, CamemBERT v2 adopté.
- **Classement quotidien** (D35) : option `--camembert-seul` ajoutée à
  `classer_flux.py` ; `installer_collecte_systemd.sh` ajoute le classement
  après le prétraitement, et le service est réinstallé. Testé : les trois
  cas (tout réussit, le classement échoue, la collecte échoue) donnent le bon
  statut et le bon journal ; `systemd-analyze verify` ne signale rien ; le
  classement seul, hors terminal, écrit une ligne par lot. Premier passage
  réel : 23/12 à 19 h.
- **Précision réelle de CamemBERT sur le flux** : 85 articles classés
  pertinents, dont 81 annotés à l'aveugle aujourd'hui (les 4 autres
  l'étaient déjà par la confirmation de D34). **70 vrais positifs, 15 faux
  positifs : précision 0,82**, proche de celle des jeux de test (0,85 sur la
  réunion).
  - Types d'erreurs : énergie et biodiversité (règle 6) 9 ; pêche maritime
    (règle 14) 3 ; étranger (règle 1) 2 (choléra au Cameroun, poisson en
    Mauritanie) ; aménagement d'une corniche 1 (proba 0,53).
  - Les 15 erreurs ne font qu'une dizaine de sujets : la même dépêche est
    reprise par plusieurs sites (raccordement éolien de l'ONEE 3 fois, faucon
    relâché 2 fois, gazelles de Sidi Ifni 2 fois).
  - Piste : 7 faux positifs sur 15 viennent d'organismes dont le nom contient
    « Eau(x) » (ANEF, Agence nationale des **Eaux** et Forêts ; ONEE, Office
    national de l'électricité et de l'**eau** potable). Le modèle semble
    réagir au mot plutôt qu'au sujet.
  - Les 15 faux positifs sont marqués `negatif_difficile`.
  - Par source (vrais / classés) : Agrimaroc 17/17, Le360 11/16, LesEco 8/9,
    TelQuel 8/8, La Vie Eco 7/8, Yabiladi 4/7, Medias24 3/5, MAP Express 2/4,
    Hespress FR 3/3, SNRTnews 3/3, MAP Général 2/2, Challenge 1/1,
    Aujourd'hui le Maroc 1/1, MAP Régional 0/1.
  - Cas limites tranchés dans la justification : tribune d'Acwa avec un
    paragraphe sur le dessalement (P, règle 5), financement d'ARMA pour sa
    filiale de traitement de l'eau (P), relevés de pluie des dernières 24 h
    (P, règle 3), Conseil des ministres avec un paragraphe sur le cheptel et
    la campagne (P).
- **Module 3** (D36) : guide `docs/guide_types_evenement.md` (version 1.0)
  et essai sur 50 articles pertinents du train.

| catégorie | articles | dont hésitants |
|---|---:|---:|
| production_agricole | 13 | 8 |
| politiques_aides | 12 | 6 |
| secheresse_ressources | 10 | 0 |
| infrastructures_eau | 9 | 3 |
| marches_prix | 5 | 1 |
| meteo_inondations | 1 | 0 |
| autre | 0 | 0 |

  - 18 articles hésitants sur 50. `politiques_aides` est en jeu dans 12
    hésitations : une politique peut porter sur n'importe quel thème
    (mesures pour la campagne, subvention au cheptel, plan de l'ONEE, prêt de
    la BEI). Viennent ensuite `production_agricole` contre
    `secheresse_ressources` (3 : effet de la sécheresse sur la campagne).
  - Contradiction trouvée dans le guide : un prêt pour un ouvrage d'eau
    potable relève de la règle C (`infrastructures_eau`) et de la règle H
    (`politiques_aides`).
  - `autre` : 0 %. Un seul cas mal décrit par les catégories : l'impact
    social de la sécheresse sur des coopératives de femmes.
  - `meteo_inondations` : 1 seul article sur 50 dans le train, alors que les
    alertes et épisodes météo sont nombreux dans le flux (11 des 70 vrais
    positifs vérifiés). L'échantillon du train ne représente pas le flux.

**Prochaines étapes**
- Décider des modifications des catégories (propositions faites à
  l'utilisateur), passer le guide en version 1.1, puis annoter davantage.
- Suivre le premier classement automatique (23/12 à 19 h, `cron.log`).

### 2026-12-23 — Modules 3 à 6, MySQL, dashboard, chaîne quotidienne et rapport

**Étape 1 : module 3, type d'événement**
- Guide 1.1 (D37). Les 322 articles pertinents restants sont annotés à
  l'aveugle, et les 50 de l'essai relus avec le guide 1.1 (5 changent de
  catégorie). 372 articles : production_agricole 123, secheresse_ressources
  70, infrastructures_eau 53, marches_prix 46, politiques_aides 44,
  meteo_inondations 35, autre 1. 85 étaient hésitants.
- `split_m3` : train 232, validation 45, test 95 ; 314 événements, dont 20
  avec plusieurs articles. L'export de validation a 44 articles, car un
  article n'est pas au statut `pretraite`.
- Comparaison (`reports/resultats_types.md`) :

| modèle | F1 macro validation | F1 macro test | exactitude test |
|---|---:|---:|---:|
| catégorie majoritaire | 0,05 | 0,09 | 0,37 |
| **TF-IDF + régression logistique** | 0,92 | **0,75** | 0,73 |
| zero-shot NLI | 0,49 | 0,45 | 0,47 |

- Intervalle à 95 % de l'exactitude sur le test : 0,63 à 0,81. La validation
  (44 articles) était trop optimiste.
- Points faibles : `politiques_aides` (précision 0,42 : 9 articles de
  production agricole y sont rangés à tort) et `secheresse_ressources` (rappel
  0,47 : 6 articles partent vers `infrastructures_eau`).
- Aucun article à prédire pour l'instant : tous les articles pertinents sont
  annotés. Le modèle servira aux nouveaux articles du flux.


**Étape 2 : module 4, entités**
- Guide `docs/guide_entites_faits.md`. 60 articles annotés avant de lancer un
  modèle (titre + 3 500 premiers caractères) : 20 pour les réglages, 40 pour le
  test. Règles et dictionnaires figés avant le test, lancé une seule fois.
- Scores sur le test (318 noms annotés) :

| modèle | LIEU | BARRAGE | ORGANISME | CULTURE | ensemble |
|---|---:|---:|---:|---:|---:|
| spaCy seul (F1) | 0,68 | 0,00 | 0,46 | 0,00 | 0,49 |
| CamemBERT NER seul (F1) | 0,76 | 0,00 | 0,58 | 0,00 | 0,58 |
| CamemBERT NER + dictionnaires (F1) | 0,89 | 0,97 | 0,87 | 0,96 | **0,91** |

- `region_souss` : précision 1,00, rappel 0,83 (5 articles trouvés sur 6). Six
  cas positifs seulement : la mesure est fragile.
- **Biais à signaler** : le même annotateur (Claude Code) a lu les textes du
  test pour les annoter, puis écrit les dictionnaires. Scores sans doute un peu
  optimistes.

**Étape 3 : module 5, faits chiffrés**

| jeu | faits | mesure | précision | rappel | F1 |
|---|---:|---|---:|---:|---:|
| réglage (20 articles) | 92 | fait complet | 0,79 | 0,77 | 0,78 |
| test (40 articles) | 165 | noyau (indicateur, valeur, unité) | 0,89 | 0,81 | 0,85 |
| test (40 articles) | 165 | **fait complet** | **0,38** | **0,35** | **0,36** |

- Grosse chute entre réglage et test : les règles de sujet étaient trop
  ajustées aux 20 articles de réglage. Le chiffre est en général juste, mais le
  sujet ne l'est que 6 fois sur 10 (date 0,89, lieu 0,92).
- Erreurs types : mot générique au lieu du vrai sujet (« budget » au lieu de
  « irrigation ») ; décalage dans les listes (« X à 63,5 %, Y à 85,6 % ») ;
  tableaux par barrage non lus ; eau dessalée prise pour l'eau d'un barrage.
- Aucune correction après le test : il faudrait un nouveau jeu pour la mesurer.

**Entités et faits sur tous les articles pertinents**
- `scripts/extraire_entites_faits.py` lit le texte complet des 371 articles
  pertinents prétraités : 4 020 entités, 2 139 faits, 51 articles sur
  Souss-Massa, 0 erreur.
- À la relecture, quelques faits absurdes : une dotation par habitant prise
  pour le volume d'un barrage ; 569 milliards de m³, erreur d'écriture déjà
  présente dans l'article. La phrase source permet de les voir.


**Étape 4 : module 6, thèmes** (`reports/comparaison_themes.md`)

| méthode | thèmes (3 graines) | cohérence NPMI | stabilité |
|---|---|---|---:|
| LDA | 8 / 8 / 8 | 0,213 / 0,159 / 0,202 | 0,39 |
| BERTopic | 14 / 11 / 14 | 0,287 / 0,289 / 0,288 | 0,68 |

- Premier essai de BERTopic inutilisable : 2 thèmes, et accents supprimés
  (langue par défaut : anglais). Quatre réglages essayés ensuite, comme pour LDA.
- 14 thèmes nommés ; deux portent le même nom (« Remplissage des barrages »)
  et sont réunis dans le dashboard. Évolution par mois dans le dashboard.
- L'archive a été choisie surtout par mots-clés : cette évolution ne reflète
  pas toute l'actualité.

**Étapes 5 à 7 : MySQL, dashboard, automatisation** (D42)
- **MySQL** : transfert lancé plusieurs fois de suite, mêmes nombres, aucun
  doublon ; il marche aussi après un redémarrage du conteneur (il a fallu
  ajouter le paquet `cryptography`).
- **Dashboard** : `streamlit run dashboard/app.py`. Six pages ouvertes dans un
  navigateur avec les vraies données, puis testées avec chaque choix de la
  barre latérale (tous, flux, archive) : aucune erreur. Filtres de recherche
  testés.
- **Chaîne, cas d'échec** (programmes simulés) : quand une étape d'analyse
  échoue, les autres tournent et le statut reste 0 ; quand la collecte échoue,
  le statut est 1 et l'analyse tourne quand même.
- **Chaîne réelle** lancée par le service le 23/12 à 17 h 52, terminée à
  18 h 10 : 235 nouveaux articles classés, 20 pertinents, 105 faits. MySQL passe
  à 391 articles.
- **À surveiller** : sur ces 20 articles, la probabilité de la catégorie est
  basse (0,18 à 0,29), et la pollution d'un oued est rangée dans la météo. Trois
  articles au moins parlent de pêche ou d'aquaculture en mer, hors du guide de
  pertinence selon la règle 14 : erreurs probables, non corrigées.


**Étape 8 : rapport** : `reports/rapport.md`.

**À faire** : lancer `notebooks/03_camembert_types.ipynb` sur Colab ; relire un
échantillon de types, d'entités et de faits (aucune relecture humaine pour ces
modules) ; améliorer le sujet des faits, avec un nouveau jeu de test.

### 2026-12-23 — Faits fiables, CamemBERT pour les types, page de relecture

**Faits** (D43, `reports/resultats_faits_fiables.md`)
- Nouveau test annoté avant d'écrire les règles : 40 articles citant un barrage,
  un par événement, 159 faits fiables dans 18 articles. L'ancien test est devenu
  un jeu de réglage (60 articles, 59 faits).

| version | test | précision | rappel | F1 |
|---|---|---:|---:|---:|
| 1. tous les faits | ancien, 40 articles | 0,38 | 0,35 | 0,36 |
| 2. faits fiables | nouveau, 40 articles | 0,99 | 0,75 | 0,86 |

- Test lancé une seule fois : 121 faits trouvés, 120 justes. Seuil de 0,80
  dépassé, donc chiffres affichés.
- **Prudence** : la tâche est plus étroite que la première ; 85 des 121 faits
  viennent de quatre articles au même format (35 sur 36 justes ailleurs) ; le même
  annotateur a lu le test puis écrit les règles.
- L'erreur du test (capacité de M'dez prise pour un volume) n'est pas corrigée,
  pour ne pas régler les règles sur le test.

**Types** (D44, `reports/comparaison_types.md`)
- Fichiers de Colab complets ; le modèle copié redonne exactement les mêmes
  prédictions.
- F1 macro au test : CamemBERT 0,83 ± 0,04 (graine 43 : 0,80), TF-IDF 0,75.
- Écart de TF-IDF (0,92 en validation, 0,75 au test) : réglage choisi sur ces 44
  articles, articles plus faciles, et moins de production agricole.
- Les probabilités basses annoncent souvent une erreur (AUC 0,72 au test) :
  exactitude de 0,73 sous le seuil, 0,87 au-dessus.
- 22 articles non annotés reclassés.

**Entités** (D46) : plus aucun sigle parmi les lieux. Sur l'ancien test, F1 de 0,91 ;
ce test ayant déjà été vu, cela montre seulement qu'il n'y a pas de régression.

**Base et dashboard**
- 393 articles réextraits, 0 erreur : 230 faits fiables dans 32 articles. MySQL
  transféré deux fois, mêmes nombres.
- Page « Barrages » à la place de « Faits chiffrés ». Six pages testées avec
  chaque choix d'origine, ainsi que le mode « phrases seules » : aucune erreur.
- Page de relecture testée dans un navigateur avec une collection d'essai,
  supprimée ensuite : l'échantillon réel n'est pas encore tiré.
- Premier passage automatique de la chaîne à 19 h : réussi (18 articles
  collectés, 2 pertinents), avant ces changements. Étapes d'analyse relancées
  après : aucune erreur, mais il n'y avait pas de nouvel article à traiter.

**À faire** : la relecture humaine (faite le 23/12, entrée suivante) ; vérifier le passage
de 19 h du 24/12, le premier avec CamemBERT pour les types.

### 2026-12-23 — Relecture humaine, vérification du rapport et du README

**Relecture par l'auteur** (D47)
- **Types** : 30 sur 30 relus, 29 validés (97 %, entre 83 et 99 % à 95 %). 27 sur
  28 pour les types annotés, 2 sur 2 pour CamemBERT.
- **Seul désaccord** : « Récession, sécheresse, psychose collective... le CMC
  dissèque », proposé en production agricole, corrigé en sécheresse et ressources.
  L'article est dans le test ; étiquette et scores inchangés. Pas d'erreur
  systématique visible avec un seul cas.
- **Entités** : 20 sur 20 validées (entre 84 et 100 % à 95 %).
- **Faits fiables** : 20 contrôlés à la main avec leur phrase source, 0 erreur
  (entre 84 et 100 % à 95 %).
- **Prudence** : les échantillons sont petits, et la relecture porte sur ce qui a été
  extrait : elle ne mesure ni les entités ni les faits oubliés.

**Rapport** : chiffres comparés aux fichiers de résultats et à la base.
- Corrigé : trois F1 du tableau des entités, restés à la valeur d'avant la correction
  des sigles (0,76, 0,58 et 0,89 deviennent 0,77, 0,59 et 0,90).
- Corrigé : les faits manqués ne viennent pas surtout de noms absents du
  dictionnaire (6 sur 39 seulement).
- Limites complétées : test des faits lu avant les règles, peu d'articles sur
  Souss-Massa (55 sur 393, 13 faits fiables).

**Chaîne quotidienne** : passage du 23/12 à 19 h réussi, sans « ÉCHEC ». Il a eu lieu
avant l'adoption de CamemBERT pour les types ; le prochain est le 24/12 à 19 h.

**README** testé sur un clone neuf (nouvel environnement Python, base et MySQL
d'essai, supprimés ensuite) : mêmes nombres qu'ici après restauration (393 articles,
4 196 entités, 230 faits fiables). Les étapes d'analyse y ont classé 3 articles avec
CamemBERT. Ajouté : `torch` en version CPU, sauvegarde et restauration, modèles à
télécharger avant la chaîne hors ligne (sinon « ÉCHEC » pour les entités et les
thèmes), commande de l'archive.
- Non testé : le timer systemd sur un autre ordinateur, et le téléchargement complet
  des modèles de Hugging Face (arrêté, connexion lente).

**À faire** : lire `cron.log` après le 24/12 à 19 h.
