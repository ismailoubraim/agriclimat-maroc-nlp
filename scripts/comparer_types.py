"""
Module 3 : compare CamemBERT (notebook 03, trois graines) et TF-IDF +
régression logistique sur le même test, puis applique la règle d'adoption
fixée AVANT la comparaison :

    CamemBERT est adopté si son F1 macro moyen sur le test dépasse 0,75 ET si
    la graine choisie sur la validation a raison plus souvent que TF-IDF dans
    leurs désaccords. Sinon, TF-IDF est gardé.

Le script explique aussi l'écart de TF-IDF entre validation et test, vérifie si
une probabilité basse annonce une erreur, et choisit sur la VALIDATION le seuil
sous lequel l'article est marqué « incertain ».

Sorties : reports/comparaison_types.md et config/modele_types.json (modèle
retenu et seuil, lu par classer_types.py et le dashboard).

Usage :
    python scripts/comparer_types.py
"""

import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from scripts.entrainer_types import MIN_EXEMPLES, charger, creer_modele, f1_macro  # noqa: E402
from src.classification.types_camembert import charger_camembert_types, probas_camembert_types  # noqa: E402
from src.collect.db import get_collection  # noqa: E402

DOSSIER = RACINE / "data" / "predictions" / "types"
CHEMIN_RAPPORT = RACINE / "reports" / "comparaison_types.md"
CHEMIN_DECISION = RACINE / "config" / "modele_types.json"
F1_A_DEPASSER = 0.75


def lire_camembert(jeu: str, articles: list[dict]) -> dict[int, list[str]]:
    """{graine: prédictions dans l'ordre des articles}, après contrôle du fichier."""
    lignes = [json.loads(x) for x in (DOSSIER / f"camembert_types_{jeu}.jsonl").open(encoding="utf-8")]
    par_graine = {}
    for x in lignes:
        par_graine.setdefault(x["graine"], {})[x["id"]] = x
    for g, d in par_graine.items():
        assert set(d) == {a["id"] for a in articles}, f"graine {g}, {jeu} : articles différents de l'export"
        assert all(d[a["id"]]["etiquette"] == a["etiquette"] for a in articles), f"graine {g} : étiquettes différentes"
    return {g: [d[a["id"]]["pred"] for a in articles] for g, d in sorted(par_graine.items())}


def moyenne(valeurs) -> str:
    return f"{np.mean(valeurs):.2f} ± {np.std(valeurs, ddof=1):.2f}"


def choisir_seuil(proba: np.ndarray, juste: np.ndarray) -> float:
    """
    Seuil « incertain » choisi sur la validation : celui qui sépare le mieux
    erreurs et bonnes réponses (part d'erreurs signalées moins part de bonnes
    réponses signalées à tort).
    """
    candidats = np.round(np.arange(0.10, 1.00, 0.01), 2)
    gain = [(proba[~juste] < s).mean() - (proba[juste] < s).mean() for s in candidats]
    return float(candidats[int(np.argmax(gain))])


