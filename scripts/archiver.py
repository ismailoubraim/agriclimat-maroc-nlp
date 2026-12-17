"""
Archive ciblée et aléatoire (extension du module 0, journal D15-D16).

Deux temps, pour pouvoir vérifier avant de collecter :

    python scripts/archiver.py --simulation
        Lit les plans de site (cache : data/raw/sitemaps/), sélectionne les URL
        et écrit la sélection dans data/raw/archive_selection.json.
        N'écrit RIEN dans MongoDB et ne télécharge aucun article.

    python scripts/archiver.py
        Collecte les articles de la sélection (texte, titre, date) et les insère
        dans MongoDB avec type_source "archive_ciblee" ou "archive_aleatoire".
        Relançable : les URL déjà en base sont ignorées.

Ensuite, scripts/pretraiter.py les prétraite comme les autres articles.
"""

import argparse
import json
import logging
import random
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.collect import db  # noqa: E402
from src.collect.archive import LECTEURS, UrlArchive, en_dict, mots_slug, selectionner  # noqa: E402
from src.collect.collecteur import _date_depuis_page  # noqa: E402
from src.collect.fetch import Telechargeur  # noqa: E402
from src.collect.schema import nouvel_article  # noqa: E402
from src.collect.urls import normaliser_url  # noqa: E402
from src.config import DOSSIER_RAW, charger_sources  # noqa: E402

FICHIER_SELECTION = DOSSIER_RAW / "archive_selection.json"


def tableau(titre: str, compteur: dict, lignes: list, colonnes: list) -> None:
    """Affiche un tableau lignes x colonnes à partir d'un Counter[(ligne, colonne)]."""
    print(f"\n{titre}")
    print(f"  {'':16}" + "".join(f"{c:>7}" for c in colonnes) + f"{'total':>8}")
    for l in lignes:
        valeurs = [compteur.get((l, c), 0) for c in colonnes]
        print(f"  {l:16}" + "".join(f"{v:>7}" for v in valeurs) + f"{sum(valeurs):>8}")


def simulation(conf_archive: dict, tel: Telechargeur) -> None:
    debut = date.fromisoformat(conf_archive["date_debut"])
    # Fin : dernier jour du mois précédent (le mois en cours relève de la collecte RSS).
    fin = date.today().replace(day=1) - timedelta(days=1)
    deja = {d["url"] for d in db.get_collection().find({}, {"url": 1})}

    toutes: list[UrlArchive] = []
    for site in conf_archive["sites"]:
        print(f"Lecture des plans de site : {site['nom']} ({site['type']})...", flush=True)
        urls = LECTEURS[site["type"]](tel, site, debut, fin)
        for u in urls:
            u.url = normaliser_url(u.url)
        # Une même URL peut figurer dans 2 rubriques (Le360) : on la garde une fois.
        vues = set()
        urls = [u for u in urls if not (u.url in vues or vues.add(u.url))]
        print(f"  {len(urls)} URL entre {debut} et {fin}")
        toutes += urls

    ciblees, aleatoires, stats = selectionner(toutes, deja, conf_archive)

    # --- Bilan ---
    sites = [s["nom"] for s in conf_archive["sites"]]
    annees = [str(a) for a in range(debut.year, fin.year + 1)]
    tableau("URL disponibles (plans de site), par site et année",
            Counter((u.site, u.mois[:4]) for u in toutes), sites, annees)
    cand = [u for u in toutes if u.terme]
    tableau("Candidates ciblées (slug contenant un terme)",
            Counter((u.site, u.mois[:4]) for u in cand), sites, annees)
    print("\nCandidates par terme :", dict(Counter(u.terme for u in cand).most_common()))
    tableau(f"Sélection : archive ciblée ({len(ciblees)})",
            Counter((u.site, u.mois[:4]) for u in ciblees), sites, annees)
    tableau(f"Sélection : archive aléatoire ({len(aleatoires)})",
            Counter((u.site, u.mois[:4]) for u in aleatoires), sites, annees)
    print(f"\nURL déjà en base ignorées : {sum(u.url in deja for u in toutes)}")
    print(f"Aléatoires tirées dans la même année faute d'URL le même mois : {stats['aleatoires_repli_annee']}")

    # --- Échantillons pour la vérification manuelle ---
    rng = random.Random(0)
    print("\n30 URL ciblées au hasard (vérification manuelle) :")
    for i, u in enumerate(rng.sample(ciblees, min(30, len(ciblees))), 1):
        print(f"  {i:2}. [{u.site:11}] {u.mois} terme={u.terme!r:22} {' '.join(mots_slug(u.url))[:90]}")
    print("\n10 URL aléatoires au hasard :")
    for u in rng.sample(aleatoires, min(10, len(aleatoires))):
        print(f"  - [{u.site:11}] {u.mois} {' '.join(mots_slug(u.url))[:100]}")

    FICHIER_SELECTION.write_text(json.dumps([en_dict(u) for u in ciblees + aleatoires],
                                            ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nSélection écrite dans {FICHIER_SELECTION} (rien n'a été écrit dans MongoDB).")


def collecte(tel: Telechargeur) -> None:
    if not FICHIER_SELECTION.exists():
        sys.exit("Lance d'abord : python scripts/archiver.py --simulation")
    selection = json.loads(FICHIER_SELECTION.read_text(encoding="utf-8"))
    col = db.get_collection()
    db.creer_index(col)
    bilan = defaultdict(Counter)
    for i, s in enumerate(selection, 1):
        if db.url_existe(s["url"], col):
            bilan[s["type_source"]]["deja_present"] += 1
            continue
        res = tel.extraire_article(s["url"])
        doc = nouvel_article(
            titre=res["titre"],
            url=s["url"],
            source=s["site"],
            type_source=s["type_source"],
            texte=res["texte"],
            date_publication=_date_depuis_page(res["date"]),
            # ATTENTION (D15) : requete ne doit jamais servir de feature.
            requete=s["terme"],
            erreur_extraction=res["erreur"],
        )
        db.inserer_article(doc, col)
        bilan[s["type_source"]]["insere" if doc["statut"] == "brut" else "echec_extraction"] += 1
        if i % 25 == 0:
            print(f"  {i}/{len(selection)}", flush=True)
    for t, c in bilan.items():
        print(f"{t:20} {dict(c)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Archive ciblée et aléatoire (plans de site)")
    parser.add_argument("--simulation", action="store_true",
                        help="sélectionner sans rien collecter ni écrire en base")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s : %(message)s")

    conf = charger_sources()
    p = conf["parametres"]
    tel = Telechargeur(p["user_agent"], p["delai_secondes"], p["timeout"])
    if args.simulation:
        simulation(conf["archive"], tel)
    else:
        collecte(tel)


if __name__ == "__main__":
    main()
