"""
Module 5 : évalue les règles d'extraction de faits sur les articles annotés
(champ annotation_ner.faits ; 20 pour les réglages, 40 pour le test).

- noyau : même indicateur, même valeur et même unité ;
- fait complet : noyau + sujet + date + lieu justes (vide si l'annotation est
  vide). C'est la mesure demandée, la plus sévère.
Le sujet est comparé après normalisation ; il est accepté si un nom contient
l'autre (« barrages » et « barrages nationaux »).

Usage :
    python scripts/evaluer_faits.py            # réglage seulement
    python scripts/evaluer_faits.py --test     # réglage + test + rapport
"""

import argparse
import sys
from collections import Counter
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from scripts.evaluer_entites import extrait, lire_spans, prf  # noqa: E402
from src.collect.db import get_collection  # noqa: E402
from src.extraction.faits import extraire_faits  # noqa: E402
from src.ner.entites import extraire_spans  # noqa: E402
from src.ner.noms import cle  # noqa: E402

CHEMIN_RAPPORT = RACINE / "reports" / "resultats_faits.md"


def meme_nom(a: str, b: str) -> bool:
    ka, kb = set(cle(a)), set(cle(b))
    return ka == kb or bool(ka and kb and (ka <= kb or kb <= ka))


def apparier(ref: list[dict], pred: list[dict]) -> list[tuple[dict, dict]]:
    """Paires (annoté, trouvé) de même noyau, en préférant le même sujet."""
    paires, libres = [], list(pred)
    for f in ref:
        candidats = [p for p in libres if p["indicateur"] == f["indicateur"] and p["unite"] == f["unite"]
                     and abs(p["valeur"] - f["valeur"]) <= 1e-6 * max(1, f["valeur"])]
        if candidats:
            p = max(candidats, key=lambda p: meme_nom(p["sujet"], f["sujet"]))
            libres.remove(p)
            paires.append((f, p))
    return paires


def champs_justes(f: dict, p: dict) -> dict[str, bool]:
    return {"sujet": meme_nom(f["sujet"], p["sujet"]), "date": meme_nom(f["date"], p["date"]),
            "lieu": meme_nom(f["lieu"], p["lieu"])}


def main() -> None:
    parser = argparse.ArgumentParser(description="Évaluation du module 5")
    parser.add_argument("--test", action="store_true", help="évaluer aussi sur le test et écrire le rapport")
    parser.add_argument("--details", action="store_true", help="afficher les écarts du jeu de réglage")
    args = parser.parse_args()
    col = get_collection()
    r = ["# Résultats du module 5 : faits chiffrés", "",
         f"Généré par `scripts/evaluer_faits.py` le {date.today():%d/%m/%Y}. Règles : "
         "`src/extraction/faits.py` ; guide : `docs/guide_entites_faits.md`.", ""]
    for jeu in ("reglage", "test") if args.test else ("reglage",):
        articles = list(col.find({"annotation_ner.jeu": jeu}).sort("_id", 1))
        textes = [extrait(a) for a in articles]
        spans = lire_spans(jeu, textes)["CamemBERT NER"]
        noyau, complet, champs, par_ind, exemples = Counter(), Counter(), Counter(), {}, []
        for a, t, s in zip(articles, textes, spans):
            ref, pred = a["annotation_ner"]["faits"], extraire_faits(t, extraire_spans(t, s))
            paires = apparier(ref, pred)
            bons = [(f, p) for f, p in paires if all(champs_justes(f, p).values())]
            for c, n in ((noyau, len(paires)), (complet, len(bons))):
                c.update(vp=n, fp=len(pred) - n, fn=len(ref) - n)
            for f, p in paires:
                champs.update(k for k, v in champs_justes(f, p).items() if v)
            for ind in {x["indicateur"] for x in ref + pred}:
                c = par_ind.setdefault(ind, Counter())
                n = sum(f["indicateur"] == ind for f, _ in paires)
                c.update(vp=n, fp=sum(p["indicateur"] == ind for p in pred) - n,
                         fn=sum(f["indicateur"] == ind for f in ref) - n)
            trouves_ref, trouves_pred = [id(f) for f, _ in paires], [id(p) for _, p in paires]
            exemples += [("manqué", f, "") for f in ref if id(f) not in trouves_ref]
            exemples += [("en trop", p, p["phrase_source"]) for p in pred if id(p) not in trouves_pred]
            exemples += [("champ faux", p, " ; ".join(f"{k} attendu « {f[k]} »" for k, v in champs_justes(f, p).items() if not v))
                         for f, p in paires if (f, p) not in bons]
        r += [f"## Jeu « {jeu} » ({len(articles)} articles, {noyau['vp'] + noyau['fn']} faits annotés)", "",
              "| mesure | précision | rappel | F1 |", "|---|---:|---:|---:|"]
        for nom, c in (("noyau (indicateur, valeur, unité)", noyau), ("fait complet", complet)):
            r.append(f"| {nom} | " + " | ".join(f"{x:.2f}" for x in prf(c)) + " |")
        n = noyau["vp"] or 1
        r += ["", "Champs justes parmi les noyaux trouvés : "
              + ", ".join(f"{k} {champs[k] / n:.2f}" for k in ("sujet", "date", "lieu")) + ".", "",
              "| indicateur (noyau) | annotés | précision | rappel | F1 |", "|---|---:|---:|---:|---:|"]
        for ind, c in sorted(par_ind.items()):
            r.append(f"| {ind} | {c['vp'] + c['fn']} | " + " | ".join(f"{x:.2f}" for x in prf(c)) + " |")
        r.append("")
        if jeu == "test" or args.details:
            r += [f"### Écarts ({jeu})", "", "| écart | sujet | indicateur | valeur | unité | date | lieu | note |",
                  "|---|---|---|---:|---|---|---|---|"]
            r += [f"| {e} | {f['sujet']} | {f['indicateur']} | {f['valeur']:g} | {f['unite']} | {f['date']} | "
                  f"{f['lieu']} | {' '.join(note.split())[:200].replace('|', '/')} |" for e, f, note in exemples] + [""]
    if args.test:
        CHEMIN_RAPPORT.write_text("\n".join(r), encoding="utf-8")
    print("\n".join(r))


if __name__ == "__main__":
    main()
