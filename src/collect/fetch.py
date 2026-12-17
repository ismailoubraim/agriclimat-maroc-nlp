"""
Téléchargement "poli" des pages web et extraction du texte avec trafilatura.

Règles de politesse appliquées :
1. User-agent clair qui dit qui nous sommes (pas de déguisement en navigateur).
2. Délai minimum entre deux requêtes vers le MÊME site (on mémorise l'heure de
   la dernière requête par domaine).
3. Respect du fichier robots.txt de chaque site.
4. Timeout : on n'attend pas indéfiniment une page qui ne répond pas.
5. Crawl-delay : si robots.txt demande un délai plus long que le nôtre (ex.
   La Vie Éco : 10 s), c'est le sien qui s'applique.
Toutes les requêtes passent par Telechargeur.get(), qui applique ces règles :
aucune requête ne peut les oublier.

Choix technique : trafilatura est une bibliothèque spécialisée dans l'extraction
du "texte principal" d'une page (sans menus, pubs, commentaires...). Elle est
bien évaluée sur ce type de tâche et gère bien le français.
"""

import html
import json
import logging
import re
import time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests
import trafilatura

from src.collect.urls import domaine

log = logging.getLogger(__name__)

# --- Détection des extractions ratées ---------------------------------------
# Un texte non vide n'est pas forcément un bon texte. Ces listes recensent les
# cas observés dans le corpus ; il suffit de les compléter si on en trouve
# d'autres (et de relancer scripts/reextraire.py).
TEXTES_PARASITES = {
    "default-output-block.skip-main",  # Le360 : trafilatura lit un bloc technique
}
MOTIFS_PAYWALL = [
    "la suite de cet article est réservée aux abonnés",  # Agrimaroc Club
]


def diagnostic_echec(texte: str) -> str | None:
    """
    Renvoie la raison de l'échec si le texte extrait est inutilisable
    (vide, parasite, réservé aux abonnés), sinon None.
    """
    t = (texte or "").strip()
    if not t:
        return "aucun texte extrait"
    if t in TEXTES_PARASITES:
        return "texte parasite (bloc technique de la page)"
    t_min = t.lower()
    if any(motif in t_min for motif in MOTIFS_PAYWALL):
        return "article réservé aux abonnés (paywall)"
    return None


def texte_depuis_fusion(page_html: str) -> str | None:
    """
    Extrait le texte d'un article publié avec la plateforme Arc (ex. Le360).

    Ces pages contiennent le contenu de l'article sous forme de données JSON
    (variable JavaScript `Fusion.globalContent`), découpé en éléments typés :
    "text" (paragraphe), "header" (intertitre), "interstitial_link" (encart
    « Lire aussi »), "oembed_response" (publication Instagram intégrée)...
    On ne garde que les paragraphes et les intertitres. Ces données
    structurées sont plus fiables qu'une extraction heuristique du HTML : c'est
    exactement ce que le site affiche comme corps de l'article.

    Renvoie None si la page n'est pas une page Arc (on utilisera trafilatura),
    ou le texte (éventuellement vide, ex. une caricature sans texte).
    """
    m = re.search(r"Fusion\.globalContent\s*=\s*(\{.*?\});\s*Fusion\.", page_html, re.S)
    if not m:
        return None
    try:
        contenu = json.loads(m.group(1))
    except json.JSONDecodeError:
        return None
    paragraphes = []
    for element in contenu.get("content_elements", []):
        if element.get("type") in ("text", "header"):
            # Le contenu peut contenir du HTML (<a>, <b>...) et des entités (&amp;).
            brut = re.sub(r"<[^>]+>", "", element.get("content", ""))
            paragraphe = html.unescape(brut).strip()
            if paragraphe:
                paragraphes.append(paragraphe)
    return "\n".join(paragraphes)


