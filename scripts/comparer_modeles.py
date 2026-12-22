"""
Compare la baseline TF-IDF + LR et les deux versions de CamemBERT (module 2).

Entrées (fichiers JSON Lines, une ligne par article) :
- data/annotated/<jeu>.jsonl : la vérité (étiquette, titre_propre,
  type_source, source) ;
- data/predictions/baseline_<jeu>.jsonl : écrits par scripts/entrainer_baseline.py ;
- data/predictions/camembert_<jeu>.jsonl et camembert_meta.json : CamemBERT
  version 1, écrits par le notebook sur Google Drive (dossier predictions/),
  à copier ici ;
- data/predictions/v2/camembert_<jeu>.jsonl et camembert_meta.json :
  CamemBERT version 2 (dossier predictions/v2/ sur Drive).
Pour CamemBERT, une ligne par article ET par graine. Une version absente est
simplement signalée. La version 1 a été entraînée avant test_naturel_2 : elle
n'a pas de prédictions sur ce jeu ni sur la réunion.

Jeux : test_naturel, test_naturel_2, leur réunion et test_archive.

Sortie : reports/comparaison_modeles.md
1. tableau des scores : baseline, et pour chaque version de CamemBERT la
   moyenne ± écart-type sur les graines et la meilleure graine (choisie sur la
   validation) ;
2. scores par type de source et par site (D25) ;
3. articles où la baseline et la dernière version de CamemBERT divergent, et
   lequel a raison.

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

from src.classification.evaluation import (  # noqa: E402
    JEUX_EVALUES, REUNION, TESTS, ajouter_reunion, ligne_scores, par_groupe, scores)

DOSSIER_ANNOTE = RACINE / "data" / "annotated"
DOSSIER_PREDICTIONS = RACINE / "data" / "predictions"
CHEMIN_RAPPORT = RACINE / "reports" / "comparaison_modeles.md"
# Versions de CamemBERT : nom affiché -> dossier des prédictions.
VERSIONS = {"CamemBERT v1": DOSSIER_PREDICTIONS, "CamemBERT v2": DOSSIER_PREDICTIONS / "v2"}
METRIQUES = ("precision", "rappel", "f1")


def lire_jsonl(chemin: Path) -> list[dict]:
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(ligne) for ligne in f if ligne.strip()]


def lire_predictions(chemin: Path, ids: set, split: str):
    """{graine: {id: prédiction}} ; None si le fichier n'existe pas."""
    if not chemin.exists():
        return None
    par_graine = defaultdict(dict)
    for p in lire_jsonl(chemin):
        par_graine[p.get("graine")][p["id"]] = p  # graine None pour la baseline
    # Chaque modèle doit avoir prédit exactement les articles du jeu (même
    # export) : sinon la comparaison n'aurait pas de sens.
    for graine, preds in par_graine.items():
        if set(preds) != ids:
            sys.exit(f"{split} : {chemin.relative_to(RACINE)} (graine {graine}) ne porte pas sur "
                     "les mêmes articles que data/annotated/ (relancer l'export, la baseline "
                     "ou le notebook).")
    return dict(par_graine)


def reunir(a, b):
    """Réunion des prédictions de test_naturel et test_naturel_2 (None si l'une manque)."""
    if a is None or b is None or set(a) != set(b):
        return None
    return {g: {**a[g], **b[g]} for g in a}


def moy_et(valeurs) -> str:
    """Moyenne ± écart-type (de l'échantillon) sur les graines."""
    if len(valeurs) < 2:
        return f"{valeurs[0]:.2f}"
    return f"{np.mean(valeurs):.2f} ± {np.std(valeurs, ddof=1):.2f}"


def charger():
    """Articles de chaque jeu, et prédictions de chaque modèle sur chaque jeu."""
    articles = {}
    for s in TESTS:
        articles[s] = lire_jsonl(DOSSIER_ANNOTE / f"{s}.jsonl")
        for a in articles[s]:
            a["y"] = int(a["etiquette"] == "pertinent")
    ajouter_reunion(articles)

    modeles = {"baseline": {}}  # modèle -> jeu -> {graine: {id: prédiction}} ou None
    metas = {}
    for s in TESTS:
        ids = {a["id"] for a in articles[s]}
        modeles["baseline"][s] = lire_predictions(DOSSIER_PREDICTIONS / f"baseline_{s}.jsonl", ids, s)
        if modeles["baseline"][s] is None:
            sys.exit(f"Prédictions de la baseline manquantes pour {s} : lancer "
                     "python scripts/entrainer_baseline.py")
    for nom, dossier in VERSIONS.items():
        if not (dossier / "camembert_meta.json").exists():
            print(f"{nom} : pas de prédictions dans {dossier.relative_to(RACINE)}, ignoré.")
            continue
        metas[nom] = json.loads((dossier / "camembert_meta.json").read_text(encoding="utf-8"))
        modeles[nom] = {s: lire_predictions(dossier / f"camembert_{s}.jsonl",
                                            {a["id"] for a in articles[s]}, s) for s in TESTS}
    for m in modeles.values():
        m[REUNION] = reunir(m["test_naturel"], m["test_naturel_2"])
    return articles, modeles, metas


def meilleure(nom, metas):
    """Graine retenue (sur la validation) ; None pour la baseline."""
    return metas[nom]["meilleure_graine"] if nom in metas else None


