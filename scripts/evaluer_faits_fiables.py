"""
Module 5 : évalue les faits « fiables » (guide partie 5) sur les articles
annotés (champ annotation_faits : 60 pour les réglages, 40 pour le test).

Un fait est juste si barrage, indicateur, valeur, date et lieu sont justes. Si
la précision sur le test atteint 0,80, le dashboard affiche les chiffres ;
sinon il ne montre que les phrases sources. La décision est écrite dans
config/faits_fiables.json, lu par le dashboard.

Usage :
    python scripts/evaluer_faits_fiables.py            # réglage seulement
    python scripts/evaluer_faits_fiables.py --test     # test (une fois) + rapport
"""

import argparse
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.collect.db import get_collection  # noqa: E402
from src.extraction.faits_fiables import extraire_faits_fiables  # noqa: E402
from src.ner.entites import extraire_spans  # noqa: E402
from src.ner.noms import cle  # noqa: E402

CHEMIN_RAPPORT = RACINE / "reports" / "resultats_faits_fiables.md"
CHEMIN_DECISION = RACINE / "config" / "faits_fiables.json"
SEUIL = 0.80


def noyau(f: dict) -> tuple:
    return cle(f["sujet"]), f["indicateur"], round(f["valeur"], 3)


def evaluer(jeu: str) -> tuple[Counter, list[str], dict]:
    c, ecarts, par_article = Counter(), [], {}
    for a in get_collection().find({"annotation_faits.jeu": jeu}).sort("_id", 1):
        texte = f"{a['titre_propre']}\n{a['texte_propre']}"
        # Les barrages viennent du dictionnaire : pas besoin du modèle NER.
        pred = extraire_faits_fiables(texte, extraire_spans(texte, []))
        ref = {noyau(f): f for f in a["annotation_faits"]["faits_fiables"]}
        bons = 0
        for p in pred:
            f = ref.get(noyau(p))
            juste = f is not None and cle(f["date"]) == cle(p["date"]) and f["lieu"] == p["lieu"]
            bons += juste
            c["noyau"] += f is not None
            if not juste:
                ecarts.append(f"| {'date ou lieu faux' if f else 'faux'} | {p['sujet']} | {p['valeur']:g} {p['unite']} | "
                              f"{p['date']} | {p['phrase_source'][:260].replace('|', '/')} |")
        trouves = {noyau(p) for p in pred}
        ecarts += [f"| manqué | {f['sujet']} | {f['valeur']:g} {f['unite']} | {f['date']} | |"
                   for k, f in ref.items() if k not in trouves]
        c.update(articles=1, trouves=len(pred), justes=bons, annotes=len(ref))
        if pred:
            par_article[a["titre_propre"][:80]] = (bons, len(pred))
    return c, ecarts, par_article


def main() -> None:
    parser = argparse.ArgumentParser(description="Évaluation des faits fiables")
    parser.add_argument("--test", action="store_true", help="évaluer aussi sur le test et écrire le rapport")
    args = parser.parse_args()
    r = ["# Faits fiables : taux de remplissage et volume d'un barrage nommé (module 5)", "",
         f"Généré par `scripts/evaluer_faits_fiables.py` le {date.today():%d/%m/%Y}. Règles : "
         "`src/extraction/faits_fiables.py` ; définition : `docs/guide_entites_faits.md`, partie 5.", "",
         "| jeu | articles | faits annotés | faits trouvés | précision | rappel | F1 | précision sans la date |",
         "|---|---:|---:|---:|---:|---:|---:|---:|"]
    details = []
    for jeu in ("reglage", "test") if args.test else ("reglage",):
        c, ecarts, par_article = evaluer(jeu)
        p, rap = c["justes"] / max(1, c["trouves"]), c["justes"] / max(1, c["annotes"])
        r.append(f"| {jeu} | {c['articles']} | {c['annotes']} | {c['trouves']} | {p:.2f} | {rap:.2f} | "
                 f"{2 * p * rap / max(1e-9, p + rap):.2f} | {c['noyau'] / max(1, c['trouves']):.2f} |")
        details += ["", f"## Écarts ({jeu})", "", "| écart | barrage | valeur | date | phrase |", "|---|---|---:|---|---|", *ecarts]
        if jeu == "test":
            details += ["", "## Faits justes par article (test)", "", "| article | justes / trouvés |", "|---|---:|"]
            details += [f"| {t.replace('|', '/')} | {b} / {n} |" for t, (b, n) in par_article.items()]
            affiche = p >= SEUIL
            r += ["", f"Seuil d'affichage : précision de {SEUIL:.2f} sur le test. Décision : "
                  + ("**les chiffres sont affichés**." if affiche else "**les chiffres ne sont pas affichés**, seulement les phrases.")]
            CHEMIN_DECISION.write_text(json.dumps({"afficher_chiffres": affiche, "precision_test": round(p, 4),
                                                   "rappel_test": round(rap, 4), "seuil": SEUIL,
                                                   "date": date.today().isoformat()}, indent=2) + "\n", encoding="utf-8")
    if args.test:
        CHEMIN_RAPPORT.write_text("\n".join(r + details) + "\n", encoding="utf-8")
    print("\n".join(r + details))


if __name__ == "__main__":
    main()
