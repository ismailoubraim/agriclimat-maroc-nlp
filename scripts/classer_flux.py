"""
Classement du flux (module 2) : chaque nouvel article gardé reçoit la
prédiction des DEUX modèles de pertinence.

Articles traités : statut "pretraite", sans split (donc hors jeux
d'entraînement, de validation et de test) et pas encore classés (pas de champ
"prediction"). Le script peut donc être relancé : il ne traite que les nouveaux
articles. Les résultats sont enregistrés lot par lot : une interruption ne fait
perdre que le lot en cours.

Modèles :
- baseline TF-IDF + régression logistique (models/baseline_tfidf_lr.joblib),
  entrée titre_propre normalisé + texte_normalise, comme à l'entraînement ;
- CamemBERT v2 (models/camembert-pertinence-v2/), sur CPU, entrée
  titre_propre + texte_propre coupée à longueur_max jetons, comme dans le
  notebook ; seuil lu dans parametres.json.
type_source, source, requete et la date ne sont jamais donnés aux modèles (D8).

Champ écrit (le champ "annotation" n'est jamais touché) :
    prediction: {
        baseline:  {classe, proba, seuil, version},
        camembert: {classe, proba, seuil, version},
        date
    }

Usage :
    python scripts/classer_flux.py
"""

import json
import sys
from datetime import datetime
from pathlib import Path

import joblib
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.classification.baseline import preparer_texte  # noqa: E402
from src.collect.db import get_collection  # noqa: E402
from src.preprocessing.normalisation import normaliser  # noqa: E402

CHEMIN_BASELINE = RACINE / "models" / "baseline_tfidf_lr.joblib"
DOSSIER_CAMEMBERT = RACINE / "models" / "camembert-pertinence-v2"
TAILLE_LOT = 16  # articles par lot (CamemBERT sur CPU : petits lots)

# Articles à classer : gardés, hors jeux annotés, pas encore classés.
FILTRE = {"statut": "pretraite", "split": {"$exists": False},
          "prediction": {"$exists": False}}


def classe(proba: float, seuil: float) -> str:
    """Même règle que l'évaluation : pertinent si proba >= seuil."""
    return "pertinent" if proba >= seuil else "non_pertinent"


def charger_modeles():
    """Charge les deux modèles et décrit leur version."""
    base = joblib.load(CHEMIN_BASELINE)  # {"modele", "seuil", "C", ...}
    base["version"] = f"tfidf_lr C={base['C']}"

    params = json.loads((DOSSIER_CAMEMBERT / "parametres.json").read_text(encoding="utf-8"))
    tokenizer = AutoTokenizer.from_pretrained(DOSSIER_CAMEMBERT)
    modele = AutoModelForSequenceClassification.from_pretrained(DOSSIER_CAMEMBERT)
    modele.eval()  # pas de dropout : prédiction déterministe
    camembert = {"tokenizer": tokenizer, "modele": modele, "seuil": params["seuil"],
                 "longueur_max": params["longueur_max"],
                 "version": f"camembert-pertinence-v{params['version']} "
                            f"graine {params['graine']} époque {params['epoque_retenue']}"}
    return base, camembert


def probas_baseline(base: dict, articles: list[dict]) -> list[float]:
    """Probabilité « pertinent » de la baseline (même texte qu'à l'entraînement)."""
    titres = normaliser([a["titre_propre"] for a in articles])
    textes = [preparer_texte(t, a["texte_normalise"]) for a, t in zip(articles, titres)]
    return base["modele"].predict_proba(textes)[:, 1].tolist()


@torch.no_grad()
def probas_camembert(cam: dict, articles: list[dict]) -> list[float]:
    """Probabilité « pertinent » de CamemBERT (même entrée que le notebook)."""
    entree = cam["tokenizer"](
        [a["titre_propre"] for a in articles], [a["texte_propre"] for a in articles],
        truncation="only_second", max_length=cam["longueur_max"],
        padding=True, return_tensors="pt")
    logits = cam["modele"](**entree).logits
    return torch.softmax(logits, dim=-1)[:, 1].tolist()


def main() -> None:
    collection = get_collection()
    champs = {"titre_propre": 1, "texte_propre": 1, "texte_normalise": 1}
    ids = [d["_id"] for d in collection.find(FILTRE, {"_id": 1})]
    print(f"{len(ids)} articles à classer")
    if not ids:
        return

    base, cam = charger_modeles()
    print(f"baseline : {base['version']}, seuil {base['seuil']}")
    print(f"CamemBERT : {cam['version']}, seuil {cam['seuil']} (CPU)")

    compte = {"baseline": 0, "camembert": 0}
    for debut in range(0, len(ids), TAILLE_LOT):
        articles = list(collection.find({"_id": {"$in": ids[debut:debut + TAILLE_LOT]}}, champs))
        p_base = probas_baseline(base, articles)
        p_cam = probas_camembert(cam, articles)
        date = datetime.now()
        for a, pb, pc in zip(articles, p_base, p_cam):
            prediction = {
                "baseline": {"classe": classe(pb, base["seuil"]), "proba": round(pb, 4),
                             "seuil": base["seuil"], "version": base["version"]},
                "camembert": {"classe": classe(pc, cam["seuil"]), "proba": round(pc, 4),
                              "seuil": cam["seuil"], "version": cam["version"]},
                "date": date,
            }
            for m in compte:
                compte[m] += prediction[m]["classe"] == "pertinent"
            # $set sur le seul champ "prediction" : "annotation" reste intact.
            collection.update_one({"_id": a["_id"]}, {"$set": {"prediction": prediction}})
        fait = min(debut + TAILLE_LOT, len(ids))
        print(f"  {fait}/{len(ids)} articles classés", end="\r", flush=True)

    print(f"\n{len(ids)} articles classés. Pertinents : baseline {compte['baseline']}, "
          f"CamemBERT {compte['camembert']}")


if __name__ == "__main__":
    main()
