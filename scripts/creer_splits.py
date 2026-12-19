"""
Répartit les articles à annoter en jeux train / validation / test (module 2).

Le résultat est écrit dans le champ "split" de chaque article (MongoDB).

Règles (voir D18 dans reports/journal.md) :
- seuls les articles gardés (statut "pretraite") sont concernés ;
- test : ~120 articles rss tirés au hasard, JAMAIS d'archive (D15) : le test
  doit ressembler au flux réel que le modèle classera chaque jour ;
- train + validation : tous les articles d'archive gardés + ~100 articles rss
  (différents de ceux du test), puis 80 % train / 20 % validation, en gardant
  la même proportion de chaque type_source dans les deux jeux ;
- tirage avec une graine fixe : le même corpus donne toujours les mêmes jeux.

Le script ne modifie jamais un split existant : s'il en trouve, il affiche la
répartition et s'arrête (refaire les jeux après l'annotation fausserait
l'évaluation). Les articles qui arrivent plus tard n'ont pas de split.

Ces splits sont la version 1, gardée dans le champ "split_v1". Les splits
utilisés aujourd'hui viennent de scripts/refaire_splits.py (D25).

Usage :
    python scripts/creer_splits.py --simulation   # affiche la répartition, n'écrit rien
    python scripts/creer_splits.py
"""

import argparse
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.collect.db import get_collection  # noqa: E402

GRAINE = 42
TAILLE_TEST_RSS = 120
TAILLE_TRAIN_RSS = 100
PART_VALIDATION = 0.2


def repartir(articles: list[dict]) -> dict:
    """Renvoie {_id: split} pour les articles tirés."""
    rng = random.Random(GRAINE)
    # Tri par URL : l'ordre de départ ne dépend pas de MongoDB, donc le
    # tirage est reproductible.
    articles = sorted(articles, key=lambda a: a["url"])
    rss = [a for a in articles if a["type_source"] == "rss"]
    archive = [a for a in articles if a["type_source"] != "rss"]

    rng.shuffle(rss)
    test = rss[:TAILLE_TEST_RSS]
    train_val = rss[TAILLE_TEST_RSS:TAILLE_TEST_RSS + TAILLE_TRAIN_RSS] + archive

    splits = {a["_id"]: "test" for a in test}
    # Validation tirée séparément dans chaque type_source (stratification).
    for type_source in sorted({a["type_source"] for a in train_val}):
        groupe = [a for a in train_val if a["type_source"] == type_source]
        rng.shuffle(groupe)
        n_val = round(len(groupe) * PART_VALIDATION)
        for i, a in enumerate(groupe):
            splits[a["_id"]] = "validation" if i < n_val else "train"
    return splits


def afficher(col) -> None:
    """Tableau split x type_source."""
    compte = Counter(
        (d["split"], d["type_source"])
        for d in col.find({"split": {"$exists": True}}, {"split": 1, "type_source": 1})
    )
    types = sorted({t for _, t in compte})
    print(f"{'split':12}" + "".join(f"{t:>20}" for t in types) + f"{'total':>8}")
    for s in ("train", "validation", "test"):
        ligne = [compte.get((s, t), 0) for t in types]
        print(f"{s:12}" + "".join(f"{n:>20}" for n in ligne) + f"{sum(ligne):>8}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Création des jeux train/validation/test")
    parser.add_argument("--simulation", action="store_true", help="afficher sans rien écrire")
    args = parser.parse_args()

    col = get_collection()
    if col.count_documents({"split": {"$exists": True}}):
        print("Des splits existent déjà : rien n'est modifié.")
        afficher(col)
        return

    articles = list(col.find({"statut": "pretraite"}, {"url": 1, "type_source": 1}))
    splits = repartir(articles)
    compte = Counter((splits[a["_id"]], a["type_source"]) for a in articles if a["_id"] in splits)
    print(f"{len(articles)} articles gardés, {len(splits)} répartis :")
    for (s, t), n in sorted(compte.items()):
        print(f"  {s:12} {t:20} {n}")
    if args.simulation:
        return

    for split in ("train", "validation", "test"):
        ids = [i for i, s in splits.items() if s == split]
        col.update_many({"_id": {"$in": ids}}, {"$set": {"split": split}})
    col.create_index("split")
    print()
    afficher(col)


if __name__ == "__main__":
    main()
