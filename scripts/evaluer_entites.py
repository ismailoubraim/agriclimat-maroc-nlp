"""
Module 4 : compare trois extracteurs d'entités sur les 60 articles annotés
(champ annotation_ner, guide docs/guide_entites_faits.md) :
spaCy seul, CamemBERT NER seul, puis le meilleur des deux sur le jeu de
réglage, complété par les dictionnaires.

Mesure : pour chaque article, l'ensemble des noms trouvés est comparé à
l'ensemble annoté (noms normalisés) ; précision, rappel et F1 par type.

Usage :
    python scripts/evaluer_entites.py            # réglage seulement
    python scripts/evaluer_entites.py --test     # réglage + test + rapport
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
from src.ner.entites import (TYPES, charger_camembert, charger_spacy, extraire,  # noqa: E402
                             extraire_modele_seul, extraire_spans, region_souss, spans_camembert,
                             spans_spacy)
from src.ner.noms import cle, nom_reference  # noqa: E402
from src.pipeline.selection import type_article  # noqa: E402

CHEMIN_RAPPORT = RACINE / "reports" / "resultats_entites.md"
LONGUEUR_EXTRAIT = 3500  # le guide annote le titre et les 3 500 premiers caractères


def extrait(a: dict) -> str:
    return f"{a['titre_propre']}\n{a['texte_propre'][:LONGUEUR_EXTRAIT]}"


def lire_spans(jeu: str, textes: list[str]) -> dict:
    """Sorties brutes des deux modèles, gardées sur disque : relancer est rapide."""
    chemin = RACINE / "data" / "predictions" / f"ner_{jeu}.json"
    if chemin.exists():
        garde = json.loads(chemin.read_text(encoding="utf-8"))
        if garde["textes"] == textes:
            return garde["spans"]
    spans = {"spaCy": spans_spacy(charger_spacy(), textes),
             "CamemBERT NER": spans_camembert(charger_camembert(), textes)}
    chemin.write_text(json.dumps({"textes": textes, "spans": spans}, ensure_ascii=False), encoding="utf-8")
    return spans


def comparer(articles, sorties):
    """{type: Counter(vp, fp, fn)} et liste des écarts."""
    compte, ecarts = {t: Counter() for t in TYPES}, []
    for a, s in zip(articles, sorties):
        for t in TYPES:
            ref = {cle(nom_reference(n, t)): n for n in a["annotation_ner"]["entites"][t]}
            pred = {cle(n): n for n in s[t]}
            compte[t]["vp"] += len(ref.keys() & pred.keys())
            compte[t]["fp"] += len(pred.keys() - ref.keys())
            compte[t]["fn"] += len(ref.keys() - pred.keys())
            ecarts += [("fp", t, pred[k], a["titre_propre"]) for k in pred.keys() - ref.keys()]
            ecarts += [("fn", t, ref[k], a["titre_propre"]) for k in ref.keys() - pred.keys()]
    return compte, ecarts


def prf(c) -> tuple[float, float, float]:
    p = c["vp"] / (c["vp"] + c["fp"]) if c["vp"] + c["fp"] else 0.0
    r = c["vp"] / (c["vp"] + c["fn"]) if c["vp"] + c["fn"] else 0.0
    return p, r, 2 * p * r / (p + r) if p + r else 0.0


def total(compte) -> Counter:
    return sum(compte.values(), Counter())


def main() -> None:
    parser = argparse.ArgumentParser(description="Évaluation du module 4")
    parser.add_argument("--test", action="store_true", help="évaluer aussi sur le test et écrire le rapport")
    args = parser.parse_args()

    col = get_collection()
    jeux = {j: list(col.find({"annotation_ner.jeu": j}).sort("_id", 1))
            for j in (("reglage", "test") if args.test else ("reglage",))}
    r = ["# Résultats du module 4 : entités", "",
         f"Généré par `scripts/evaluer_entites.py` le {date.today():%d/%m/%Y}. "
         "Comparaison par article, sur les noms normalisés (guide : `docs/guide_entites_faits.md`).", ""]
    choix = None
    for jeu, articles in jeux.items():
        textes = [extrait(a) for a in articles]
        spans = lire_spans(jeu, textes)
        resultats = {m: comparer(articles, [extraire_modele_seul(t, s) for t, s in zip(textes, sp)])
                     for m, sp in spans.items()}
        if choix is None:  # choisi une fois, sur le jeu de réglage (LIEU + ORGANISME)
            choix = max(spans, key=lambda m: prf(total({t: resultats[m][0][t] for t in ("LIEU", "ORGANISME")}))[2])
        hybride = f"{choix} + dictionnaires"
        resultats[hybride] = comparer(articles, [extraire(t, s) for t, s in zip(textes, spans[choix])])

        r += [f"## Jeu « {jeu} » ({len(articles)} articles)", "",
              "| modèle | type | annotées | précision | rappel | F1 |", "|---|---|---:|---:|---:|---:|"]
        for m, (compte, _) in resultats.items():
            for t in (*TYPES, "ensemble"):
                c = total(compte) if t == "ensemble" else compte[t]
                p, ra, f = prf(c)
                r.append(f"| {m} | {t} | {c['vp'] + c['fn']} | {p:.2f} | {ra:.2f} | {f:.2f} |")
        # Région Souss-Massa
        pred = [region_souss(t, extraire_spans(t, s), type_article(a))
                for a, t, s in zip(articles, textes, spans[choix])]
        c = Counter()
        erreurs = []
        for a, p in zip(articles, pred):
            v = a["annotation_ner"]["region_souss"]
            c["vp" if v and p else "fp" if p else "fn" if v else "vn"] += 1
            if v != p:
                erreurs.append(f"{'faux positif' if p else 'faux négatif'} : {a['titre_propre']}")
        p, ra, f = prf(c)
        r += ["", f"**region_souss** : précision {p:.2f}, rappel {ra:.2f}, F1 {f:.2f} "
              f"({c['vp']} vrais positifs, {c['fp']} faux positifs, {c['fn']} faux négatifs, "
              f"{c['vn']} vrais négatifs)."] + [f"- {e}" for e in erreurs] + [""]
        r += [f"### Écarts du modèle retenu ({hybride}, {jeu})", ""]
        for sens, titre in (("fp", "En trop"), ("fn", "Manqués")):
            for t in TYPES:
                noms = [n for s, ty, n, _ in resultats[hybride][1] if s == sens and ty == t]
                if noms:
                    r.append(f"- {titre}, {t} ({len(noms)}) : {', '.join(sorted(noms))}")
        r.append("")
    if args.test:
        CHEMIN_RAPPORT.write_text("\n".join(r), encoding="utf-8")
    print("\n".join(r))


if __name__ == "__main__":
    main()
