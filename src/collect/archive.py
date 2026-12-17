"""
Archive (extension du module 0, journal D15-D16) : articles anciens retrouvés
dans les PLANS DE SITE (sitemaps) des médias.

Un plan de site est un fichier XML, publié par le site pour les moteurs de
recherche, qui liste les URL de ses pages avec une date (<lastmod>). Il est
autorisé par robots.txt (la ligne « Sitemap: » y renvoie souvent).

Étapes :
  1. lire les plans de site de chaque média depuis date_debut (mis en cache
     dans data/raw/sitemaps/ : chaque fichier n'est téléchargé qu'une fois) ;
  2. archive ciblée   : URL dont le slug contient un terme du thème ;
  3. archive aléatoire : URL sans terme, tirées dans les mêmes sites et mois.

Le "slug" est la partie de l'URL qui reprend le titre de l'article :
  https://leseco.ma/maroc/secheresse-les-barrages-a-23.html -> secheresse les barrages a 23
"""

import hashlib
import logging
import random
import re
import unicodedata
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date

from src.collect.fetch import Telechargeur
from src.config import DOSSIER_RAW

log = logging.getLogger(__name__)
DOSSIER_CACHE = DOSSIER_RAW / "sitemaps"


@dataclass
class UrlArchive:
    url: str
    site: str
    mois: str                  # "AAAA-MM" (approximatif pour Yoast/Arc : date de modification)
    terme: str | None = None   # terme trouvé dans le slug (None = pas du thème)
    type_source: str = ""      # "archive_ciblee" ou "archive_aleatoire"


# --- Lecture des plans de site (avec cache) --------------------------------
def lire_sitemap(tel: Telechargeur, url: str, cache: bool = True) -> str:
    """Contenu XML d'un plan de site, depuis le cache disque si possible."""
    nom = hashlib.md5(url.encode()).hexdigest() + ".xml"
    chemin = DOSSIER_CACHE / nom
    if cache and chemin.exists():
        return chemin.read_text(encoding="utf-8")
    xml = tel.get(url).text
    DOSSIER_CACHE.mkdir(parents=True, exist_ok=True)
    chemin.write_text(xml, encoding="utf-8")
    return xml


def _entrees(xml: str) -> list[tuple[str, str]]:
    """Liste des (url, lastmod 'AAAA-MM-JJ' ou '') d'un plan de site."""
    blocs = re.findall(r"<(?:url|sitemap)>(.*?)</(?:url|sitemap)>", xml, re.S)
    sortie = []
    for b in blocs:
        loc = re.search(r"<loc>\s*([^<\s]+)\s*</loc>", b)
        mod = re.search(r"<lastmod>\s*(\d{4}-\d{2}-\d{2})", b)
        if loc:
            sortie.append((loc.group(1).replace("&amp;", "&"), mod.group(1) if mod else ""))
    return sortie


def _mois_entre(debut: date, fin: date) -> list[str]:
    mois, a, m = [], debut.year, debut.month
    while (a, m) <= (fin.year, fin.month):
        mois.append(f"{a}-{m:02d}")
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    return mois


def urls_mensuel(tel, site: dict, debut: date, fin: date) -> list[UrlArchive]:
    """Plans de site mensuels (LesEco, Hespress) : un fichier par mois."""
    sortie = []
    for mois in _mois_entre(debut, fin):
        url = site["modele"].format(aaaamm=mois.replace("-", ""))
        try:
            for loc, _ in _entrees(lire_sitemap(tel, url)):
                sortie.append(UrlArchive(loc, site["nom"], mois))
        except Exception as e:
            log.warning("%s %s : %s", site["nom"], mois, e)
    return sortie


def urls_yoast(tel, site: dict, debut: date, fin: date) -> list[UrlArchive]:
    """Index Yoast (Agrimaroc) : on lit tous les post-sitemapN.xml de l'index."""
    sortie = []
    index = _entrees(lire_sitemap(tel, site["index"], cache=False))
    for url_fichier, _ in index:
        if not re.search(r"/post-sitemap\d*\.xml$", url_fichier):
            continue
        try:
            for loc, mod in _entrees(lire_sitemap(tel, url_fichier)):
                if mod and debut.isoformat() <= mod <= fin.isoformat():
                    sortie.append(UrlArchive(loc, site["nom"], mod[:7]))
        except Exception as e:
            log.warning("%s %s : %s", site["nom"], url_fichier, e)
    return sortie


