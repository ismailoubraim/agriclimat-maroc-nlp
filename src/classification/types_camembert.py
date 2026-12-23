"""
CamemBERT pour le type d'événement (module 3), entraîné sur Colab avec
notebooks/03_camembert_types.ipynb. Utilisé par scripts/comparer_types.py et
scripts/classer_types.py.
"""

import json

import numpy as np

from src.config import DOSSIER_MODELS

DOSSIER = DOSSIER_MODELS / "camembert-types"


def charger_camembert_types() -> dict:
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    params = json.loads((DOSSIER / "parametres.json").read_text(encoding="utf-8"))
    modele = AutoModelForSequenceClassification.from_pretrained(DOSSIER)
    modele.eval()  # pas de dropout : prédiction déterministe
    # L'ordre des catégories est écrit deux fois : il doit être le même.
    assert [modele.config.id2label[i] for i in range(len(params["classes"]))] == params["classes"]
    return {"modele": modele, "tokenizer": AutoTokenizer.from_pretrained(DOSSIER), "classes": params["classes"],
            "longueur_max": params["longueur_max"], "graine": params["graine"],
            "version": f"camembert-types graine {params['graine']} ({params['date']})"}


def probas_camembert_types(cam: dict, articles: list[dict], taille_lot: int = 8) -> np.ndarray:
    """Probabilité de chaque catégorie, avec la même entrée que le notebook."""
    import torch
    sorties = []
    for i in range(0, len(articles), taille_lot):
        lot = articles[i:i + taille_lot]
        entree = cam["tokenizer"]([a["titre_propre"] for a in lot], [a["texte_propre"] for a in lot],
                                  truncation="only_second", max_length=cam["longueur_max"], padding=True, return_tensors="pt")
        with torch.no_grad():
            sorties.append(torch.softmax(cam["modele"](**entree).logits, -1).numpy())
    return np.concatenate(sorties)
