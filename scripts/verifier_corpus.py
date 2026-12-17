"""
Affiche un état des lieux du corpus stocké dans MongoDB.

Usage :
    python scripts/verifier_corpus.py
    python scripts/verifier_corpus.py --seuil 500   # seuil "texte trop court"

Les calculs sont faits par MongoDB lui-même grâce au "pipeline d'agrégation" :
une suite d'étapes ($match = filtrer, $group = regrouper/compter,
$project = calculer des champs, $sample = tirer au hasard...). Ainsi on
n'a pas besoin de charger tous les textes en mémoire Python.
"""

import argparse
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.collect.db import get_collection  # noqa: E402
from src.config import charger_sources  # noqa: E402


def main() -> None:
    seuil_defaut = charger_sources()["parametres"].get("longueur_min_texte", 300)
    parser = argparse.ArgumentParser(description="Statistiques du corpus")
    parser.add_argument("--seuil", type=int, default=seuil_defaut,
                        help="longueur (caractères) en dessous de laquelle un texte est trop court")
    args = parser.parse_args()

    col = get_collection()
    total = col.count_documents({})
    print(f"Nombre total d'articles : {total}")
    if total == 0:
        print("La base est vide : lance d'abord scripts/collecter.py")
        return

    # --- Répartition par source ---
    print("\nRépartition par source :")
    for r in col.aggregate([
        {"$group": {"_id": "$source", "n": {"$sum": 1}}},
        {"$sort": {"n": -1}},
    ]):
        print(f"  {r['_id']:28} {r['n']:>6}")

    # --- Répartition par statut ---
    print("\nRépartition par statut :")
    for r in col.aggregate([{"$group": {"_id": "$statut", "n": {"$sum": 1}}}]):
        print(f"  {r['_id']:28} {r['n']:>6}")

    # --- Plage de dates de publication ---
    dates = list(col.aggregate([
        {"$match": {"date_publication": {"$ne": None}}},
        {"$group": {"_id": None, "min": {"$min": "$date_publication"},
                    "max": {"$max": "$date_publication"}, "n": {"$sum": 1}}},
    ]))
    if dates:
        d = dates[0]
        print(f"\nDates de publication : du {d['min']:%Y-%m-%d} au {d['max']:%Y-%m-%d}"
              f"  ({total - d['n']} articles sans date)")

    # --- Longueur des textes ---
    # $strLenCP compte les caractères (et non les octets : important pour
    # les accents). Le nombre de mots est approximé en découpant sur les espaces.
    stats = list(col.aggregate([
        {"$project": {
            "nb_car": {"$strLenCP": {"$ifNull": ["$texte", ""]}},
            "nb_mots": {"$size": {"$split": [{"$ifNull": ["$texte", ""]}, " "]}},
        }},
        {"$group": {
            "_id": None,
            "moy_car": {"$avg": "$nb_car"},
            "moy_mots": {"$avg": "$nb_mots"},
            "vides": {"$sum": {"$cond": [{"$eq": ["$nb_car", 0]}, 1, 0]}},
            "courts": {"$sum": {"$cond": [{"$and": [{"$gt": ["$nb_car", 0]},
                                                    {"$lt": ["$nb_car", args.seuil]}]}, 1, 0]}},
        }},
    ]))[0]
    print(f"\nLongueur moyenne des textes : {stats['moy_car']:.0f} caractères "
          f"(~{stats['moy_mots']:.0f} mots), articles vides compris")
    print(f"Textes vides                : {stats['vides']}")
    print(f"Textes trop courts (< {args.seuil} car.) : {stats['courts']}")

    # --- 5 exemples au hasard ---
    print("\n5 articles au hasard :")
    for a in col.aggregate([{"$sample": {"size": 5}}]):
        date = a["date_publication"].strftime("%Y-%m-%d") if a.get("date_publication") else "?"
        extrait = textwrap.shorten(a.get("texte") or "(texte vide)", width=200, placeholder=" ...")
        print(f"\n- [{a['source']}] {date} | {a['statut']}")
        print(f"  {a['titre']}")
        print(f"  {a['url']}")
        print(textwrap.indent(textwrap.fill(extrait, 90), "  > "))


if __name__ == "__main__":
    main()
