"""
Compare les prédictions de CamemBERT et de la baseline TF-IDF + LR (module 2).

Entrées (fichiers JSON Lines, une ligne par article) :
- data/annotated/{test_naturel,test_archive}.jsonl : la vérité (étiquette,
  titre_propre, type_source, source) ;
- data/predictions/baseline_<jeu>.jsonl : écrits par scripts/entrainer_baseline.py ;
- data/predictions/camembert_<jeu>.jsonl et camembert_meta.json : écrits par
  le notebook notebooks/02_camembert_pertinence.ipynb sur Google Drive, à
  copier ici (une ligne par article ET par graine).

Sortie : reports/comparaison_modeles.md
1. tableau des scores : baseline, CamemBERT (moyenne ± écart-type sur les
   graines) et CamemBERT (meilleure graine, choisie sur la validation) ;
2. scores par type de source et par site des deux modèles (D25) ;
3. articles où les deux modèles divergent, et lequel a raison.

Les scores sont calculés avec les mêmes fonctions que la baseline
(src/classification/evaluation.py).

Usage :
    python scripts/comparer_modeles.py
"""

import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.classification.evaluation import ligne_scores, par_groupe, scores  # noqa: E402

DOSSIER_ANNOTE = RACINE / "data" / "annotated"
DOSSIER_PREDICTIONS = RACINE / "data" / "predictions"
CHEMIN_RAPPORT = RACINE / "reports" / "comparaison_modeles.md"
TESTS = ("test_naturel", "test_archive")


def lire_jsonl(chemin: Path) -> list[dict]:
    if not chemin.exists():
        sys.exit(f"Fichier manquant : {chemin}")
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(ligne) for ligne in f if ligne.strip()]


def charger_jeu(split: str):
    """Articles du jeu, avec les prédictions des deux modèles."""
    articles = lire_jsonl(DOSSIER_ANNOTE / f"{split}.jsonl")
    for a in articles:
        a["y"] = int(a["etiquette"] == "pertinent")

    baseline = {p["id"]: p for p in lire_jsonl(DOSSIER_PREDICTIONS / f"baseline_{split}.jsonl")}
    camembert = defaultdict(dict)  # graine -> id -> prédiction
    for p in lire_jsonl(DOSSIER_PREDICTIONS / f"camembert_{split}.jsonl"):
        camembert[p["graine"]][p["id"]] = p

    # Les deux modèles doivent avoir prédit exactement les mêmes articles
    # (même export) : sinon la comparaison n'aurait pas de sens.
    ids = {a["id"] for a in articles}
    for nom, preds in [("baseline", baseline)] + [(f"graine {g}", d) for g, d in camembert.items()]:
        if set(preds) != ids:
            sys.exit(f"{split} : les prédictions {nom} ne portent pas sur les mêmes articles "
                     "que data/annotated/ (relancer l'export, la baseline ou le notebook).")
    return articles, baseline, camembert


def moy_et(valeurs) -> str:
    """Moyenne ± écart-type (de l'échantillon) sur les graines."""
    if len(valeurs) < 2:
        return f"{valeurs[0]:.2f}"
    return f"{np.mean(valeurs):.2f} ± {np.std(valeurs, ddof=1):.2f}"


def main():
    meta = json.loads((DOSSIER_PREDICTIONS / "camembert_meta.json").read_text(encoding="utf-8"))
    meilleure = meta["meilleure_graine"]
    graines = sorted(int(g) for g in meta["graines"])
    r = ["# Comparaison CamemBERT / baseline TF-IDF + LR (module 2)", "",
         f"Généré le {date.today():%d/%m/%Y} par `scripts/comparer_modeles.py`. "
         f"CamemBERT : graines {graines}, meilleure graine (sur la validation) : {meilleure}. "
         "Seuils de décision choisis sur la validation pour les deux modèles.", "",
         "## 1. Scores", "",
         "| jeu | modèle | précision | rappel | F1 |", "|---|---|---:|---:|---:|"]
    jeux = {}
    for split in TESTS:
        articles, baseline, camembert = charger_jeu(split)
        jeux[split] = (articles, baseline, camembert)
        y = [a["y"] for a in articles]
        s_b = scores(y, [baseline[a["id"]]["pred"] for a in articles])
        s_g = {g: scores(y, [camembert[g][a["id"]]["pred"] for a in articles]) for g in camembert}
        m = ("precision", "rappel", "f1")
        r.append(f"| {split} | baseline | " + " | ".join(f"{s_b[k]:.2f}" for k in m) + " |")
        r.append(f"| {split} | CamemBERT (moyenne ± écart-type) | "
                 + " | ".join(moy_et([s[k] for s in s_g.values()]) for k in m) + " |")
        r.append(f"| {split} | CamemBERT (graine {meilleure}) | "
                 + " | ".join(f"{s_g[meilleure][k]:.2f}" for k in m) + " |")

    r += ["", "## 2. Par type de source et par site (D25)", "",
          f"CamemBERT : meilleure graine ({meilleure}).", ""]
    for split in TESTS:
        articles, baseline, camembert = jeux[split]
        r += [f"### {split}", ""]
        for nom, preds in (("Baseline", baseline), ("CamemBERT", camembert[meilleure])):
            pred = [preds[a["id"]]["pred"] for a in articles]
            r += [f"**{nom}**", "",
                  "| jeu | articles | pertinents | précision | rappel | F1 |",
                  "|---|---:|---:|---:|---:|---:|",
                  ligne_scores(split, scores([a["y"] for a in articles], pred)), ""]
            r += par_groupe(articles, pred, "type_source") + [""]
            r += par_groupe(articles, pred, "source") + [""]

    r += ["## 3. Articles où les deux modèles divergent", "",
          f"CamemBERT : meilleure graine ({meilleure}). « accord des graines » : "
          "nombre de graines de CamemBERT qui donnent la même prédiction que la "
          "meilleure (une divergence où les graines ne sont pas d'accord est fragile).", ""]
    for split in TESTS:
        articles, baseline, camembert = jeux[split]
        lignes, bilan = [], defaultdict(int)
        for a in articles:
            b, c = baseline[a["id"]], camembert[meilleure][a["id"]]
            if b["pred"] == c["pred"]:
                continue
            gagnant = "CamemBERT" if c["pred"] == a["y"] else "baseline"
            bilan[gagnant] += 1
            accord = sum(camembert[g][a["id"]]["pred"] == c["pred"] for g in camembert)
            titre = a["titre_propre"].replace("|", "/")
            lignes.append((gagnant, f"| {titre} | {a['etiquette']} | {b['proba']:.2f} | "
                                    f"{c['proba']:.2f} | {accord}/{len(camembert)} | "
                                    f"{gagnant} | {a['source']} |"))
        r += [f"### {split}", "",
              f"{len(lignes)} divergences : CamemBERT a raison {bilan['CamemBERT']} fois, "
              f"la baseline {bilan['baseline']} fois.", ""]
        if lignes:
            r += ["| titre | étiquette | proba baseline | proba CamemBERT | accord des graines "
                  "| a raison | site |", "|---|---|---:|---:|---:|---|---|"]
            r += [l for _, l in sorted(lignes)]
        r.append("")

    CHEMIN_RAPPORT.write_text("\n".join(r), encoding="utf-8")
    print(f"Rapport écrit : {CHEMIN_RAPPORT.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
