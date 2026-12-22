"""
Évaluation commune des classifieurs de pertinence (module 2).

Utilisé par la baseline (scripts/entrainer_baseline.py), par le notebook
CamemBERT (notebooks/02_camembert_pertinence.ipynb, sur Colab) et par la
comparaison des deux (scripts/comparer_modeles.py) : les scores sont ainsi
calculés exactement de la même façon pour tous les modèles.

Ce module ne dépend que de numpy et scikit-learn (pas de MongoDB, pas de
spaCy) : il s'importe aussi sur Colab.

Règle d'évaluation (D25) : toujours donner, en plus du score global, les
scores par type_source et par site. type_source et source ne servent
qu'à cela, jamais de caractéristiques (D8).
"""

from collections import defaultdict

import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

# Seuils essayés sur la validation : 0,05, 0,10, ..., 0,95.
SEUILS = [round(s, 2) for s in np.arange(0.05, 0.96, 0.05)]

# Jeux de test (fichiers de data/annotated/, D25 et D32), et réunion des deux
# tests « flux réel » : 370 articles, dont 30 pertinents, au lieu de 120.
TESTS = ("test_naturel", "test_naturel_2", "test_archive")
REUNION = "test_naturel_reunis"
JEUX_EVALUES = ("test_naturel", "test_naturel_2", REUNION, "test_archive")


def ajouter_reunion(jeux: dict) -> dict:
    """Ajoute à {jeu: liste} la réunion test_naturel + test_naturel_2 (même ordre)."""
    jeux[REUNION] = list(jeux["test_naturel"]) + list(jeux["test_naturel_2"])
    return jeux


def scores(y_vrai, y_pred) -> dict:
    """Précision, rappel, F1 de la classe pertinente (1), et matrice de confusion."""
    p, r, f, _ = precision_recall_fscore_support(
        y_vrai, y_pred, pos_label=1, average="binary", zero_division=0)
    m = confusion_matrix(y_vrai, y_pred, labels=[1, 0])
    return {"precision": p, "rappel": r, "f1": f, "matrice": m, "n": len(y_vrai),
            "n_pertinents": int(sum(y_vrai))}


def choisir_seuil(y_vrai, proba) -> tuple[float, float]:
    """Seuil qui donne le meilleur F1 (en cas d'égalité : le plus proche de 0,5)."""
    proba = np.asarray(proba)
    essais = [(scores(y_vrai, (proba >= s).astype(int))["f1"], s) for s in SEUILS]
    f1, seuil = max(essais, key=lambda e: (round(e[0], 6), -abs(e[1] - 0.5)))
    return seuil, f1


# --- Mise en forme Markdown -------------------------------------------------

def ligne_scores(nom: str, s: dict) -> str:
    """Ligne d'un tableau : articles, pertinents, précision, rappel, F1."""
    return (f"| {nom} | {s['n']} | {s['n_pertinents']} | {s['precision']:.2f} | "
            f"{s['rappel']:.2f} | {s['f1']:.2f} |")


def tableau_matrice(s: dict) -> list[str]:
    """Matrice de confusion (lignes : vérité, colonnes : prédiction)."""
    m = s["matrice"]
    return [
        "| | prédit pertinent | prédit non pertinent |",
        "|---|---:|---:|",
        f"| vrai pertinent | {m[0][0]} | {m[0][1]} |",
        f"| vrai non pertinent | {m[1][0]} | {m[1][1]} |",
    ]


def par_groupe(articles: list[dict], pred, champ: str) -> list[str]:
    """
    Scores séparés par valeur d'un champ ("type_source" ou "source").
    Chaque article doit avoir le champ demandé et "y" (1 = pertinent).
    """
    groupes = defaultdict(list)
    for a, p in zip(articles, pred):
        groupes[a[champ]].append((a["y"], int(p)))
    lignes = [f"| {champ} | articles | pertinents | précision | rappel | F1 | "
              "faux positifs | faux négatifs |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for g in sorted(groupes):
        yv = [y for y, _ in groupes[g]]
        yp = [p for _, p in groupes[g]]
        s = scores(yv, yp)
        fp = sum(1 for y, p in groupes[g] if p == 1 and y == 0)
        fn = sum(1 for y, p in groupes[g] if p == 0 and y == 1)
        # Sans pertinent dans le groupe, rappel et F1 n'ont pas de sens ; sans
        # article prédit pertinent, la précision non plus.
        rf = f"{s['rappel']:.2f} | {s['f1']:.2f}" if s["n_pertinents"] else "– | –"
        prec = f"{s['precision']:.2f}" if (s["matrice"][0][0] + fp) else "–"
        lignes.append(f"| {g} | {s['n']} | {s['n_pertinents']} | {prec} | {rf} | {fp} | {fn} |")
    return lignes


def tableau_erreurs(articles: list[dict], proba, pred, seuil: float) -> list[str]:
    """Faux positifs et faux négatifs, triés par probabilité décroissante."""
    lignes = ["| type | titre | étiquette | proba | site |", "|---|---|---|---:|---|"]
    erreurs = [(a, p) for a, p, yp in zip(articles, proba, pred) if int(yp) != a["y"]]
    for a, p in sorted(erreurs, key=lambda e: -e[1]):
        typ = "faux positif" if a["y"] == 0 else "faux négatif"
        titre = a["titre_propre"].replace("|", "/")
        lignes.append(f"| {typ} | {titre} | {a['etiquette']} | {p:.2f} | {a['source']} |")
    if not erreurs:
        lignes.append("| – | aucune erreur | | | |")
    return lignes
