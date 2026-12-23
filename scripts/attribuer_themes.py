"""
Module 6 : donne un thème à chaque article pertinent, avec le modèle retenu
par scripts/comparer_themes.py.

La méthode retenue, sa version et le nom de chaque thème (choisi après lecture
des mots et des titres typiques) sont dans config/themes.yaml. Le modèle est
fixe : un nouvel article est rattaché au thème le plus proche, sans réentraîner.

Champ écrit : theme {numero, nom, score, methode, version, date}. Le score est
la part du thème dans l'article (LDA) ou la ressemblance avec le centre du
thème (BERTopic, de 0 à 1).

Relançable : seuls les articles sans thème, ou avec une ancienne version, sont traités.

Usage :
    python scripts/attribuer_themes.py
"""

import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import yaml

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.analysis.themes import MODELE_PHRASES, jetons, texte_bertopic  # noqa: E402
from src.collect.db import get_collection  # noqa: E402
from src.pipeline.selection import FILTRE_PERTINENTS  # noqa: E402

DOSSIER = RACINE / "models" / "themes"


def scores_lda(articles: list[dict]) -> np.ndarray:
    from gensim.models import LdaModel
    lda = LdaModel.load(str(DOSSIER / "lda"))
    lignes = []
    for a in articles:
        lda.random_state = np.random.RandomState(42)  # même article, même résultat
        sac = lda.id2word.doc2bow(jetons(a))
        lignes.append([p for _, p in lda.get_document_topics(sac, minimum_probability=0)])
    return np.array(lignes)


def scores_bertopic(articles: list[dict]) -> np.ndarray:
    from sentence_transformers import SentenceTransformer
    vecteurs = SentenceTransformer(MODELE_PHRASES, device="cpu").encode(
        [texte_bertopic(a) for a in articles], batch_size=16, normalize_embeddings=True)
    return vecteurs @ np.load(DOSSIER / "bertopic_centres.npy").T


def main() -> None:
    config = yaml.safe_load((RACINE / "config" / "themes.yaml").read_text(encoding="utf-8"))
    methode, version, noms = config["methode"], config["version"], config["noms"]
    col = get_collection()
    articles = list(col.find({"$and": [FILTRE_PERTINENTS, {"theme.version": {"$ne": version}}]}))
    print(f"{len(articles)} articles à rattacher à un thème ({methode}, version {version})")
    if not articles:
        return
    scores = {"lda": scores_lda, "bertopic": scores_bertopic}[methode](articles)
    if scores.shape[1] != len(noms):
        sys.exit("config/themes.yaml ne correspond pas au modèle : relire reports/comparaison_themes.md")
    for a, ligne in zip(articles, scores):
        n = int(ligne.argmax())
        col.update_one({"_id": a["_id"]}, {"$set": {"theme": {
            "numero": n, "nom": noms[n], "score": round(float(ligne[n]), 3),
            "methode": methode, "version": version, "date": datetime.now()}}})
    for n, nom in noms.items():
        print(f"  {nom} : {(scores.argmax(1) == n).sum()}")


if __name__ == "__main__":
    main()
