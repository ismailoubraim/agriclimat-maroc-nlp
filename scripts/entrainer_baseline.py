"""
Baselines de pertinence (module 2), entraînées et évaluées en local à partir
des fichiers de data/annotated/ (voir scripts/exporter_annotations.py).

Deux modèles :
1. Règle par mots-clés : pertinent si le texte contient un mot du thème
   (src/classification/baseline.py). Rien n'est appris.
2. TF-IDF + régression logistique (class_weight="balanced"). L'hyperparamètre
   C et le seuil de décision sont choisis sur la VALIDATION uniquement ; les
   deux jeux de test ne servent qu'à la fin, une seule fois.

Entrée : titre_propre normalisé + texte_normalise. type_source et source ne servent
QU'À l'évaluation par groupe (D8, D25).

Sorties :
- models/baseline_tfidf_lr.joblib : le modèle, le seuil et C ;
- reports/resultats_baseline.md : scores, matrices de confusion, scores par
  type de source et par site, mots influents, erreurs du test, sur
  test_naturel, test_naturel_2, leur réunion et test_archive ;
- data/predictions/baseline_{validation,test_naturel,test_naturel_2,test_archive}.jsonl :
  probabilité et prédiction par article, pour scripts/comparer_modeles.py.

Usage :
    python scripts/entrainer_baseline.py
"""

import json
import sys
from datetime import date
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.classification.baseline import preparer_texte, regle_mots_cles  # noqa: E402
from src.classification.evaluation import (  # noqa: E402
    JEUX_EVALUES, SEUILS, TESTS, ajouter_reunion, ligne_scores, par_groupe, scores,
    tableau_erreurs, tableau_matrice)
from src.preprocessing.normalisation import normaliser  # noqa: E402

DOSSIER = RACINE / "data" / "annotated"
CHEMIN_MODELE = RACINE / "models" / "baseline_tfidf_lr.joblib"
CHEMIN_RAPPORT = RACINE / "reports" / "resultats_baseline.md"
# Prédictions (une ligne par article), lues par scripts/comparer_modeles.py.
DOSSIER_PREDICTIONS = RACINE / "data" / "predictions"

VALEURS_C = [0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100]
# Noms de médias et formules de reprise (lemmes), pour le contrôle du style.
MOTS_SITES = ["agrimaroc", "le360", "hespress", "telquel", "medias24", "snrtnews",
              "leseco", "challenge", "yabiladi", "map", "quotidien", "assabah",
              "lire", "vidéo"]


def charger(split: str) -> list[dict]:
    """Lit un fichier JSON Lines et prépare le texte donné aux modèles."""
    with (DOSSIER / f"{split}.jsonl").open(encoding="utf-8") as f:
        articles = [json.loads(ligne) for ligne in f]
    titres = normaliser([a["titre_propre"] for a in articles])
    for a, t in zip(articles, titres):
        a["texte"] = preparer_texte(t, a["texte_normalise"])
        a["y"] = int(a["etiquette"] == "pertinent")
    return articles


def creer_modele(c: float) -> Pipeline:
    """TF-IDF (mots et paires de mots) + régression logistique."""
    return Pipeline([
        # Réglages fixés à l'avance (pas choisis sur les données) :
        # min_df=2 ignore les mots vus dans un seul article (bruit, fautes) ;
        # max_df=0.9 ignore les mots présents presque partout ;
        # sublinear_tf atténue l'effet d'un mot répété beaucoup de fois.
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_df=0.9,
                                  sublinear_tf=True)),
        # class_weight="balanced" : chaque classe pèse autant, même si l'une
        # est plus rare.
        ("lr", LogisticRegression(C=c, class_weight="balanced", max_iter=5000)),
    ])


