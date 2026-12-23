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

Module 3 : les articles annotés par type d'événement vont dans
types_train.jsonl, types_validation.jsonl et types_test.jsonl (champ
split_m3) ; l'étiquette est la catégorie.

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
    "type_evenement.categorie": 1,
}


def exporter(col, chemin: Path, filtre: dict, etiquette) -> Counter:
    """Écrit un fichier JSON Lines ; etiquette(doc) donne l'étiquette de l'article."""
    # Tri par identifiant : le fichier est le même d'un export à l'autre.
    docs = col.find({**filtre, "statut": "pretraite"}, CHAMPS).sort("_id", 1)
    compte = Counter()
    with chemin.open("w", encoding="utf-8") as f:
        for d in docs:
            ligne = {
                "id": str(d["_id"]),
                "titre_propre": d["titre_propre"],
                "texte_propre": d.get("texte_propre", ""),
                "texte_normalise": d.get("texte_normalise", ""),
                "etiquette": etiquette(d),
                # Évaluation par groupe seulement, jamais une caractéristique.
                "type_source": d["type_source"],
                "source": d["source"],
            }
            f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
            compte[ligne["etiquette"]] += 1
    print(f"{chemin.relative_to(RACINE)} : {sum(compte.values())} articles {dict(compte)}")
    return compte


def main() -> None:
    col = get_collection()
    DOSSIER.mkdir(parents=True, exist_ok=True)
    for split in SPLITS:  # module 2 : pertinence
        exporter(col, DOSSIER / f"{split}.jsonl", {"split": split},
                 lambda d: d["annotation"]["etiquette"])
    for split in ("train", "validation", "test"):  # module 3 : type d'événement
        exporter(col, DOSSIER / f"types_{split}.jsonl", {"split_m3": split},
                 lambda d: d["type_evenement"]["categorie"])


if __name__ == "__main__":
    main()
