"""
Module 6 : compare LDA et BERTopic sur les articles pertinents.

- nombre de thèmes de LDA : choisi parmi 6, 8, 10, 12 (meilleure cohérence) ;
  BERTopic : 4 réglages essayés de même (au moins 5 thèmes) ;
- cohérence NPMI des 10 premiers mots de chaque thème, calculée de la même
  façon pour les deux méthodes (de -1 à 1 ; plus haut = mots qui apparaissent
  vraiment ensemble) ;
- stabilité : chaque méthode est lancée avec 3 graines ; part de mots communs
  (Jaccard) entre thèmes appariés de deux lancements ;
- lisibilité : les listes de mots sont écrites dans le rapport pour être lues.

Sorties : models/themes/ (les deux modèles, graine 42) et
reports/comparaison_themes.md.

Usage :
    python scripts/comparer_themes.py
"""

import json
import sys
from datetime import date
from itertools import combinations
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.analysis.themes import MODELE_PHRASES, jetons, texte_bertopic  # noqa: E402
from src.collect.db import get_collection  # noqa: E402
from src.pipeline.selection import FILTRE_PERTINENTS  # noqa: E402

GRAINES = (42, 43, 44)
DOSSIER = RACINE / "models" / "themes"
CHEMIN_RAPPORT = RACINE / "reports" / "comparaison_themes.md"


def coherence(themes: list[list[str]], textes: list[list[str]]) -> float:
    """
    NPMI moyenne des paires de mots de chaque thème (présence dans un même
    article). Calcul direct : une matrice article x mot suffit ici.
    """
    vocab = sorted({m for t in themes for m in t})
    ensembles = [set(t) for t in textes]
    x = np.array([[m in e for m in vocab] for e in ensembles], dtype=float)
    p, pij, rang = x.mean(0), x.T @ x / len(x), {m: i for i, m in enumerate(vocab)}
    notes = []
    for t in themes:
        for a, b in combinations([rang[m] for m in t], 2):
            if pij[a, b] == 0:
                notes.append(-1.0)
            elif pij[a, b] < 1 and p[a] * p[b] > 0:
                notes.append(np.log(pij[a, b] / (p[a] * p[b])) / -np.log(pij[a, b]))
    return float(np.mean(notes))


def stabilite(lancements: list[list[list[str]]]) -> float:
    """Jaccard moyen entre chaque thème et son plus proche, pour chaque paire de graines."""
    notes = []
    for a, b in combinations(lancements, 2):
        for x, y in ((a, b), (b, a)):
            notes += [max(len(set(t) & set(u)) / len(set(t) | set(u)) for u in y) for t in x]
    return float(np.mean(notes))


def entrainer_lda(textes, k: int, graine: int):
    from gensim.corpora import Dictionary
    from gensim.models import LdaModel
    dico = Dictionary(textes)
    dico.filter_extremes(no_below=5, no_above=0.5)
    sacs = [dico.doc2bow(t) for t in textes]
    lda = LdaModel(sacs, id2word=dico, num_topics=k, passes=20, random_state=graine,
                   alpha="asymmetric", eta="auto",
                   eval_every=None)  # pas de calcul de perplexité (lent, inutile ici)
    return lda, [[m for m, _ in lda.show_topic(i, 10)] for i in range(k)], sacs


def entrainer_bertopic(textes, vecteurs, graine: int, taille: int, methode: str):
    from bertopic import BERTopic
    from hdbscan import HDBSCAN
    from sklearn.feature_extraction.text import CountVectorizer
    from umap import UMAP
    # Les vecteurs viennent du texte propre ; les mots qui décrivent chaque
    # thème viennent des lemmes, pour être lisibles et comparables à LDA.
    # language="multilingual" : sinon BERTopic supprime les lettres accentuées.
    modele = BERTopic(
        language="multilingual",
        umap_model=UMAP(n_neighbors=10, n_components=5, min_dist=0.0, metric="cosine", random_state=graine),
        hdbscan_model=HDBSCAN(min_cluster_size=taille, min_samples=3, cluster_selection_method=methode),
        vectorizer_model=CountVectorizer(token_pattern=r"\S+", min_df=2))
    numeros, _ = modele.fit_transform([" ".join(t) for t in textes], np.asarray(vecteurs))
    themes = [[m for m, _ in modele.get_topic(i)][:10] for i in sorted(set(numeros)) if i != -1]
    return modele, themes, numeros


