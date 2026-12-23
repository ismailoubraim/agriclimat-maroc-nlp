"""
Module 3 : type d'événement. Compare trois modèles sur les jeux split_m3
(data/annotated/types_*.jsonl, voir scripts/exporter_annotations.py) :

1. catégorie majoritaire du train (plancher à dépasser) ;
2. TF-IDF + régression logistique, C choisi sur la validation ;
3. zero-shot NLI (mDeBERTa XNLI) : aucun entraînement ; le modèle dit si le
   texte « implique » la phrase décrivant chaque catégorie. La formulation des
   phrases est choisie sur la validation.

Le meilleur modèle est choisi sur le F1 macro de la VALIDATION (moyenne des F1
des catégories : chaque catégorie compte autant). Le test ne sert qu'à la fin.
Une catégorie avec moins de 5 exemples dans le train (« autre ») ne peut pas
être apprise : elle est retirée de l'entraînement.

Sorties : models/types_tfidf_lr.joblib, reports/resultats_types.md,
data/predictions/types_{validation,test}.jsonl.

Usage :
    python scripts/entrainer_types.py
"""

import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.classification.baseline import preparer_texte  # noqa: E402
from src.preprocessing.normalisation import normaliser  # noqa: E402

DOSSIER = RACINE / "data" / "annotated"
CHEMIN_MODELE = RACINE / "models" / "types_tfidf_lr.joblib"
CHEMIN_RAPPORT = RACINE / "reports" / "resultats_types.md"
MODELE_NLI = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"
VALEURS_C = [0.1, 0.3, 1, 3, 10, 30, 100]
MIN_EXEMPLES = 5

# Deux formulations essayées sur la validation (une phrase par catégorie).
FORMULATIONS = {
    "courte": ("Cet article parle de {}.", {
        "meteo_inondations": "la météo ou d'inondations",
        "secheresse_ressources": "la sécheresse ou du niveau des barrages",
        "infrastructures_eau": "la construction d'ouvrages d'eau",
        "production_agricole": "la production agricole ou de l'élevage",
        "marches_prix": "prix ou d'exportations agricoles",
        "politiques_aides": "politique publique agricole ou de l'eau"}),
    "détaillée": ("Le sujet principal est {}.", {
        "meteo_inondations": "un épisode météo : pluie, neige, vent, chaleur ou inondations",
        "secheresse_ressources": "l'état des réserves d'eau : barrages, nappes, sécheresse",
        "infrastructures_eau": "un projet de barrage, de dessalement ou d'eau potable",
        "production_agricole": "la campagne agricole, les cultures ou les troupeaux",
        "marches_prix": "le prix, l'exportation ou l'importation de produits agricoles",
        "politiques_aides": "une stratégie, une loi ou un financement public de l'agriculture ou de l'eau"}),
}


def charger(split: str) -> list[dict]:
    with (DOSSIER / f"types_{split}.jsonl").open(encoding="utf-8") as f:
        articles = [json.loads(ligne) for ligne in f]
    for a, t in zip(articles, normaliser([a["titre_propre"] for a in articles])):
        a["texte"] = preparer_texte(t, a["texte_normalise"])
    return articles


def creer_modele(c: float) -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_df=0.9, sublinear_tf=True)),
        ("lr", LogisticRegression(C=c, class_weight="balanced", max_iter=5000)),
    ])


def f1_macro(vrai, pred) -> float:
    """F1 macro sur les catégories présentes dans les étiquettes de référence."""
    return f1_score(vrai, pred, labels=sorted(set(vrai)), average="macro", zero_division=0)


def predire_nli(pipe, articles, formulation) -> list[str]:
    """Titre + début du texte (800 caractères : le guide classe sur le titre et le début)."""
    modele_phrase, phrases = FORMULATIONS[formulation]
    inverse = {v: k for k, v in phrases.items()}
    textes = [f"{a['titre_propre']}. {a['texte_propre'][:800]}" for a in articles]
    sorties = pipe(textes, list(inverse), hypothesis_template=modele_phrase, batch_size=8)
    return [inverse[s["labels"][0]] for s in sorties]


