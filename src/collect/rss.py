"""
Lecture des flux RSS (médias et Google News) avec feedparser.

Un flux RSS est un fichier XML qui liste les derniers articles d'un site
(titre, lien, date, résumé). feedparser le transforme en objets Python et gère
les nombreuses variantes du format (RSS 2.0, Atom...).

Remarque : on télécharge le flux nous-mêmes avec le Telechargeur (pour
appliquer user-agent, délai et timeout), puis on donne le contenu à feedparser.
"""

import calendar
import html
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import quote_plus

import feedparser

from src.collect.fetch import Telechargeur

log = logging.getLogger(__name__)


@dataclass
class EntreeFlux:
    """Un article tel qu'annoncé par un flux RSS (avant téléchargement)."""
    titre: str
    url: str
    date_publication: datetime | None
    resume: str
    source: str
    type_source: str          # "rss" ou "google_news"
    requete: str | None = None


def _nettoyer_html(texte: str) -> str:
    """Enlève les balises HTML d'un résumé RSS et décode les entités (&amp;...)."""
    texte = re.sub(r"<[^>]+>", " ", texte or "")
    texte = html.unescape(texte)
    return re.sub(r"\s+", " ", texte).strip()


def _date_entree(entree) -> datetime | None:
    """
    Convertit la date d'une entrée en datetime UTC.
    feedparser fournit published_parsed (ou updated_parsed) sous forme de
    time.struct_time déjà ramenée en UTC ; calendar.timegm la convertit en
    timestamp sans appliquer le fuseau local de l'ordinateur.
    """
    t = entree.get("published_parsed") or entree.get("updated_parsed")
    if not t:
        return None
    return datetime.fromtimestamp(calendar.timegm(t), tz=timezone.utc)


def lire_flux(tel: Telechargeur, url: str, source: str, type_source: str = "rss",
              requete: str | None = None) -> list[EntreeFlux]:
    """Télécharge et analyse un flux. Lève une exception si le flux est illisible."""
    rep = tel.get(url)
    flux = feedparser.parse(rep.content)
    if not flux.entries:
        raise ValueError(f"flux vide ou invalide ({flux.get('bozo_exception', 'aucune entrée')})")

    entrees = []
    for e in flux.entries:
        lien = e.get("link")
        if not lien:
            continue  # une entrée sans lien est inutilisable
        entrees.append(EntreeFlux(
            titre=_nettoyer_html(e.get("title", "")),
            url=lien,
            date_publication=_date_entree(e),
            resume=_nettoyer_html(e.get("summary", "")),
            source=source,
            type_source=type_source,
            requete=requete,
        ))
    return entrees


def url_google_news(modele: str, requete: str) -> str:
    """Construit l'URL du flux Google News pour un mot-clé."""
    return modele.format(requete=quote_plus(requete))
