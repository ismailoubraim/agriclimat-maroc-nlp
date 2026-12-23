"""
Modules 4 et 5 : entités, region_souss et faits chiffrés des articles pertinents.

Le texte complet est lu (titre_propre + texte_propre). Champs écrits dans
chaque article, sans toucher aux annotations :
    entites:      {LIEU: [{nom, citations}], BARRAGE: […], ORGANISME: […], CULTURE: […]}
    region_souss: vrai / faux
    faits:        [{sujet, indicateur, valeur, unite, date, lieu, phrase_source}]
    faits_fiables: même format ; taux ou volume d'un barrage nommé (guide, partie 5).
                  Seuls ces faits peuvent être affichés dans le dashboard.
    extraction:   {version, date}

Relançable : seuls les articles sans extraction, ou extraits avec une ancienne
VERSION, sont traités. Un article en erreur est signalé et n'arrête pas les autres.

Usage :
    python scripts/extraire_entites_faits.py          # nouveaux articles
    python scripts/extraire_entites_faits.py --tout   # tout refaire
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.collect.db import get_collection  # noqa: E402
from src.extraction.faits import extraire_faits  # noqa: E402
from src.extraction.faits_fiables import extraire_faits_fiables  # noqa: E402
from src.ner.entites import (charger_camembert, compter, extraire_spans,  # noqa: E402
                             region_souss, spans_camembert)
from src.pipeline.selection import FILTRE_PERTINENTS, type_article  # noqa: E402

VERSION = 2  # à augmenter quand les règles ou les dictionnaires changent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--tout", action="store_true", help="refaire tous les articles")
    args = parser.parse_args()

    col = get_collection()
    filtre = {"$and": [FILTRE_PERTINENTS]}
    if not args.tout:
        filtre["$and"].append({"extraction.version": {"$ne": VERSION}})
    articles = list(col.find(filtre))
    print(f"{len(articles)} articles à extraire")
    if not articles:
        return

    ner = charger_camembert()
    nb_faits = nb_fiables = nb_souss = erreurs = 0
    for i, a in enumerate(articles, 1):
        try:
            texte = f"{a['titre_propre']}\n{a['texte_propre']}"
            entites = extraire_spans(texte, spans_camembert(ner, [texte])[0])
            faits = extraire_faits(texte, entites)
            fiables = extraire_faits_fiables(texte, entites)
            souss = region_souss(texte, entites, type_article(a))
            col.update_one({"_id": a["_id"]}, {"$set": {
                # Liste de {nom, citations} : un nom avec un point ne peut pas
                # être une clé MongoDB pratique.
                "entites": {t: [{"nom": n, "citations": c} for n, c in noms.items()]
                            for t, noms in compter(entites).items()},
                "region_souss": souss, "faits": faits, "faits_fiables": fiables,
                "extraction": {"version": VERSION, "date": datetime.now()}}})
            nb_faits += len(faits)
            nb_fiables += len(fiables)
            nb_souss += souss
        except Exception as e:  # un article ne doit pas bloquer les autres
            erreurs += 1
            print(f"  ERREUR {a['_id']} : {e}")
        if i % 50 == 0:
            print(f"  {i}/{len(articles)}", flush=True)
    print(f"{len(articles) - erreurs} articles extraits, {nb_faits} faits, {nb_fiables} faits fiables, "
          f"{nb_souss} sur Souss-Massa, {erreurs} erreurs")
    if erreurs:
        sys.exit(1)


if __name__ == "__main__":
    main()