def main():
    articles, modeles, metas = charger()
    noms = list(modeles)
    dernier = noms[-1]  # dernière version de CamemBERT disponible (ou la baseline seule)

    r = ["# Comparaison baseline TF-IDF + LR / CamemBERT v1 / CamemBERT v2 (module 2)", "",
         f"Généré le {date.today():%d/%m/%Y} par `scripts/comparer_modeles.py`. Seuils de "
         "décision choisis sur la validation pour tous les modèles. « – » : pas de "
         "prédictions de ce modèle sur ce jeu (CamemBERT v1 a été entraîné avant "
         "test_naturel_2).", ""]
    for nom, meta in metas.items():
        g = meta["graines"][str(meta["meilleure_graine"])]
        critere = ("la perte de validation" if meta.get("version") == 2 else "le F1 de validation")
        r.append(f"- **{nom}** : graines {sorted(int(x) for x in meta['graines'])}, meilleure "
                 f"graine {meta['meilleure_graine']} (choisie sur {critere}), époque "
                 f"{g['epoque']}, seuil {g['seuil']}.")
    for nom, dossier in VERSIONS.items():
        if nom not in metas:
            r.append(f"- **{nom}** : prédictions absentes de `{dossier.relative_to(RACINE)}/`.")

    r += ["", "## 1. Scores", "",
          "| jeu | modèle | précision | rappel | F1 |", "|---|---|---:|---:|---:|"]
    for s in JEUX_EVALUES:
        y = [a["y"] for a in articles[s]]
        for nom in noms:
            preds = modeles[nom][s]
            if preds is None:
                r.append(f"| {s} | {nom} | – | – | – |")
                continue
            sc = {g: scores(y, [p[a["id"]]["pred"] for a in articles[s]]) for g, p in preds.items()}
            if nom == "baseline":
                r.append(f"| {s} | baseline | "
                         + " | ".join(f"{sc[None][k]:.2f}" for k in METRIQUES) + " |")
                continue
            best = meilleure(nom, metas)
            r.append(f"| {s} | {nom} (moyenne ± écart-type) | "
                     + " | ".join(moy_et([x[k] for x in sc.values()]) for k in METRIQUES) + " |")
            r.append(f"| {s} | {nom} (graine {best}) | "
                     + " | ".join(f"{sc[best][k]:.2f}" for k in METRIQUES) + " |")

    r += ["", "## 2. Par type de source et par site (D25)", "",
          "CamemBERT : meilleure graine de chaque version.", ""]
    for s in JEUX_EVALUES:
        r += [f"### {s}", ""]
        for nom in noms:
            preds = modeles[nom][s]
            if preds is None:
                continue
            pred = [preds[meilleure(nom, metas)][a["id"]]["pred"] for a in articles[s]]
            r += [f"**{nom}**", "",
                  "| jeu | articles | pertinents | précision | rappel | F1 |",
                  "|---|---:|---:|---:|---:|---:|",
                  ligne_scores(s, scores([a["y"] for a in articles[s]], pred)), ""]
            r += par_groupe(articles[s], pred, "type_source") + [""]
            r += par_groupe(articles[s], pred, "source") + [""]

    r += [f"## 3. Articles où la baseline et {dernier} divergent", ""]
    if dernier == "baseline":
        r += ["Aucune prédiction de CamemBERT : rien à comparer.", ""]
    else:
        best = meilleure(dernier, metas)
        autre = "CamemBERT v1" if dernier == "CamemBERT v2" and "CamemBERT v1" in modeles else None
        r += [f"{dernier} : meilleure graine ({best}). « accord des graines » : nombre de "
              "graines qui donnent la même prédiction que la meilleure (une divergence où "
              "les graines ne sont pas d'accord est fragile)."
              + (" La probabilité de CamemBERT v1 (meilleure graine) est donnée pour "
                 "information." if autre else ""), ""]
        for s in TESTS:  # la réunion répéterait les deux tests naturels
            preds = modeles[dernier][s]
            if preds is None:
                continue
            p_autre = modeles[autre][s] if autre else None
            lignes, bilan = [], defaultdict(int)
            for a in articles[s]:
                b, c = modeles["baseline"][s][None][a["id"]], preds[best][a["id"]]
                if b["pred"] == c["pred"]:
                    continue
                gagnant = dernier if c["pred"] == a["y"] else "baseline"
                bilan[gagnant] += 1
                accord = sum(preds[g][a["id"]]["pred"] == c["pred"] for g in preds)
                if not autre:
                    v1 = ""
                elif p_autre is None:
                    v1 = "– | "
                else:
                    v1 = f"{p_autre[meilleure(autre, metas)][a['id']]['proba']:.2f} | "
                titre = a["titre_propre"].replace("|", "/")
                lignes.append((gagnant, f"| {titre} | {a['etiquette']} | {b['proba']:.2f} | {v1}"
                                        f"{c['proba']:.2f} | {accord}/{len(preds)} | {gagnant} | "
                                        f"{a['source']} |"))
            r += [f"### {s}", "",
                  f"{len(lignes)} divergences : {dernier} a raison {bilan[dernier]} fois, "
                  f"la baseline {bilan['baseline']} fois.", ""]
            if lignes:
                col_v1 = "proba v1 | " if autre else ""
                r += [f"| titre | étiquette | proba baseline | {col_v1}proba {dernier} | "
                      "accord des graines | a raison | site |",
                      "|---|---|---:|" + ("---:|" if autre else "") + "---:|---:|---|---|"]
                r += [ligne for _, ligne in sorted(lignes)]
            r.append("")

    CHEMIN_RAPPORT.write_text("\n".join(r), encoding="utf-8")
    print(f"Rapport écrit : {CHEMIN_RAPPORT.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
