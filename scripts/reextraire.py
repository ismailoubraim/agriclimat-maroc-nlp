"""
Ré-extrait le texte des articles dont l'extraction a échoué (module 0).

Utile après une amélioration de src/collect/fetch.py : on refait la collecte
des seuls articles ratés, sans toucher aux autres.

Articles ciblés :
  1. statut "echec_extraction" ;
  2. texte parasite ou paywall (voir diagnostic_echec dans fetch.py) ;
  3. texte identique partagé par plusieurs articles de titres différents
     (signe que le site a renvoyé un bloc commun, pas l'article ; ex. les
     caricatures de Le360 dont le texte extrait était le chapeau d'un autre article).

Tous les types de source sont concernés (rss et archive). Pour chaque article
ciblé, la page est retéléchargée. Si le texte change, l'ancien est conservé
dans "texte_extraction_initiale" (on ne perd rien). Un titre ou une date de
publication manquants (articles d'archive en erreur réseau : pas de flux RSS
pour les fournir) sont complétés à partir de la page.

Usage :
    python scripts/reextraire.py --simulation   # liste les articles ciblés, ne modifie rien
    python scripts/reextraire.py
"""

import argparse
import logging
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.collect.collecteur import _date_depuis_page  # noqa: E402
from src.collect.db import get_collection  # noqa: E402
from src.collect.fetch import Telechargeur, diagnostic_echec  # noqa: E402
from src.collect.schema import STATUT_BRUT, STATUT_ECHEC_EXTRACTION  # noqa: E402
from src.config import charger_sources  # noqa: E402


def articles_a_reextraire(col) -> list[dict]:
    """Renvoie les articles ciblés, chacun avec la raison du ciblage (_motif)."""
    cibles = {}
    projection = {"url": 1, "titre": 1, "source": 1, "texte": 1, "statut": 1, "date_publication": 1}

    # Cas 1 et 2 : statut d'échec, ou texte reconnu comme inutilisable.
    for doc in col.find({}, projection):
        if doc["statut"] == STATUT_ECHEC_EXTRACTION:
            doc["_motif"] = "statut echec_extraction"
        else:
            doc["_motif"] = diagnostic_echec(doc["texte"])
        if doc["_motif"]:
            cibles[doc["_id"]] = doc

    # Cas 3 : même texte pour plusieurs titres différents ($addToSet garde
    # chaque titre une seule fois).
    groupes = col.aggregate([
        {"$match": {"texte": {"$ne": ""}}},
        {"$group": {"_id": "$texte", "titres": {"$addToSet": "$titre"}, "ids": {"$push": "$_id"}}},
        {"$match": {"titres.1": {"$exists": True}}},  # au moins 2 titres distincts
    ])
    for groupe in groupes:
        for doc in col.find({"_id": {"$in": groupe["ids"]}}, projection):
            if doc["_id"] not in cibles:
                doc["_motif"] = f"texte identique à {len(groupe['ids']) - 1} autre(s) article(s)"
                cibles[doc["_id"]] = doc
    return list(cibles.values())


def main() -> None:
    parser = argparse.ArgumentParser(description="Ré-extraction des articles en échec")
    parser.add_argument("--simulation", action="store_true", help="lister sans rien modifier")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING)

    col = get_collection()
    cibles = articles_a_reextraire(col)
    print(f"{len(cibles)} articles ciblés")
    print(Counter((d["source"], d["_motif"]) for d in cibles).most_common())
    if args.simulation:
        return

    p = charger_sources()["parametres"]
    tel = Telechargeur(p["user_agent"], p["delai_secondes"], p["timeout"])
    bilan = Counter()
    for doc in cibles:
        res = tel.extraire_article(doc["url"])
        maj = {
            "statut": STATUT_ECHEC_EXTRACTION if res["erreur"] else STATUT_BRUT,
            "erreur_extraction": res["erreur"],
            "date_reextraction": datetime.now(timezone.utc),
        }
        # Compléter seulement ce qui manque (on ne remplace pas un titre RSS).
        if not doc["titre"] and res["titre"]:
            maj["titre"] = res["titre"]
        if doc.get("date_publication") is None and res["date"]:
            maj["date_publication"] = _date_depuis_page(res["date"])
        if res["texte"] != doc["texte"]:
            maj["texte"] = res["texte"]
            # On ne garde que la toute première version (si le script est relancé).
            if "texte_extraction_initiale" not in col.find_one({"_id": doc["_id"]}, {"texte_extraction_initiale": 1}):
                maj["texte_extraction_initiale"] = doc["texte"]
        operation = {"$set": maj}
        if "texte" in maj:
            # Le texte a changé : le prétraitement (module 1) est à refaire.
            # Le statut "brut" + l'effacement de ces champs suffisent pour que
            # scripts/pretraiter.py le reprenne à sa prochaine exécution.
            operation["$unset"] = {c: "" for c in (
                "texte_propre", "texte_normalise", "exclusion", "reprises", "tronque", "pretraitement")}
        col.update_one({"_id": doc["_id"]}, operation)

        resultat = "réparé" if not res["erreur"] else f"toujours en échec ({res['erreur']})"
        bilan[(doc["source"], resultat)] += 1
        print(f"- [{doc['source']}] {maj.get('titre', doc['titre'])[:60]} -> {resultat}, {len(res['texte'])} car.")

    print("\nBilan :")
    for (source, resultat), n in sorted(bilan.items()):
        print(f"  {source:22} {resultat:55} {n}")


if __name__ == "__main__":
    main()