def main() -> None:
    donnees = {j: charger(j) for j in ("train", "validation", "test")}
    y = {j: np.array([a["etiquette"] for a in donnees[j]]) for j in donnees}
    cam = {j: lire_camembert(j, donnees[j]) for j in ("validation", "test")}
    base = joblib.load(RACINE / "models" / "types_tfidf_lr.joblib")
    proba_tf = {j: base["modele"].predict_proba([a["texte"] for a in donnees[j]]) for j in ("validation", "test")}
    tf = {j: base["modele"].classes_[p.argmax(1)] for j, p in proba_tf.items()}

    # Modèle de la graine retenue : on refait ses prédictions en local pour
    # vérifier la copie, et pour avoir les probabilités (absentes des fichiers).
    modele = charger_camembert_types()
    graine = modele["graine"]
    proba_cam = {j: probas_camembert_types(modele, donnees[j]) for j in ("validation", "test")}
    classes_cam = np.array(modele["classes"])
    ecarts = {j: int((classes_cam[proba_cam[j].argmax(1)] != np.array(cam[j][graine])).sum()) for j in proba_cam}

    f1 = {j: [f1_macro(y[j], p) for p in cam[j].values()] for j in cam}
    r = ["# Types d'événement : CamemBERT ou TF-IDF ?", "",
         f"Généré par `scripts/comparer_types.py` le {date.today():%d/%m/%Y}. Même test pour les deux "
         f"({len(y['test'])} articles).", "",
         f"Contrôle de la copie : les prédictions du modèle local (graine {graine}) diffèrent de celles de Colab sur "
         f"{ecarts['validation']} article(s) de validation et {ecarts['test']} de test.", "",
         "| modèle | F1 macro validation | F1 macro test | exactitude test |", "|---|---:|---:|---:|",
         f"| TF-IDF + LR | {f1_macro(y['validation'], tf['validation']):.2f} | {f1_macro(y['test'], tf['test']):.2f} | "
         f"{accuracy_score(y['test'], tf['test']):.2f} |",
         f"| CamemBERT, moyenne de {len(cam['test'])} graines | {moyenne(f1['validation'])} | {moyenne(f1['test'])} | "
         f"{moyenne([accuracy_score(y['test'], p) for p in cam['test'].values()])} |"]
    for g in cam["test"]:
        r.append(f"| CamemBERT, graine {g}{' (choisie sur validation)' if g == graine else ''} | "
                 f"{f1_macro(y['validation'], cam['validation'][g]):.2f} | {f1_macro(y['test'], cam['test'][g]):.2f} | "
                 f"{accuracy_score(y['test'], cam['test'][g]):.2f} |")

    # Par catégorie.
    choisi = np.array(cam["test"][graine])
    classes = sorted(set(y["test"]))
    f = {n: f1_score(y["test"], p, labels=classes, average=None, zero_division=0)
         for n, p in [("tf", tf["test"]), ("choisi", choisi)] + list(cam["test"].items())}
    r += ["", "## F1 par catégorie (test)", "",
          f"| catégorie | articles | TF-IDF | CamemBERT (moyenne) | CamemBERT (graine {graine}) |", "|---|---:|---:|---:|---:|"]
    r += [f"| {c} | {(y['test'] == c).sum()} | {f['tf'][i]:.2f} | {moyenne([f[g][i] for g in cam['test']])} | "
          f"{f['choisi'][i]:.2f} |" for i, c in enumerate(classes)]

    # Archive et flux. Le F1 macro ne porte que sur les catégories présentes.
    from bson import ObjectId
    origine = {str(d["_id"]): "flux" if d["type_source"] == "rss" else "archive" for d in get_collection().find(
        {"_id": {"$in": [ObjectId(a["id"]) for a in donnees["test"]]}}, {"type_source": 1})}
    ou = np.array([origine[a["id"]] for a in donnees["test"]])
    r += ["", "## Archive et flux (test)", "",
          "| origine | articles | TF-IDF : exactitude | F1 macro | CamemBERT (moyenne) : exactitude | F1 macro | "
          f"graine {graine} : exactitude | F1 macro |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for o in ("archive", "flux"):
        m = ou == o
        preds = [np.array(p)[m] for p in cam["test"].values()]
        r.append(f"| {o} | {m.sum()} | {accuracy_score(y['test'][m], tf['test'][m]):.2f} | {f1_macro(y['test'][m], tf['test'][m]):.2f} | "
                 f"{moyenne([accuracy_score(y['test'][m], p) for p in preds])} | {moyenne([f1_macro(y['test'][m], p) for p in preds])} | "
                 f"{accuracy_score(y['test'][m], choisi[m]):.2f} | {f1_macro(y['test'][m], choisi[m]):.2f} |")

    # Désaccords et décision.
    des = np.flatnonzero(choisi != tf["test"])
    bon_cam, bon_tf = int((choisi[des] == y["test"][des]).sum()), int((tf["test"][des] == y["test"][des]).sum())
    adopte = np.mean(f1["test"]) > F1_A_DEPASSER and bon_cam > bon_tf
    r += ["", f"## Désaccords (graine {graine} contre TF-IDF, test)", "",
          f"{len(des)} désaccords : CamemBERT a raison {bon_cam} fois, TF-IDF {bon_tf} fois, aucun des deux "
          f"{len(des) - bon_cam - bon_tf} fois.", "", "| titre | référence | TF-IDF | CamemBERT |", "|---|---|---|---|"]
    r += [f"| {donnees['test'][i]['titre_propre'].replace('|', '/')} | {y['test'][i]} | {tf['test'][i]} | {choisi[i]} |" for i in des]
    r += ["", "## Décision", "",
          f"Règle fixée d'avance : moyenne de CamemBERT > {F1_A_DEPASSER} ({np.mean(f1['test']):.2f} : "
          f"{'oui' if np.mean(f1['test']) > F1_A_DEPASSER else 'non'}) et graine choisie meilleure dans les désaccords "
          f"({bon_cam} contre {bon_tf} : {'oui' if bon_cam > bon_tf else 'non'}). **"
          + ("CamemBERT est adopté" if adopte else "TF-IDF est gardé") + ".**"]

    # Pourquoi 0,92 en validation et 0,75 au test pour TF-IDF ?
    effectifs = Counter(y["train"])
    tout = [(a, e) for j in donnees for a, e in zip(donnees[j], y[j]) if effectifs[e] >= MIN_EXEMPLES]
    textes, etiq = [a["texte"] for a, _ in tout], np.array([e for _, e in tout])
    groupes = np.concatenate([[j] * sum(effectifs[e] >= MIN_EXEMPLES for e in y[j]) for j in donnees])
    # Validation croisée stratifiée : chaque article est prédit par un modèle qui ne l'a pas vu.
    cv = cross_val_predict(creer_modele(base["C"]), textes, etiq, cv=StratifiedKFold(8, shuffle=True, random_state=42), n_jobs=2)
    rng = np.random.default_rng(42)
    test_ok = tf["test"] == y["test"]
    tirages = []
    for _ in range(5000):  # 44 articles de test, mêmes effectifs par catégorie que la validation
        idx = np.concatenate([rng.choice(np.flatnonzero(y["test"] == c), n, replace=True)
                              for c, n in Counter(y["validation"]).items()])
        tirages.append(f1_macro(y["test"][idx], tf["test"][idx]))
    val_f1 = f1_macro(y["validation"], tf["validation"])
    r += ["", "## Écart de TF-IDF entre validation et test", "",
          "| mesure | F1 macro | exactitude |", "|---|---:|---:|",
          f"| validation ({len(y['validation'])} articles) | {val_f1:.2f} | {accuracy_score(y['validation'], tf['validation']):.2f} |",
          f"| test ({len(y['test'])} articles) | {f1_macro(y['test'], tf['test']):.2f} | {test_ok.mean():.2f} |"]
    r += [f"| articles de {j}, en validation croisée | {f1_macro(etiq[groupes == j], cv[groupes == j]):.2f} | "
          f"{accuracy_score(etiq[groupes == j], cv[groupes == j]):.2f} |" for j in donnees]
    r += ["", f"- Tirages de {len(y['validation'])} articles dans le test, avec les mêmes effectifs par catégorie que la validation : "
          f"F1 macro de {np.percentile(tirages, 2.5):.2f} à {np.percentile(tirages, 97.5):.2f} (95 %) ; "
          f"{100 * np.mean(np.array(tirages) >= val_f1):.1f} % atteignent {val_f1:.2f}.",
          "- Part de chaque catégorie, validation / test : " + ", ".join(
              f"{c} {100 * (y['validation'] == c).mean():.0f} % / {100 * (y['test'] == c).mean():.0f} %" for c in classes) + "."]

    # Une probabilité basse annonce-t-elle une erreur ? (modèle retenu)
    probas, classes_m = (proba_cam, classes_cam) if adopte else (proba_tf, base["modele"].classes_)
    p = {j: probas[j].max(1) for j in probas}
    ok = {j: classes_m[probas[j].argmax(1)] == y[j] for j in probas}
    seuil = choisir_seuil(p["validation"], ok["validation"])
    auc = {j: roc_auc_score(ok[j], p[j]) for j in p}
    utile = auc["test"] > 0.6 and ok["test"][p["test"] < seuil].mean() < ok["test"][p["test"] >= seuil].mean()
    r += ["", f"## Probabilité basse = erreur ? ({'CamemBERT, graine ' + str(graine) if adopte else 'TF-IDF'})", "",
          f"AUC (0,5 = la probabilité n'apprend rien ; 1 = elle sépare parfaitement) : validation {auc['validation']:.2f}, test {auc['test']:.2f}.", "",
          f"Seuil choisi sur la validation : **{seuil:.2f}**.", "",
          "| jeu | articles sous le seuil | exactitude sous le seuil | articles au-dessus | exactitude au-dessus |", "|---|---:|---:|---:|---:|"]
    for j in p:
        bas = p[j] < seuil
        r.append(f"| {j} | {bas.sum()} | {ok[j][bas].mean():.2f} | {(~bas).sum()} | {ok[j][~bas].mean():.2f} |")
    r += ["", "Le dashboard affiche « incertain » sous ce seuil." if utile else "La probabilité n'aide pas : pas d'étiquette « incertain »."]
    CHEMIN_RAPPORT.write_text("\n".join(r) + "\n", encoding="utf-8")
    CHEMIN_DECISION.write_text(json.dumps({
        "modele": "camembert" if adopte else "tfidf", "seuil_incertain": seuil if utile else None,
        "f1_test_camembert": round(float(np.mean(f1["test"])), 3), "f1_test_tfidf": round(f1_macro(y["test"], tf["test"]), 3),
        "date": date.today().isoformat()}, indent=2) + "\n", encoding="utf-8")
    print("\n".join(r))


if __name__ == "__main__":
    main()
