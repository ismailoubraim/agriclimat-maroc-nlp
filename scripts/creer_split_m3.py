"""
Jeux train / validation / test du module 3 (champ "split_m3").

Règle : un même événement reste dans un seul jeu. Beaucoup d'articles racontent
la même chose sans être des copies (même bulletin d'alerte, même accord
commercial, même séance au Parlement) : les répartir entre train et test
donnerait un score trop optimiste.

1. Regroupement : deux articles publiés à 5 jours d'écart au plus et dont les
   textes se ressemblent (similarité cosinus TF-IDF >= 0,30) parlent du même
   événement ; les paires forment des groupes ("groupe_evenement").
2. Répartition des groupes entiers : environ 60 % train, 15 % validation,
   25 % test (graine 42). Parmi les plis possibles, on prend celui dont les
   proportions par catégorie sont les plus proches de l'ensemble.

Les splits du module 2 (champ "split") ne sont ni lus ni modifiés. Un article
qui a déjà un split_m3 le garde : le script est relançable, et les articles
annotés plus tard peuvent aller dans train sans toucher au test.

Usage :
    python scripts/creer_split_m3.py [--simulation]
"""

import argparse
import sys
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import StratifiedGroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.collect.db import get_collection  # noqa: E402

GRAINE = 42
FENETRE = timedelta(days=5)
SEUIL_SIMILARITE = 0.30


def grouper(articles: list[dict]) -> list[int]:
    """Numéro de groupe de chaque article (même événement = même numéro)."""
    textes = [f"{a['titre_propre']} {a.get('texte_normalise', '')}" for a in articles]
    x = TfidfVectorizer(min_df=2, max_df=0.5, sublinear_tf=True).fit_transform(textes)
    sim = (x @ x.T).toarray()  # vecteurs normés : produit = cosinus
    groupe = list(range(len(articles)))
    for i in range(len(articles)):
        for j in range(i):
            ecart = abs(articles[i]["date_publication"] - articles[j]["date_publication"])
            if ecart <= FENETRE and sim[i, j] >= SEUIL_SIMILARITE:
                ancien, nouveau = groupe[i], groupe[j]
                groupe = [nouveau if g == ancien else g for g in groupe]
    return groupe


def meilleur_pli(categories: list[str], groupes: list[int], n: int) -> set[int]:
    """Pli (parmi n) dont la répartition par catégorie est la plus proche de l'ensemble."""
    total = Counter(categories)
    plis = StratifiedGroupKFold(n_splits=n, shuffle=True, random_state=GRAINE)

    def ecart(pli) -> float:
        compte = Counter(categories[i] for i in pli)
        return sum(abs(compte[c] - total[c] / n) / (total[c] / n) for c in total)

    return set(min((pli for _, pli in plis.split(categories, categories, groupes)), key=ecart).tolist())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--simulation", action="store_true", help="afficher sans écrire")
    args = parser.parse_args()

    col = get_collection()
    articles = list(col.find({"type_evenement": {"$exists": True}}).sort("url", 1))
    if any("split_m3" in a for a in articles):
        print("split_m3 existe déjà : rien n'est modifié.")
        return

    categories = [a["type_evenement"]["categorie"] for a in articles]
    groupes = grouper(articles)
    # Un pli sur 4 = 25 % pour le test, puis un pli sur 5 du reste = validation.
    split = ["train"] * len(articles)
    test = meilleur_pli(categories, groupes, 4)
    reste = [i for i in range(len(articles)) if i not in test]
    val = meilleur_pli([categories[i] for i in reste], [groupes[i] for i in reste], 5)
    for i in test:
        split[i] = "test"
    for k in val:
        split[reste[k]] = "validation"

    # Affichage des groupes, pour les relire.
    membres = defaultdict(list)
    for a, g, s in zip(articles, groupes, split):
        membres[g].append((s, a["titre_propre"][:85]))
    gros = sorted((m for m in membres.values() if len(m) > 1), key=len, reverse=True)
    print(f"{len(articles)} articles, {len(membres)} événements, dont {len(gros)} à plusieurs articles")
    for m in gros:
        assert len({s for s, _ in m}) == 1  # un événement = un seul jeu
        print(f"  [{m[0][0]}] " + " || ".join(t for _, t in m))
    compte = Counter(zip(categories, split))
    for c in sorted(set(categories)):
        print(f"{c:24}" + "".join(f"{s} {compte[(c, s)]:4}   " for s in ("train", "validation", "test")))
    print(Counter(split))

    if args.simulation:
        return
    for a, g, s in zip(articles, groupes, split):
        col.update_one({"_id": a["_id"]}, {"$set": {"split_m3": s, "groupe_evenement": g}})


if __name__ == "__main__":
    main()