def main() -> None:
    col = get_collection()
    articles = [a for a in col.find(FILTRE_PERTINENTS).sort("_id", 1) if a.get("texte_normalise")]
    textes = [jetons(a) for a in articles]
    r = ["# Comparaison des thèmes : LDA et BERTopic (module 6)", "",
         f"Généré par `scripts/comparer_themes.py` le {date.today():%d/%m/%Y}, sur {len(articles)} articles pertinents.", ""]

    # Les entraînements sont indépendants : ils tournent en parallèle.
    parallele = Parallel(n_jobs=3)
    tailles = (6, 8, 10, 12)
    modeles = parallele(delayed(entrainer_lda)(textes, n, 42) for n in tailles)
    essais = {n: coherence(m[1], textes) for n, m in zip(tailles, modeles)}
    k = max(essais, key=essais.get)
    r += ["Nombre de thèmes de LDA (cohérence, graine 42) : "
          + ", ".join(f"{n} thèmes {c:.3f}" for n, c in essais.items()) + f". Retenu : **{k}**.", ""]
    lda = dict(zip(GRAINES, parallele(delayed(entrainer_lda)(textes, k, g) for g in GRAINES)))

    from sentence_transformers import SentenceTransformer
    vecteurs = SentenceTransformer(MODELE_PHRASES, device="cpu").encode(
        [texte_bertopic(a) for a in articles], batch_size=16, normalize_embeddings=True)
    # Réglage de BERTopic : 4 essais, comme pour LDA. « leaf » donne des groupes
    # plus fins que « eom ». On demande au moins 5 thèmes : avec 2 ou 3, presque
    # tous les articles tombent dans le même groupe, ce qui n'apprend rien.
    reglages = [(taille, methode) for taille in (8, 12) for methode in ("eom", "leaf")]
    essais_bt = {x: entrainer_bertopic(textes, vecteurs, 42, *x)[1] for x in reglages}
    r += ["Réglages de BERTopic (graine 42) : " + ", ".join(
        f"groupes de {t} au moins, {m} : {len(l)} thèmes, cohérence {coherence(l, textes):.3f}"
        for (t, m), l in essais_bt.items()) + "."]
    possibles = [x for x in reglages if len(essais_bt[x]) >= 5] or reglages
    choix = max(possibles, key=lambda x: coherence(essais_bt[x], textes))
    r += [f"Retenu (meilleure cohérence, au moins 5 thèmes) : **groupes de {choix[0]}, {choix[1]}**.", ""]
    bt = {g: entrainer_bertopic(textes, vecteurs, g, *choix) for g in GRAINES}

    r += ["| méthode | thèmes (3 graines) | cohérence NPMI (3 graines) | stabilité (Jaccard) | articles sans thème |",
          "|---|---|---|---:|---|"]
    for nom, res in (("LDA", lda), ("BERTopic", bt)):
        listes = [res[g][1] for g in GRAINES]
        sans = "0" if nom == "LDA" else " / ".join(str(list(res[g][2]).count(-1)) for g in GRAINES)
        r.append(f"| {nom} | {' / '.join(str(len(l)) for l in listes)} | "
                 f"{' / '.join(f'{coherence(l, textes):.3f}' for l in listes)} | {stabilite(listes):.2f} | {sans} |")
    r.append("")

    # Mots et titres typiques de chaque thème (graine 42), pour juger et nommer.
    modele_lda, themes_lda, sacs = lda[42]
    poids = np.array([[p for _, p in modele_lda.get_document_topics(s, minimum_probability=0)] for s in sacs])
    r += ["## Thèmes de LDA (graine 42)", ""]
    for i, mots in enumerate(themes_lda):
        titres = [articles[j]["titre_propre"][:90] for j in np.argsort(-poids[:, i])[:4]]
        r += [f"**{i}** ({(poids.argmax(1) == i).sum()} articles) : {', '.join(mots)}", ""] + [f"- {t}" for t in titres] + [""]
    modele_bt, themes_bt, numeros = bt[42]
    r += ["## Thèmes de BERTopic (graine 42)", ""]
    for i, mots in enumerate(themes_bt):
        membres = [j for j, n in enumerate(numeros) if n == i]
        centre = vecteurs[membres].mean(0)
        titres = [articles[j]["titre_propre"][:90] for j in sorted(membres, key=lambda j: -vecteurs[j] @ centre)[:4]]
        r += [f"**{i}** ({len(membres)} articles) : {', '.join(mots)}", ""] + [f"- {t}" for t in titres] + [""]
    CHEMIN_RAPPORT.write_text("\n".join(r), encoding="utf-8")

    # Modèles gardés. Pour BERTopic, le centre de chaque thème suffit à classer
    # un nouvel article (thème le plus proche).
    DOSSIER.mkdir(parents=True, exist_ok=True)
    modele_lda.save(str(DOSSIER / "lda"))
    centres = np.array([vecteurs[[j for j, n in enumerate(numeros) if n == i]].mean(0) for i in range(len(themes_bt))])
    np.save(DOSSIER / "bertopic_centres.npy", centres / np.linalg.norm(centres, axis=1, keepdims=True))
    (DOSSIER / "themes.json").write_text(json.dumps(
        {"date": date.today().isoformat(), "lda": themes_lda, "bertopic": themes_bt},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(r))


if __name__ == "__main__":
    main()
