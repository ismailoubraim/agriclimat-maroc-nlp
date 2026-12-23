"""
Module 3 : donne une catégorie aux articles pertinents NON annotés (nouveaux
articles du flux), avec le modèle retenu par scripts/comparer_types.py
(config/modele_types.json : "camembert" ou "tfidf").

Champ écrit : prediction_type {categorie, proba, version, date}. Le champ
type_evenement (annotation) n'est jamais touché : il reste prioritaire.
Relançable : seuls les articles sans prédiction de cette version sont traités ;
changer de modèle reclasse donc tous les articles non annotés.

Usage :
    python scripts/classer_types.py
"""

import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.collect.db import get_collection  # noqa: E402
from src.pipeline.selection import FILTRE_PERTINENTS  # noqa: E402


def preparer(nom: str):
    """Renvoie (version, liste des catégories, fonction articles -> probabilités)."""
    if nom == "camembert":
        from src.classification.types_camembert import charger_camembert_types, probas_camembert_types
        cam = charger_camembert_types()
        return cam["version"], cam["classes"], lambda articles: probas_camembert_types(cam, articles)
    import joblib

    from src.classification.baseline import preparer_texte
    from src.preprocessing.normalisation import normaliser
    base = joblib.load(RACINE / "models" / "types_tfidf_lr.joblib")

    def probas(articles):  # même entrée qu'à l'entraînement : titre et texte lemmatisés
        titres = normaliser([a["titre_propre"] for a in articles])
        return base["modele"].predict_proba([preparer_texte(t, a["texte_normalise"]) for t, a in zip(titres, articles)])
    return base["version"], list(base["modele"].classes_), probas


def main() -> None:
    choix = json.loads((RACINE / "config" / "modele_types.json").read_text(encoding="utf-8"))["modele"]
    version, classes, probas = preparer(choix)
    col = get_collection()
    articles = list(col.find({"$and": [FILTRE_PERTINENTS, {
        "type_evenement": {"$exists": False}, "prediction_type.version": {"$ne": version}}]}))
    print(f"{len(articles)} articles pertinents non annotés à classer ({version})")
    if not articles:
        return
    compte = Counter()
    for a, p in zip(articles, probas(articles)):
        categorie = str(classes[int(p.argmax())])
        compte[categorie] += 1
        col.update_one({"_id": a["_id"]}, {"$set": {"prediction_type": {
            "categorie": categorie, "proba": round(float(p.max()), 4), "version": version, "date": datetime.now()}}})
    print(", ".join(f"{c} {n}" for c, n in compte.most_common()))


if __name__ == "__main__":
    main()
