"""
Classement du flux (module 2) : chaque nouvel article gardé reçoit la
prédiction de pertinence de CamemBERT v2 (modèle adopté, D34) et, sauf avec
--camembert-seul, celle de la baseline.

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
        baseline:  {classe, proba, seuil, version},   (absent avec --camembert-seul)
        camembert: {classe, proba, seuil, version},
        date
    }

Usage :
    python scripts/classer_flux.py                   # les deux modèles
    python scripts/classer_flux.py --camembert-seul  # collecte quotidienne (timer)
"""

import argparse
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


def charger_baseline() -> dict:
    """Charge la baseline et décrit sa version."""
    base = joblib.load(CHEMIN_BASELINE)  # {"modele", "seuil", "C", ...}
    base["version"] = f"tfidf_lr C={base['C']}"
    return base


def charger_camembert() -> dict:
    """Charge CamemBERT v2, son seuil et sa longueur maximale (parametres.json)."""
    params = json.loads((DOSSIER_CAMEMBERT / "parametres.json").read_text(encoding="utf-8"))
    tokenizer = AutoTokenizer.from_pretrained(DOSSIER_CAMEMBERT)
    modele = AutoModelForSequenceClassification.from_pretrained(DOSSIER_CAMEMBERT)
    modele.eval()  # pas de dropout : prédiction déterministe
    camembert = {"tokenizer": tokenizer, "modele": modele, "seuil": params["seuil"],
                 "longueur_max": params["longueur_max"],
                 "version": f"camembert-pertinence-v{params['version']} "
                            f"graine {params['graine']} époque {params['epoque_retenue']}"}
    return camembert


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
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--camembert-seul", action="store_true",
                        help="ne pas classer avec la baseline (collecte quotidienne)")
    args = parser.parse_args()

    collection = get_collection()
    champs = {"titre_propre": 1, "texte_propre": 1, "texte_normalise": 1}
    ids = [d["_id"] for d in collection.find(FILTRE, {"_id": 1})]
    print(f"{len(ids)} articles à classer")
    if not ids:
        return

    modeles = {"camembert": charger_camembert()}
    if not args.camembert_seul:
        modeles["baseline"] = charger_baseline()
    for nom, m in modeles.items():
        print(f"{nom} : {m['version']}, seuil {m['seuil']}")

    # Progression sur une seule ligne dans un terminal, une ligne par lot
    # dans un fichier journal (cron.log).
    fin = "\r" if sys.stdout.isatty() else "\n"
    compte = dict.fromkeys(modeles, 0)
    for debut in range(0, len(ids), TAILLE_LOT):
        articles = list(collection.find({"_id": {"$in": ids[debut:debut + TAILLE_LOT]}}, champs))
        probas = {"camembert": probas_camembert(modeles["camembert"], articles)}
        if "baseline" in modeles:
            probas["baseline"] = probas_baseline(modeles["baseline"], articles)
        date = datetime.now()
        for i, a in enumerate(articles):
            prediction = {"date": date}
            for nom, m in modeles.items():
                p = probas[nom][i]
                prediction[nom] = {"classe": classe(p, m["seuil"]), "proba": round(p, 4),
                                   "seuil": m["seuil"], "version": m["version"]}
                compte[nom] += prediction[nom]["classe"] == "pertinent"
            # $set sur le seul champ "prediction" : "annotation" reste intact.
            collection.update_one({"_id": a["_id"]}, {"$set": {"prediction": prediction}})
        fait = min(debut + TAILLE_LOT, len(ids))
        print(f"  {fait}/{len(ids)} articles classés", end=fin, flush=True)

    resume = ", ".join(f"{nom} {n}" for nom, n in compte.items())
    print(f"\n{len(ids)} articles classés. Pertinents : {resume}")


if __name__ == "__main__":
    main()
