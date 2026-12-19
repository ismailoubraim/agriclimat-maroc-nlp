"""
Deuxième version des jeux du module 2, faite APRÈS l'annotation (voir D25
dans reports/journal.md).

Pourquoi : avec les splits de creer_splits.py (version 1), le test ne
contient que des rss, donc seulement 9 pertinents, et la validation n'a aucun
rss pertinent. On garde ce test tel quel et on ajoute un second test tiré des
archives.

Nouveaux jeux (champ "split") :
- test_naturel : l'ancien "test", inchangé (120 rss, le flux réel) ;
- test_archive : ~15 % des articles d'archive (ciblée + aléatoire) ;
- validation   : ~15 % du reste (rss hors test + archive restante) ;
- train        : tout le reste.
Les deux tirages sont stratifiés par (type_source, étiquette) : chaque groupe
garde la même proportion dans chaque jeu. Graine fixe : le même corpus donne
toujours les mêmes jeux.

L'ancien split est copié dans "split_v1" pour la traçabilité. Le script
refuse de tourner si "split_v1" existe déjà : on ne refait pas les jeux une
seconde fois.

Usage :
    python scripts/refaire_splits.py --simulation   # affiche, n'écrit rien
    python scripts/refaire_splits.py
"""

import argparse
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.collect.db import get_collection  # noqa: E402

GRAINE = 42
PART_TEST_ARCHIVE = 0.15
PART_VALIDATION = 0.15
SPLITS = ("train", "validation", "test_naturel", "test_archive")
TYPES = ("rss", "archive_ciblee", "archive_aleatoire")


def tirer(articles: list[dict], part: float, rng: random.Random) -> set:
    """Tire ~part des articles dans chaque groupe (type_source, étiquette)."""
    groupes = {}
    for a in articles:
        cle = (a["type_source"], a["annotation"]["etiquette"])
        groupes.setdefault(cle, []).append(a)
    tires = set()
    # Groupes et articles triés (par URL) : le tirage ne dépend pas de
    # l'ordre renvoyé par MongoDB.
    for cle in sorted(groupes):
        groupe = sorted(groupes[cle], key=lambda a: a["url"])
        rng.shuffle(groupe)
        n = round(len(groupe) * part)
        tires.update(a["_id"] for a in groupe[:n])
    return tires


def repartir(articles: list[dict]) -> dict:
    """Renvoie {_id: nouveau split}."""
    rng = random.Random(GRAINE)
    splits = {a["_id"]: "test_naturel" for a in articles if a["split"] == "test"}
    reste = [a for a in articles if a["split"] != "test"]

    archive = [a for a in reste if a["type_source"] != "rss"]
    test_archive = tirer(archive, PART_TEST_ARCHIVE, rng)
    splits.update({i: "test_archive" for i in test_archive})

    reste = [a for a in reste if a["_id"] not in test_archive]
    validation = tirer(reste, PART_VALIDATION, rng)
    for a in reste:
        splits[a["_id"]] = "validation" if a["_id"] in validation else "train"
    return splits


def afficher(articles: list[dict], splits: dict) -> None:
    """Tableau pertinents / non pertinents par split et par type_source."""
    compte = Counter(
        (splits[a["_id"]], a["type_source"], a["annotation"]["etiquette"]) for a in articles
    )
    print(f"{'split':14}" + "".join(f"{t:>22}" for t in TYPES) + f"{'total':>20}")
    for s in SPLITS:
        cases, p_tot, n_tot = [], 0, 0
        for t in TYPES:
            p = compte[(s, t, "pertinent")]
            n = compte[(s, t, "non_pertinent")]
            p_tot, n_tot = p_tot + p, n_tot + n
            cases.append(f"{p} P / {n} NP")
        print(f"{s:14}" + "".join(f"{c:>22}" for c in cases) + f"{f'{p_tot} P / {n_tot} NP':>20}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Splits version 2 (module 2)")
    parser.add_argument("--simulation", action="store_true", help="afficher sans rien écrire")
    args = parser.parse_args()

    col = get_collection()
    if col.count_documents({"split_v1": {"$exists": True}}):
        print("Les splits version 2 existent déjà : rien n'est modifié.")
        return

    articles = list(col.find(
        {"split": {"$exists": True}},
        {"url": 1, "type_source": 1, "split": 1, "annotation.etiquette": 1},
    ))
    etiquettes = Counter(a.get("annotation", {}).get("etiquette") for a in articles)
    if set(etiquettes) - {"pertinent", "non_pertinent"}:
        print(f"Tous les articles doivent être pertinents ou non pertinents : {etiquettes}")
        return

    splits = repartir(articles)
    afficher(articles, splits)
    if args.simulation:
        return

    # 1. Copie de l'ancien split, 2. écriture du nouveau.
    col.update_many({"split": {"$exists": True}}, [{"$set": {"split_v1": "$split"}}])
    for s in SPLITS:
        ids = [i for i, v in splits.items() if v == s]
        col.update_many({"_id": {"$in": ids}}, {"$set": {"split": s}})
    print("\nSplits écrits ; l'ancien split est dans split_v1.")


if __name__ == "__main__":
    main()