def main() -> None:
    donnees = {s: charger(s) for s in ("train", "validation", "test")}
    y = {s: [a["etiquette"] for a in donnees[s]] for s in donnees}
    effectifs = Counter(y["train"])
    appris = [a for a in donnees["train"] if effectifs[a["etiquette"]] >= MIN_EXEMPLES]

    # 1. Catégorie majoritaire.
    majoritaire = effectifs.most_common(1)[0][0]
    pred = {"majoritaire": {s: [majoritaire] * len(y[s]) for s in ("validation", "test")}}

    # 2. TF-IDF + LR : C choisi sur la validation (égalité : le plus petit C).
    essais = []
    for c in VALEURS_C:
        m = creer_modele(c).fit([a["texte"] for a in appris], [a["etiquette"] for a in appris])
        p = m.predict([a["texte"] for a in donnees["validation"]])
        essais.append((f1_macro(y["validation"], p), c, m))
    f1_c, c, modele = max(essais, key=lambda e: (round(e[0], 6), -e[1]))
    pred["TF-IDF + LR"] = {s: modele.predict([a["texte"] for a in donnees[s]]).tolist()
                           for s in ("validation", "test")}

    # 3. Zero-shot NLI : formulation choisie sur la validation.
    import torch
    from transformers import pipeline
    # float32 : le modèle est distribué en demi-précision, très lente sur CPU.
    nli = pipeline("zero-shot-classification", model=MODELE_NLI, device=-1, dtype=torch.float32)
    essais_nli = {f: predire_nli(nli, donnees["validation"], f) for f in FORMULATIONS}
    formulation = max(essais_nli, key=lambda f: f1_macro(y["validation"], essais_nli[f]))
    pred["zero-shot NLI"] = {"validation": essais_nli[formulation],
                             "test": predire_nli(nli, donnees["test"], formulation)}

    meilleur = max(pred, key=lambda m: f1_macro(y["validation"], pred[m]["validation"]))
    joblib.dump({"modele": modele, "C": c, "version": f"types_tfidf_lr C={c}", "retenu": meilleur,
                 "date": date.today().isoformat()}, CHEMIN_MODELE)

    # --- Rapport ---
    r = ["# Résultats du module 3 : type d'événement", "",
         f"Généré par `scripts/entrainer_types.py` le {date.today():%d/%m/%Y}.", "",
         f"Articles : train {len(y['train'])}, validation {len(y['validation'])}, "
         f"test {len(y['test'])}. Un même événement est dans un seul jeu (`split_m3`).", "",
         f"- C retenu : **{c}** (F1 macro validation {f1_c:.2f}). Autres valeurs : "
         + ", ".join(f"C={cc} : {f:.2f}" for f, cc, _ in essais) + ".",
         f"- Formulation zero-shot retenue : **{formulation}** ("
         + ", ".join(f"{f} : {f1_macro(y['validation'], p):.2f}" for f, p in essais_nli.items()) + ").",
         f"- **Modèle retenu sur la validation : {meilleur}.**", "",
         "| modèle | F1 macro validation | exactitude validation | F1 macro test | exactitude test |",
         "|---|---:|---:|---:|---:|"]
    for m, p in pred.items():
        r.append(f"| {m} | " + " | ".join(
            f"{f(y[s], p[s]):.2f}" for s in ("validation", "test") for f in (f1_macro, accuracy_score)) + " |")
    # Incertitude : intervalle à 95 % de l'exactitude du modèle retenu (bootstrap).
    juste = np.array([a == b for a, b in zip(y["test"], pred[meilleur]["test"])])
    rng = np.random.default_rng(42)
    tirages = [rng.choice(juste, len(juste)).mean() for _ in range(2000)]
    r += ["", f"Intervalle à 95 % de l'exactitude de « {meilleur} » sur le test (bootstrap) : "
          f"{np.percentile(tirages, 2.5):.2f} – {np.percentile(tirages, 97.5):.2f}.", ""]
    classes = sorted(set(y["test"]))
    for m in ("TF-IDF + LR", "zero-shot NLI"):
        d = classification_report(y["test"], pred[m]["test"], labels=classes, output_dict=True, zero_division=0)
        r += [f"## {m} : test, par catégorie", "", "| catégorie | articles | précision | rappel | F1 |",
              "|---|---:|---:|---:|---:|"]
        r += [f"| {k} | {int(d[k]['support'])} | {d[k]['precision']:.2f} | {d[k]['recall']:.2f} | "
              f"{d[k]['f1-score']:.2f} |" for k in classes] + [""]
    mat = confusion_matrix(y["test"], pred[meilleur]["test"], labels=classes)
    r += [f"## Matrice de confusion ({meilleur}, test ; lignes : référence)", "",
          "| | " + " | ".join(classes) + " |", "|---|" + "---:|" * len(classes)]
    r += [f"| {k} | " + " | ".join(map(str, ligne)) + " |" for k, ligne in zip(classes, mat)]
    r += ["", f"## Erreurs du modèle retenu ({meilleur}, test)", "", "| titre | référence | prédiction |", "|---|---|---|"]
    r += [f"| {a['titre_propre'].replace('|', '/')} | {v} | {p} |"
          for a, v, p in zip(donnees["test"], y["test"], pred[meilleur]["test"]) if v != p]
    CHEMIN_RAPPORT.write_text("\n".join(r) + "\n", encoding="utf-8")

    for s in ("validation", "test"):
        with (RACINE / "data" / "predictions" / f"types_{s}.jsonl").open("w", encoding="utf-8") as f:
            for i, a in enumerate(donnees[s]):
                f.write(json.dumps({"id": a["id"], "etiquette": y[s][i],
                                    **{m: pred[m][s][i] for m in pred}}, ensure_ascii=False) + "\n")
    print("\n".join(r[:28]))


if __name__ == "__main__":
    main()
