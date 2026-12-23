"""
Module 3 : donne une catégorie aux articles pertinents NON annotés (nouveaux
articles du flux), avec le modèle retenu sur la validation par
scripts/entrainer_types.py.

Champ écrit : prediction_type {categorie, proba, version, date}. Le champ
type_evenement (annotation) n'est jamais touché : il reste prioritaire.
Relançable : seuls les articles sans prédiction de cette version sont traités.

Usage :
    python scripts/classer_types.py
"""

import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import joblib

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.classification.baseline import preparer_texte  # noqa: E402
from src.collect.db import get_collection  # noqa: E402
from src.pipeline.selection import FILTRE_PERTINENTS  # noqa: E402
from src.preprocessing.normalisation import normaliser  # noqa: E402

CHEMIN_MODELE = RACINE / "models" / "types_tfidf_lr.joblib"


def main() -> None:
    base = joblib.load(CHEMIN_MODELE)
    col = get_collection()
    articles = list(col.find({"$and": [FILTRE_PERTINENTS, {
        "type_evenement": {"$exists": False}, "prediction_type.version": {"$ne": base["version"]}}]}))
    print(f"{len(articles)} articles pertinents non annotés à classer ({base['version']})")
    if not articles:
        return
    # Même entrée qu'à l'entraînement : titre et texte lemmatisés.
    titres = normaliser([a["titre_propre"] for a in articles])
    textes = [preparer_texte(t, a["texte_normalise"]) for t, a in zip(titres, articles)]
    probas = base["modele"].predict_proba(textes)
    categories = base["modele"].classes_[probas.argmax(1)]
    for a, categorie, proba in zip(articles, categories, probas.max(1)):
        col.update_one({"_id": a["_id"]}, {"$set": {"prediction_type": {
            "categorie": str(categorie), "proba": round(float(proba), 4),
            "version": base["version"], "date": datetime.now()}}})
    print(", ".join(f"{c} {n}" for c, n in Counter(categories).most_common()))


if __name__ == "__main__":
    main()
