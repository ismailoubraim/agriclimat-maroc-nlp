"""
Logique de collecte : flux RSS -> téléchargement des articles -> MongoDB.

Ce module ne contient pas d'interface en ligne de commande (voir
scripts/collecter.py) : on peut donc aussi l'appeler depuis un notebook.

Déroulement pour chaque flux :
  1. lire le flux (liste d'articles annoncés) ;
  2. pour chaque article : normaliser l'URL ; s'il est déjà en base, on passe
     (pas de nouveau téléchargement => relance rapide et polie) ;
  3. sinon télécharger la page, extraire le texte, insérer dans MongoDB.
Aucun filtrage de pertinence : on garde TOUT (les articles hors sujet
serviront d'exemples négatifs pour le classifieur du module 2).
"""

import logging
from collections import Counter
from datetime import datetime, timezone

from tqdm import tqdm

from src.collect import db
from src.collect.fetch import Telechargeur
from src.collect.rss import EntreeFlux, lire_flux, url_google_news
from src.collect.schema import nouvel_article
from src.collect.urls import normaliser_url

log = logging.getLogger(__name__)


def lister_flux(config: dict, filtre_source: str | None = None) -> list[dict]:
    """
    Construit la liste des flux actifs à partir de la configuration.
    Chaque élément : {"nom", "url", "type_source", "requete"}.
    """
    flux = []
    for f in config.get("flux_rss", []):
        if f.get("actif", True):
            flux.append({"nom": f["nom"], "url": f["url"], "type_source": "rss", "requete": None})

    gn = config.get("google_news", {})
    if gn.get("actif", False):
        for mot in gn.get("mots_cles", []):
            flux.append({
                "nom": f"GoogleNews:{mot}",
                "url": url_google_news(gn["url_modele"], mot),
                "type_source": "google_news",
                "requete": mot,
            })

    if filtre_source:
        flux = [f for f in flux if filtre_source.lower() in f["nom"].lower()]
    return flux


def _date_depuis_page(date_texte: str | None) -> datetime | None:
    """Convertit la date 'AAAA-MM-JJ' renvoyée par trafilatura en datetime UTC."""
    if not date_texte:
        return None
    try:
        return datetime.strptime(date_texte[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def traiter_entree(entree: EntreeFlux, tel: Telechargeur, collection) -> str:
    """
    Traite un article annoncé par un flux. Renvoie un code de résultat :
    "deja_present", "insere", "insere_sans_texte".
    """
    url = normaliser_url(entree.url)
    if db.url_existe(url, collection):
        return "deja_present"

    texte, date_page, erreur = "", None, None
    if entree.type_source == "google_news":
        # Lien Google News non décodable de façon fiable (voir sources.yaml) :
        # on ne télécharge rien, l'article sera marqué "echec_extraction".
        erreur = "lien Google News non décodable"
        log.info("Google News : pas d'extraction pour %s", url)
    else:
        res = tel.extraire_article(entree.url)
        texte, date_page, erreur = res["texte"], res["date"], res["erreur"]
        if erreur:
            log.warning("[%s] %s : %s", entree.source, url, res["erreur"])

    doc = nouvel_article(
        titre=entree.titre,
        url=url,
        source=entree.source,
        type_source=entree.type_source,
        texte=texte,
        # Priorité à la date du flux ; à défaut, celle trouvée dans la page.
        date_publication=entree.date_publication or _date_depuis_page(date_page),
        requete=entree.requete,
        resume_rss=entree.resume,
        erreur_extraction=erreur,
    )
    if not db.inserer_article(doc, collection):
        return "deja_present"  # inséré entre-temps (ex. présent dans 2 flux)
    return "insere" if doc["statut"] == "brut" else "insere_sans_texte"


def collecter(config: dict, filtre_source: str | None = None, max_par_flux: int | None = None) -> dict:
    """
    Lance la collecte sur tous les flux actifs. Renvoie un bilan par source :
    {nom_source: Counter({"insere": .., "deja_present": .., ...})}.
    Une erreur sur un flux ou un article est journalisée puis ignorée.
    """
    p = config["parametres"]
    tel = Telechargeur(p["user_agent"], p["delai_secondes"], p["timeout"])
    collection = db.get_collection()
    db.creer_index(collection)

    bilan: dict[str, Counter] = {}
    for flux in lister_flux(config, filtre_source):
        nom = flux["nom"]
        bilan[nom] = Counter()
        try:
            if not tel.autorise(flux["url"]):
                raise PermissionError("flux interdit par robots.txt")
            entrees = lire_flux(tel, flux["url"], nom, flux["type_source"], flux["requete"])
        except Exception as e:
            log.error("Flux %s illisible : %s", nom, e)
            bilan[nom]["flux_en_erreur"] += 1
            continue

        if max_par_flux:
            entrees = entrees[:max_par_flux]
        log.info("Flux %s : %d articles annoncés", nom, len(entrees))

        # disable=None : la barre de progression s'affiche seulement dans un
        # vrai terminal (pas quand la sortie est redirigée vers un fichier par cron).
        for entree in tqdm(entrees, desc=nom, leave=False, disable=None):
            try:
                bilan[nom][traiter_entree(entree, tel, collection)] += 1
            except Exception as e:
                # Ex. MongoDB indisponible un instant : on note et on continue.
                log.error("Erreur sur %s : %r", entree.url, e)
                bilan[nom]["erreur"] += 1
    return bilan
