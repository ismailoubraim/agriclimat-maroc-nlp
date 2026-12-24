# AgriClimat Maroc

AgriClimat Maroc collecte chaque jour la presse marocaine francophone, repère les articles
sur l'eau, le climat et l'agriculture, et en extrait des informations structurées,
présentées dans un tableau de bord. Il couvre tout le pays ; une page du tableau
de bord est consacrée à la région Souss-Massa.

![Vue générale du tableau de bord](docs/images/vue_generale.png)

<details>
<summary>Autre page : remplissage des barrages, extrait des articles</summary>

![Taux de remplissage d'un barrage, extrait des articles](docs/images/barrages.png)

</details>

## Pipeline

```mermaid
flowchart LR
    A[15 flux RSS<br>+ archive] --> B[Nettoyage<br>et doublons]
    B --> C[Pertinence<br>CamemBERT]
    C --> D[Type d'événement<br>CamemBERT]
    D --> E[Entités<br>CamemBERT NER<br>+ dictionnaires]
    E --> F[Faits chiffrés<br>règles]
    F --> G[Thèmes<br>BERTopic]
    G --> H[(MySQL)]
    H --> I[Dashboard<br>Streamlit]
```

Les articles et les annotations sont stockés dans MongoDB. Toute la chaîne tourne
seule chaque soir ; l'échec d'une étape d'analyse ne bloque pas la collecte.

## Résultats

Chaque modèle est comparé à une méthode de référence, sur des articles de test
jamais utilisés pour l'entraînement (sauf les thèmes, calculés sur tout le corpus).

| Tâche | Test | Référence | Modèle retenu |
|---|---|---|---|
| Pertinence (F1) | 370 articles, dont 30 pertinents | TF-IDF + régression logistique : 0,65 | CamemBERT : **0,75 ± 0,13** (modèle utilisé : 0,89) |
| Type d'événement, 6 classes (F1 macro) | 95 articles | TF-IDF + régression logistique : 0,75 ; zero-shot : 0,45 | CamemBERT : **0,83 ± 0,04** (modèle utilisé : 0,80) |
| Entités (F1) | 40 articles, 318 noms | spaCy : 0,49 ; CamemBERT NER seul : 0,58 | CamemBERT NER + dictionnaires : **0,91** |
| Faits sur les barrages | 40 articles, 159 faits | pas de référence comparable | Règles : précision **0,99**, rappel **0,75** |
| Thèmes (cohérence NPMI, 3 essais) | 371 articles | LDA : 0,213 / 0,159 / 0,202 | BERTopic : **0,287 / 0,289 / 0,288** |

« ± » : moyenne et écart-type sur 3 entraînements. Le modèle utilisé est celui choisi
sur la validation, sans regarder le test. Détails et analyse des erreurs :
[rapport du projet](reports/rapport.md).

## Technologies

- **NLP** : CamemBERT (Transformers, PyTorch), spaCy, scikit-learn, BERTopic, Gensim
- **Données** : MongoDB, MySQL (Docker), feedparser, trafilatura
- **Application** : Streamlit, Plotly
- **Automatisation** : timer systemd ; entraînement sur Google Colab (GPU)

## Installation rapide

Prérequis : Linux, Python ≥ 3.10, MongoDB et Docker.

```bash
git clone https://github.com/ismailoubraim/agriclimat-maroc-nlp.git
cd agriclimat-maroc-nlp
python3 -m venv .venv && source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt && pip install -e .
cp .env.example .env             # puis choisir MYSQL_PASSWORD

python scripts/collecter.py      # collecte des articles du jour
python scripts/pretraiter.py     # nettoyage et doublons
```

Ces commandes suffisent pour la collecte et le nettoyage. La suite (analyse et
tableau de bord) demande les modèles entraînés, qui ne sont pas dans le dépôt : le
[guide technique](docs/guide_technique.md) explique comment les entraîner, et
décrit chaque module et chaque commande.

## Limites principales

- **Annotation faite surtout par un modèle de langue** (Claude Code), avec peu de
  relecture humaine : des échantillons de 20 à 30 éléments par tâche. Les scores mesurent
  donc surtout l'accord avec ce modèle, pas avec un expert.
- **Petits jeux de test** : quelques articles suffisent à déplacer un score, et
  CamemBERT varie selon la graine aléatoire.
- **Faits sur les barrages** : le test a été lu avant d'écrire les règles, et 85 des
  121 faits trouvés viennent de quatre articles au même format. La précision de
  0,99 est probablement optimiste.
- **Peu d'articles sur Souss-Massa** (55 sur 393 au 23 décembre 2026) : des
  exemples, pas des tendances.
- **Presse francophone seulement.**

## Licence et données

Le code est sous [licence MIT](LICENSE). **Les articles appartiennent à leurs
éditeurs et ne sont pas fournis** : le dépôt ne contient ni leurs textes complets, ni
les jeux annotés, ni les modèles. Seuls des titres et de courts extraits sont
cités dans les rapports. La collecte respecte `robots.txt`.
