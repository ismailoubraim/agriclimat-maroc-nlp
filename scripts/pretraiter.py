"""
Module 1 : prétraitement des articles.

Étapes, pour chaque article à traiter :
  1. texte propre (nettoyage), langue, filtres  -> src/preprocessing/nettoyage.py
  2. doublons exacts et quasi-doublons          -> src/preprocessing/doublons.py
  3. texte normalisé (articles gardés seulement) -> src/preprocessing/normalisation.py

Champs ajoutés au document (le champ "texte" n'est JAMAIS modifié) :
  texte_propre, titre_propre (titre sans marqueurs de rubrique ni noms de médias),
  langue, texte_normalise,
  exclusion   : None si gardé, sinon {"raison": ..., ["doublon_de": url]}
  reprises    : [{"source", "url"}] des autres médias ayant publié le même texte
  tronque     : True si l'article est coupé par un paywall (seul le début est disponible)
  pretraitement : {"version", "date"}
  statut      : "pretraite" (gardé) ou "ecarte"

Articles traités : statut "brut" (nouveaux), ou traités avec une ancienne
version des règles (VERSION ci-dessous : l'augmenter après avoir modifié les
règles pour tout retraiter). Les articles en "echec_extraction" sont ignorés.
Le script est donc relançable à volonté (ex. après chaque collecte).

Usage :
    python scripts/pretraiter.py
    python scripts/pretraiter.py --tout   # retraite tout le corpus
"""

import argparse
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.collect.db import get_collection  # noqa: E402
from src.preprocessing.doublons import FENETRE, choisir_original, date_ref, empreinte, grouper  # noqa: E402
from src.preprocessing.nettoyage import (  # noqa: E402
    detecter_langue, est_tronque, nettoyer, nettoyer_titre, raison_exclusion)
from src.preprocessing.normalisation import normaliser  # noqa: E402

# Version des règles de prétraitement (historique dans reports/journal.md) :
#   1 : version initiale ; 2 : Médias24, coupe aussi à « Je m'abonne » / « À découvrir »
#   3 : champ tronque (article coupé par un paywall)
#   4 : retrait des noms de médias et des formules de reprise (fuite de source, D28)
#   5 : champ titre_propre (titre sans marqueurs de rubrique ni noms de médias, D31)
VERSION = 5

CHAMPS = {"texte": 1, "texte_propre": 1, "source": 1, "url": 1, "titre": 1,
          "date_publication": 1, "date_collecte": 1, "reprises": 1}


def selectionner(col, tout: bool) -> list[dict]:
    """Articles à (re)traiter."""
    filtre = {"statut": {"$ne": "echec_extraction"}}
    if not tout:
        filtre["$or"] = [{"statut": "brut"}, {"pretraitement.version": {"$lt": VERSION}}]
    return list(col.find(filtre, CHAMPS))


def articles_gardes_existants(col, exclure_ids: set, lot: list[dict]) -> list[dict]:
    """Articles déjà prétraités et gardés, dans la fenêtre de dates du lot."""
    if not lot:
        return []
    debut = min(date_ref(d) for d in lot) - FENETRE
    fin = max(date_ref(d) for d in lot) + FENETRE
    gardes = col.find({"pretraitement": {"$exists": True}, "exclusion": None}, CHAMPS)
    return [d for d in gardes if d["_id"] not in exclure_ids and debut <= date_ref(d) <= fin]


