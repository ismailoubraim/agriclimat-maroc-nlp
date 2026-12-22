"""
Second jeu de test « flux réel » du module 2 : test_naturel_2 (D32 dans
reports/journal.md).

Pourquoi : test_naturel ne compte que 120 articles, dont 9 pertinents. Un
seul article bien ou mal classé y change le F1 de plusieurs points : on ne
peut pas comparer des modèles proches sur un jeu aussi petit.

Tirage : 250 articles au hasard (graine fixe) parmi les articles rss gardés
(statut "pretraite") qui n'ont pas encore de split. Pas de stratification :
comme test_naturel, ce jeu doit refléter la proportion réelle de pertinents
dans le flux. Les splits existants ne sont pas modifiés.

Le script refuse de tourner si test_naturel_2 existe déjà : le tirage ne se
fait qu'une fois (les articles collectés ensuite changeraient le résultat).

Usage :
    python scripts/creer_test_naturel_2.py --simulation   # affiche, n'écrit rien
    python scripts/creer_test_naturel_2.py
"""

import argparse
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.collect.db import get_collection  # noqa: E402

GRAINE = 42
TAILLE = 250
SPLIT = "test_naturel_2"


def main() -> None:
    parser = argparse.ArgumentParser(description="Tirage du jeu test_naturel_2")
    parser.add_argument("--simulation", action="store_true", help="affiche sans écrire")
    args = parser.parse_args()

    col = get_collection()
    if col.count_documents({"split": SPLIT}):
        sys.exit(f"Le split {SPLIT} existe déjà : rien n'est modifié.")

    filtre = {"type_source": "rss", "statut": "pretraite", "split": {"$exists": False}}
    # Tri par URL : le tirage ne dépend pas de l'ordre renvoyé par MongoDB.
    candidats = sorted(col.find(filtre, {"url": 1, "source": 1}), key=lambda a: a["url"])
    print(f"Candidats (rss gardés, sans split) : {len(candidats)}")
    if len(candidats) < TAILLE:
        sys.exit(f"Pas assez de candidats pour tirer {TAILLE} articles.")

    tires = random.Random(GRAINE).sample(candidats, TAILLE)
    print(f"Tirés : {len(tires)}")
    for source, n in Counter(a["source"] for a in tires).most_common():
        print(f"  {source:22} {n}")

    if args.simulation:
        print("Simulation : rien n'est écrit.")
        return
    res = col.update_many({"_id": {"$in": [a["_id"] for a in tires]}},
                          {"$set": {"split": SPLIT}})
    print(f"Split {SPLIT} écrit sur {res.modified_count} articles.")


if __name__ == "__main__":
    main()
