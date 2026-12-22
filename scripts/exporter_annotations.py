"""
Exporte les articles annotés vers data/annotated/, un fichier par split :
train.jsonl, validation.jsonl, test_naturel.jsonl, test_naturel_2.jsonl,
test_archive.jsonl.

Format JSON Lines : un article par ligne. Il se lit sur Colab avec
    pandas.read_json("train.jsonl", lines=True)

Champs : id, titre_propre, texte_propre, texte_normalise, etiquette,
type_source, source.

Le titre exporté est titre_propre (module 1, version 5) : le titre sans
marqueurs de rubrique (« Revue du web. », « [Tribune] », « (VIDEO) »...) ni
noms de médias (D31). Le titre brut n'est pas exporté, pour qu'aucun modèle
ne puisse l'utiliser par erreur.

ATTENTION (D8, D15) : type_source et source sont exportés UNIQUEMENT pour
l'évaluation par groupe (scores par type de source et par site). Ils ne
doivent JAMAIS servir de caractéristiques au modèle : un classifieur
apprendrait alors la provenance au lieu du sujet. Les caractéristiques
viennent seulement de titre_propre, texte_propre ou texte_normalise.

Seuls les articles gardés (statut "pretraite") sont exportés. Un article
annoté peut être écarté plus tard par le prétraitement (ex. version 4 : trois
articles réduits à leur titre une fois la signature du média retirée) ; il
garde son split et son étiquette dans MongoDB, mais n'a plus de texte à
classer.

Le script réécrit les fichiers à chaque lancement : on peut le relancer après
une correction d'étiquette ou un nouveau prétraitement.

Usage :
    python scripts/exporter_annotations.py
"""

import json
import sys
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.collect.db import get_collection  # noqa: E402

DOSSIER = RACINE / "data" / "annotated"
SPLITS = ("train", "validation", "test_naturel", "test_naturel_2", "test_archive")
CHAMPS = {
    "titre_propre": 1, "texte_propre": 1, "texte_normalise": 1,
    "annotation.etiquette": 1, "type_source": 1, "source": 1,
}


def main() -> None:
    col = get_collection()
    DOSSIER.mkdir(parents=True, exist_ok=True)
    for split in SPLITS:
        # Tri par identifiant : le fichier est le même d'un export à l'autre.
        docs = col.find({"split": split, "statut": "pretraite"}, CHAMPS).sort("_id", 1)
        chemin = DOSSIER / f"{split}.jsonl"
        compte = Counter()
        with chemin.open("w", encoding="utf-8") as f:
            for d in docs:
                ligne = {
                    "id": str(d["_id"]),
                    "titre_propre": d["titre_propre"],
                    "texte_propre": d.get("texte_propre", ""),
                    "texte_normalise": d.get("texte_normalise", ""),
                    "etiquette": d["annotation"]["etiquette"],
                    # Évaluation par groupe seulement, jamais une caractéristique.
                    "type_source": d["type_source"],
                    "source": d["source"],
                }
                f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
                compte[ligne["etiquette"]] += 1
        print(f"{chemin.relative_to(RACINE)} : {sum(compte.values())} articles "
              f"({compte['pertinent']} pertinents, {compte['non_pertinent']} non pertinents)")


if __name__ == "__main__":
    main()