def main() -> None:
    parser = argparse.ArgumentParser(description="Prétraitement des articles (module 1)")
    parser.add_argument("--tout", action="store_true", help="retraiter tout le corpus")
    args = parser.parse_args()

    col = get_collection()
    lot = selectionner(col, args.tout)
    print(f"Articles à traiter : {len(lot)}")
    if not lot:
        return
    maintenant = datetime.now(timezone.utc)

    # --- 1. Nettoyage, langue, filtres -----------------------------------
    for d in lot:
        d["texte_propre"] = nettoyer(d["texte"], d["source"])
        d["titre_propre"] = nettoyer_titre(d.get("titre", ""))
        d["tronque"] = est_tronque(d["texte"])
        d["langue"] = detecter_langue(d["texte_propre"]) if d["texte_propre"] else "inconnue"
        raison = raison_exclusion(d["texte_propre"], d["langue"])
        d["exclusion"] = {"raison": raison} if raison else None
        d["reprises"] = []  # recalculées ci-dessous

    # --- 2. Doublons --------------------------------------------------------
    candidats = [d for d in lot if d["exclusion"] is None]
    ids_lot = {d["_id"] for d in lot}
    existants = [] if args.tout else articles_gardes_existants(col, ids_lot, candidats)
    groupes = grouper(candidats, existants)

    for groupe in groupes:
        original = choisir_original(groupe)
        reprises = {r["url"]: r for r in original.get("reprises") or []}
        emp_original = empreinte(original["texte_propre"])
        for d in groupe:
            if d is original:
                continue
            raison = "doublon_exact" if empreinte(d["texte_propre"]) == emp_original else "quasi_doublon"
            d["exclusion"] = {"raison": raison, "doublon_de": original["url"]}
            reprises[d["url"]] = {"source": d["source"], "url": d["url"]}
            # Si d était lui-même un original avec des reprises, elles passent à l'original.
            for r in d.get("reprises") or []:
                reprises[r["url"]] = r
            d["reprises"] = []
            if d["_id"] not in ids_lot:
                # Un ancien article gardé devient doublon d'un article plus ancien
                # arrivé ensuite (ex. archive) : on le met à jour en base.
                col.update_one({"_id": d["_id"]}, {
                    "$set": {"exclusion": d["exclusion"], "reprises": [], "statut": "ecarte"},
                    "$unset": {"texte_normalise": ""},
                })
                col.update_many({"exclusion.doublon_de": d["url"]},
                                {"$set": {"exclusion.doublon_de": original["url"]}})
        original["reprises"] = list(reprises.values())
        if original["_id"] not in ids_lot:
            col.update_one({"_id": original["_id"]}, {"$set": {"reprises": original["reprises"]}})

    # --- 3. Normalisation (articles gardés du lot) ------------------------
    gardes = [d for d in lot if d["exclusion"] is None]
    print(f"Normalisation spaCy de {len(gardes)} articles...")
    for d, tn in zip(gardes, normaliser([d["texte_propre"] for d in gardes])):
        d["texte_normalise"] = tn

    # --- Écriture -----------------------------------------------------------
    for d in lot:
        maj = {
            "texte_propre": d["texte_propre"],
            "titre_propre": d["titre_propre"],
            "langue": d["langue"],
            "exclusion": d["exclusion"],
            "reprises": d["reprises"],
            "tronque": d["tronque"],
            "statut": "ecarte" if d["exclusion"] else "pretraite",
            "pretraitement": {"version": VERSION, "date": maintenant},
        }
        operation = {"$set": maj}
        if d["exclusion"]:
            operation["$unset"] = {"texte_normalise": ""}
        else:
            maj["texte_normalise"] = d["texte_normalise"]
        col.update_one({"_id": d["_id"]}, operation)

    afficher_bilan(col, lot, groupes)


def afficher_bilan(col, lot: list[dict], groupes: list[list[dict]]) -> None:
    """Bilan chiffré du lot traité et de l'état global du corpus."""
    print("\n=== Bilan du lot ===")
    raisons = Counter(d["exclusion"]["raison"] if d["exclusion"] else "gardé" for d in lot)
    for r, n in raisons.most_common():
        print(f"  {r:22} {n:5}")
    print("  langues :", dict(Counter(d["langue"] for d in lot).most_common()))
    print(f"  groupes de doublons : {len(groupes)} (articles concernés : {sum(len(g) for g in groupes)})")
    meme_source = [g for g in groupes if len({d['source'] for d in g}) < len(g)]
    print(f"  groupes contenant 2 articles d'une même source (à vérifier) : {len(meme_source)}")
    for g in meme_source:
        print("    -", " || ".join(f"[{d['source']}] {d['titre'][:45]}" for d in g))

    gardes = [d for d in lot if not d["exclusion"]]
    if gardes:
        brut = sum(len(d["texte"]) for d in gardes) / len(gardes)
        propre = sum(len(d["texte_propre"]) for d in gardes) / len(gardes)
        print(f"  longueur moyenne (gardés) : texte {brut:.0f} -> texte propre {propre:.0f} car. "
              f"({100 * (brut - propre) / brut:.1f} % retirés)")

    print("\n=== État global du corpus ===")
    for s, n in Counter(d["statut"] for d in col.find({}, {"statut": 1})).most_common():
        print(f"  {s:22} {n:5}")
    vocab, nb_jetons, n = Counter(), 0, 0
    for d in col.find({"statut": "pretraite"}, {"texte_normalise": 1}):
        jetons = d.get("texte_normalise", "").split()
        vocab.update(jetons)
        nb_jetons += len(jetons)
        n += 1
    if n:
        print(f"  texte normalisé : {nb_jetons / n:.0f} jetons/article en moyenne, vocabulaire {len(vocab)} lemmes")
        print("  30 lemmes les plus fréquents :", " ".join(w for w, _ in vocab.most_common(30)))
    print("  articles avec reprises :", col.count_documents({"reprises.0": {"$exists": True}}))
    print("  articles tronqués (gardés) :", col.count_documents({"statut": "pretraite", "tronque": True}))


if __name__ == "__main__":
    main()