def choisir_c_et_seuil(train, validation):
    """Essaie chaque C et chaque seuil ; garde le meilleur F1 sur validation."""
    essais = []
    for c in VALEURS_C:
        modele = creer_modele(c).fit([a["texte"] for a in train], [a["y"] for a in train])
        proba = modele.predict_proba([a["texte"] for a in validation])[:, 1]
        for s in SEUILS:
            f1 = scores([a["y"] for a in validation], (proba >= s).astype(int))["f1"]
            essais.append((f1, c, s))
    # En cas d'égalité : le plus petit C (modèle le plus simple), puis le
    # seuil le plus proche de 0,5.
    meilleur = max(essais, key=lambda e: (round(e[0], 6), -e[1], -abs(e[2] - 0.5)))
    return meilleur, essais


def main() -> None:
    donnees = {s: charger(s) for s in ("train", "validation") + TESTS}
    # Réunion des deux tests « flux réel » (test_naturel + test_naturel_2).
    ajouter_reunion(donnees)
    train, validation = donnees["train"], donnees["validation"]
    r = []  # lignes du rapport

    # 1. Règle par mots-clés.
    pred_regle = {s: [int(regle_mots_cles(a["texte"])) for a in donnees[s]]
                  for s in ("validation",) + JEUX_EVALUES}

    # 2. TF-IDF + régression logistique : choix de C et du seuil.
    (f1_val, c, seuil), essais = choisir_c_et_seuil(train, validation)
    modele = creer_modele(c).fit([a["texte"] for a in train], [a["y"] for a in train])
    proba = {s: modele.predict_proba([a["texte"] for a in donnees[s]])[:, 1]
             for s in ("validation",) + JEUX_EVALUES}
    pred_lr = {s: (proba[s] >= seuil).astype(int).tolist() for s in proba}

    CHEMIN_MODELE.parent.mkdir(exist_ok=True)
    joblib.dump({"modele": modele, "seuil": seuil, "C": c,
                 "entree": "titre_propre normalisé + texte_normalise (preparer_texte)",
                 "date": date.today().isoformat()}, CHEMIN_MODELE)

    # --- Rapport ---
    r += ["# Résultats des baselines de pertinence (module 2)", "",
          f"Généré par `scripts/entrainer_baseline.py` le {date.today():%d/%m/%Y}, à partir de "
          "`data/annotated/`. Relancer le script réécrit ce fichier.", "",
          "- **Entrée** : `titre_propre` normalisé + `texte_normalise`. `type_source` et `source` "
          "ne servent qu'à l'évaluation par groupe (D8, D25).",
          "- **Règle par mots-clés** : pertinent si le texte contient au moins un mot de "
          "`MOTS_THEME` (`src/classification/baseline.py`). Rien n'est appris.",
          "- **TF-IDF + régression logistique** : mots et paires de mots, "
          "`class_weight=\"balanced\"`. C et le seuil sont choisis sur la validation "
          "seulement (meilleur F1 de la classe pertinente).", "",
          f"Articles : train {len(train)}, validation {len(validation)}, "
          + ", ".join(f"{s} {len(donnees[s])}" for s in TESTS) + ".", "",
          "## 1. Choix sur la validation", "",
          f"- C retenu : **{c}**, seuil retenu : **{seuil}** (F1 validation {f1_val:.2f}).",
          "- Meilleur F1 sur la validation pour chaque C (tous seuils confondus) :", "",
          "| C | meilleur F1 | seuil |", "|---:|---:|---:|"]
    for cv in VALEURS_C:
        f, _, s = max((e for e in essais if e[1] == cv), key=lambda e: e[0])
        r.append(f"| {cv} | {f:.2f} | {s} |")
    r += ["", "La validation ne compte que 69 articles : ce choix reste approximatif.", ""]

    r += ["## 2. Scores globaux (classe pertinente)", "",
          "| jeu · modèle | articles | pertinents | précision | rappel | F1 |",
          "|---|---:|---:|---:|---:|---:|"]
    for s in ("validation",) + JEUX_EVALUES:
        yv = [a["y"] for a in donnees[s]]
        r.append(ligne_scores(f"{s} · mots-clés", scores(yv, pred_regle[s])))
        r.append(ligne_scores(f"{s} · TF-IDF + LR", scores(yv, pred_lr[s])))
    r.append("")

    r += ["## 3. Matrices de confusion (tests)", ""]
    for s in JEUX_EVALUES:
        yv = [a["y"] for a in donnees[s]]
        for nom, pred in (("mots-clés", pred_regle[s]), ("TF-IDF + LR", pred_lr[s])):
            r += [f"**{s} · {nom}**", ""] + tableau_matrice(scores(yv, pred)) + [""]

    r += ["## 4. Scores par type de source et par site (D25)", ""]
    for s in JEUX_EVALUES:
        for nom, pred in (("mots-clés", pred_regle[s]), ("TF-IDF + LR", pred_lr[s])):
            r += [f"**{s} · {nom}**", ""] + par_groupe(donnees[s], pred, "type_source") + [""]
            r += par_groupe(donnees[s], pred, "source") + [""]

    r += ["## 5. Mots les plus influents (TF-IDF + LR)", "",
          "Coefficients de la régression : un coefficient positif pousse vers "
          "« pertinent », un négatif vers « non pertinent ».", ""]
    noms = modele.named_steps["tfidf"].get_feature_names_out()
    coef = modele.named_steps["lr"].coef_[0]
    ordre = np.argsort(coef)
    r += ["| rang | vers pertinent | coef. | vers non pertinent | coef. |", "|---:|---|---:|---|---:|"]
    for i in range(20):
        hp, hn = ordre[-1 - i], ordre[i]
        r.append(f"| {i + 1} | {noms[hp]} | {coef[hp]:.2f} | {noms[hn]} | {coef[hn]:.2f} |")
    r.append("")

    # Contrôle du style : un mot propre à un site (nom du média, formule de
    # reprise) ne devrait pas peser. S'il pèse, le modèle apprend en partie
    # la provenance au lieu du sujet.
    index = modele.named_steps["tfidf"].vocabulary_
    r += ["**Mots liés aux sites** (coefficient, « absent » s'il n'est pas dans le "
          "vocabulaire) :", "",
          ", ".join(f"`{m}` {coef[index[m]]:.2f}" if m in index else f"`{m}` absent"
                    for m in MOTS_SITES), ""]

    r += ["## 6. Erreurs sur les tests (TF-IDF + LR)", "",
          "Étiquette = annotation de référence ; proba = probabilité « pertinent » du modèle "
          f"(seuil {seuil}). Le site est indiqué pour l'analyse, le modèle ne le voit pas.", ""]
    for s in TESTS:
        r += [f"**{s}**", ""] + tableau_erreurs(donnees[s], proba[s], pred_lr[s], seuil)
        r.append("")

    CHEMIN_RAPPORT.write_text("\n".join(r), encoding="utf-8")

    # Prédictions de la baseline TF-IDF + LR, pour la comparaison avec CamemBERT.
    DOSSIER_PREDICTIONS.mkdir(parents=True, exist_ok=True)
    for s in ("validation",) + TESTS:
        with (DOSSIER_PREDICTIONS / f"baseline_{s}.jsonl").open("w", encoding="utf-8") as f:
            for a, p, yp in zip(donnees[s], proba[s], pred_lr[s]):
                f.write(json.dumps({"id": a["id"], "proba": round(float(p), 4),
                                    "pred": int(yp)}) + "\n")
    print(f"C={c} seuil={seuil} F1 validation={f1_val:.2f}")
    for s in JEUX_EVALUES:
        yv = [a["y"] for a in donnees[s]]
        for nom, pred in (("mots-clés", pred_regle[s]), ("TF-IDF+LR", pred_lr[s])):
            sc = scores(yv, pred)
            print(f"{s:19} {nom:10} P={sc['precision']:.2f} R={sc['rappel']:.2f} F1={sc['f1']:.2f}")
    print(f"Modèle : {CHEMIN_MODELE.relative_to(RACINE)} ; rapport : {CHEMIN_RAPPORT.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
