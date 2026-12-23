"""
Articles traités à partir du module 3 : les articles PERTINENTS.

L'annotation est prioritaire : un article annoté est retenu selon son
étiquette ; un article non annoté est retenu si CamemBERT v2 l'a classé
pertinent (champ "prediction", scripts/classer_flux.py).
"""

FILTRE_PERTINENTS = {
    "statut": "pretraite",
    "$or": [
        {"annotation.etiquette": "pertinent"},
        {"annotation": {"$exists": False}, "prediction.camembert.classe": "pertinent"},
    ],
}


def type_article(doc: dict) -> str | None:
    """Catégorie de l'article : annotation si elle existe, sinon prédiction du module 3."""
    if doc.get("type_evenement"):
        return doc["type_evenement"]["categorie"]
    return (doc.get("prediction_type") or {}).get("categorie")