class Telechargeur:
    """Regroupe la session HTTP, les délais par domaine et le cache robots.txt."""

    def __init__(self, user_agent: str, delai_secondes: float = 2.0, timeout: float = 20.0):
        self.user_agent = user_agent
        self.delai = delai_secondes
        self.timeout = timeout
        # Une Session réutilise les connexions TCP : plus rapide et plus léger
        # pour les serveurs.
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": user_agent,
            "Accept-Language": "fr,fr-FR;q=0.9,en;q=0.5",
        })
        self._derniere_requete: dict[str, float] = {}   # domaine -> horodatage
        self._robots: dict[str, RobotFileParser | None] = {}  # domaine -> parseur
        self._crawl_delay: dict[str, float] = {}  # domaine -> Crawl-delay de robots.txt

    # --- Politesse -----------------------------------------------------------
    def delai_pour(self, dom: str) -> float:
        """Délai à respecter pour un domaine : le plus grand entre le nôtre et
        le Crawl-delay demandé par son robots.txt."""
        return max(self.delai, self._crawl_delay.get(dom, 0.0))

    def _attendre(self, url: str) -> None:
        """Attend si la dernière requête vers ce domaine est trop récente."""
        dom = domaine(url)
        delai = self.delai_pour(dom)
        ecoule = time.monotonic() - self._derniere_requete.get(dom, 0.0)
        if ecoule < delai:
            time.sleep(delai - ecoule)
        self._derniere_requete[dom] = time.monotonic()

    def autorise(self, url: str) -> bool:
        """Vrai si robots.txt autorise notre user-agent à lire cette URL."""
        parties = urlsplit(url)
        dom = parties.netloc.lower()
        if dom not in self._robots:
            parseur = RobotFileParser()
            url_robots = f"{parties.scheme}://{parties.netloc}/robots.txt"
            try:
                self._attendre(url_robots)
                rep = self.session.get(url_robots, timeout=self.timeout)
                if rep.status_code >= 400:
                    # Pas de robots.txt (404...) => tout est autorisé par convention.
                    parseur = None
                else:
                    parseur.parse(rep.text.splitlines())
                    # Crawl-delay applicable à notre user-agent (sinon au groupe "*").
                    crawl = parseur.crawl_delay(self.user_agent)
                    if crawl:
                        self._crawl_delay[dom] = float(crawl)
                        log.info("%s : Crawl-delay de %s s respecté", dom, crawl)
            except requests.RequestException as e:
                log.warning("robots.txt illisible pour %s (%s) : on continue", dom, e)
                parseur = None
            self._robots[dom] = parseur
        parseur = self._robots[dom]
        return True if parseur is None else parseur.can_fetch(self.user_agent, url)

    # --- Requêtes ------------------------------------------------------------
    def get(self, url: str) -> requests.Response:
        """
        GET poli : robots.txt (autorisation + Crawl-delay), délai, timeout.
        Lève PermissionError si robots.txt interdit l'URL, et une exception
        requests en cas d'erreur HTTP.
        """
        if not self.autorise(url):  # charge aussi le Crawl-delay du domaine
            raise PermissionError(f"interdit par robots.txt : {url}")
        self._attendre(url)
        rep = self.session.get(url, timeout=self.timeout, allow_redirects=True)
        rep.raise_for_status()
        return rep

    def extraire_article(self, url: str) -> dict:
        """
        Télécharge une page et extrait son texte principal.

        Renvoie un dict {"texte", "titre", "date", "url_finale", "erreur"} ; ne lève
        jamais d'exception : une erreur est renvoyée dans "erreur" pour que la
        collecte continue avec l'article suivant.
        """
        resultat = {"texte": "", "titre": "", "date": None, "url_finale": url, "erreur": None}
        if not self.autorise(url):
            resultat["erreur"] = "interdit par robots.txt"
            return resultat
        try:
            rep = self.get(url)
            resultat["url_finale"] = rep.url  # après d'éventuelles redirections
            # 1) Pages Arc (Le360...) : le texte structuré fait foi.
            texte = texte_depuis_fusion(rep.text)
            if texte is None:
                # 2) Cas général : trafilatura, sur le HTML déjà téléchargé
                #    (c'est nous qui contrôlons le délai et le user-agent).
                texte = trafilatura.extract(
                    rep.text,
                    url=rep.url,
                    include_comments=False,
                    include_tables=False,
                    favor_precision=True,  # mieux vaut un peu moins de texte que du bruit
                )
            resultat["texte"] = (texte or "").strip()
            # Date lue dans les métadonnées de la page (secours si le flux n'en a pas).
            meta = trafilatura.extract_metadata(rep.text, default_url=rep.url)
            if meta is not None and meta.date:
                resultat["date"] = meta.date  # chaîne "AAAA-MM-JJ"
            if meta is not None and meta.title:
                resultat["titre"] = meta.title  # utile quand on n'a pas de flux RSS (archive)
            # Texte vide, parasite ou paywall => échec (le texte est quand même
            # renvoyé : on le garde en base pour pouvoir l'inspecter).
            resultat["erreur"] = diagnostic_echec(resultat["texte"])
        except requests.RequestException as e:
            resultat["erreur"] = f"erreur HTTP : {e}"
        except Exception as e:  # sécurité : une page bizarre ne doit rien arrêter
            resultat["erreur"] = f"erreur d'extraction : {e!r}"
        return resultat