def urls_arc(tel, site: dict, debut: date, fin: date) -> list[UrlArchive]:
    """Le360 : plan de site par rubrique, paginé par 100 (du plus récent au plus ancien)."""
    sortie = []
    for rubrique in site["rubriques"]:
        for depart in range(0, 10_000, 100):   # limite du site : 10 000 par rubrique
            url = site["modele"].format(rubrique=rubrique, debut=depart)
            try:
                entrees = _entrees(lire_sitemap(tel, url))
            except Exception as e:
                log.warning("Le360 %s from=%d : %s", rubrique, depart, e)
                break
            if not entrees:
                break
            for loc, mod in entrees:
                if mod and debut.isoformat() <= mod <= fin.isoformat():
                    sortie.append(UrlArchive(loc, site["nom"], mod[:7]))
            if min((m for _, m in entrees if m), default="9999") < debut.isoformat():
                break  # on est remonté avant date_debut : rubrique terminée
    return sortie


LECTEURS = {"mensuel": urls_mensuel, "yoast": urls_yoast, "arc": urls_arc}


# --- Termes du thème dans le slug -------------------------------------------
def mots_slug(url: str) -> list[str]:
    """Mots du slug, en minuscules et sans accents."""
    dernier = url.rstrip("/").rsplit("/", 1)[-1]
    dernier = re.sub(r"\.html?$", "", dernier)
    dernier = re.sub(r"_[A-Z0-9]{20,}$", "", dernier)   # identifiant Arc (Le360)
    dernier = unicodedata.normalize("NFKD", dernier.lower())
    dernier = "".join(c for c in dernier if not unicodedata.combining(c))
    return [m for m in re.split(r"[^a-z0-9]+", dernier) if m and not m.isdigit()]


def terme_trouve(mots: list[str], termes: list[str]) -> str | None:
    """Premier terme dont les mots apparaissent consécutivement (par préfixe) dans le slug."""
    for terme in termes:
        parties = terme.split()
        for i in range(len(mots) - len(parties) + 1):
            if all(mots[i + k].startswith(p) for k, p in enumerate(parties)):
                return terme
    return None


# --- Sélection ----------------------------------------------------------------
def selectionner(urls: list[UrlArchive], deja_en_base: set[str], conf: dict) -> tuple[list, list, dict]:
    """
    Renvoie (ciblees, aleatoires, stats).
    - ciblées : réparties au mieux entre les années (même quota par année ;
      ce qui manque une année est redistribué aux autres), puis au hasard ;
    - aléatoires : pour 1 ciblée sur 2, un article sans terme du MÊME site et
      du MÊME mois (sinon même site et même année).
    """
    rng = random.Random(conf["graine"])
    termes = conf["termes_url"]
    candidates, sans_terme = [], defaultdict(list)
    for u in urls:
        if u.url in deja_en_base:
            continue
        u.terme = terme_trouve(mots_slug(u.url), termes)
        if u.terme:
            candidates.append(u)
        else:
            sans_terme[(u.site, u.mois)].append(u)

    # Répartition entre les années : tirage « à tour de rôle » (1 article par
    # année, puis on recommence) jusqu'à l'objectif ou épuisement des candidates.
    par_annee = defaultdict(list)
    for u in candidates:
        par_annee[u.mois[:4]].append(u)
    for liste in par_annee.values():
        rng.shuffle(liste)
    ciblees = []
    while len(ciblees) < conf["objectif_cible"] and any(par_annee.values()):
        for annee in sorted(par_annee):
            if par_annee[annee] and len(ciblees) < conf["objectif_cible"]:
                ciblees.append(par_annee[annee].pop())
    for u in ciblees:
        u.type_source = "archive_ciblee"

    # Aléatoires appariées (même site, même mois)
    aleatoires, repli = [], 0
    for k, u in enumerate(ciblees):
        if k % round(1 / conf["ratio_aleatoire"]) != 0:
            continue
        pool = sans_terme.get((u.site, u.mois))
        if not pool:
            repli += 1
            pool = [x for (s, m), l in sans_terme.items() if s == u.site and m[:4] == u.mois[:4] for x in l]
        if pool:
            choisi = pool.pop(rng.randrange(len(pool)))
            choisi.type_source = "archive_aleatoire"
            aleatoires.append(choisi)
            for liste in sans_terme.values():   # retirer partout (repli)
                if choisi in liste:
                    liste.remove(choisi)
    stats = {"candidates_ciblees": len(candidates),
             "sans_terme": sum(len(l) for l in sans_terme.values()),
             "aleatoires_repli_annee": repli}
    return ciblees, aleatoires, stats


def en_dict(u: UrlArchive) -> dict:
    return asdict(u)
