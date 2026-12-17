"""
Téléchargement "poli" des pages web et extraction du texte avec trafilatura.

Règles de politesse appliquées :
1. User-agent clair qui dit qui nous sommes (pas de déguisement en navigateur).
2. Délai minimum entre deux requêtes vers le MÊME site (on mémorise l'heure de
   la dernière requête par domaine).
3. Respect du fichier robots.txt de chaque site.
4. Timeout : on n'attend pas indéfiniment une page qui ne répond pas.

Choix technique : trafilatura est une bibliothèque spécialisée dans l'extraction
du "texte principal" d'une page (sans menus, pubs, commentaires...). Elle est
bien évaluée sur ce type de tâche et gère bien le français.
"""

import logging
import time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests
import trafilatura

from src.collect.urls import domaine

log = logging.getLogger(__name__)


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

    # --- Politesse -----------------------------------------------------------
    def _attendre(self, url: str) -> None:
        """Attend si la dernière requête vers ce domaine est trop récente."""
        dom = domaine(url)
        ecoule = time.monotonic() - self._derniere_requete.get(dom, 0.0)
        if ecoule < self.delai:
            time.sleep(self.delai - ecoule)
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
            except requests.RequestException as e:
                log.warning("robots.txt illisible pour %s (%s) : on continue", dom, e)
                parseur = None
            self._robots[dom] = parseur
        parseur = self._robots[dom]
        return True if parseur is None else parseur.can_fetch(self.user_agent, url)

    # --- Requêtes ------------------------------------------------------------
    def get(self, url: str) -> requests.Response:
        """GET poli (délai + timeout). Lève une exception en cas d'erreur HTTP."""
        self._attendre(url)
        rep = self.session.get(url, timeout=self.timeout, allow_redirects=True)
        rep.raise_for_status()
        return rep

    def extraire_article(self, url: str) -> dict:
        """
        Télécharge une page et extrait son texte principal.

        Renvoie un dict {"texte", "date", "url_finale", "erreur"} ; ne lève
        jamais d'exception : une erreur est renvoyée dans "erreur" pour que la
        collecte continue avec l'article suivant.
        """
        resultat = {"texte": "", "date": None, "url_finale": url, "erreur": None}
        if not self.autorise(url):
            resultat["erreur"] = "interdit par robots.txt"
            return resultat
        try:
            rep = self.get(url)
            resultat["url_finale"] = rep.url  # après d'éventuelles redirections
            # On donne à trafilatura le HTML déjà téléchargé (c'est nous qui
            # contrôlons le délai et le user-agent, pas trafilatura).
            texte = trafilatura.extract(
                rep.text,
                url=rep.url,
                include_comments=False,
                include_tables=False,
                favor_precision=True,  # mieux vaut un peu moins de texte que du bruit
            )
            resultat["texte"] = texte or ""
            # Date lue dans les métadonnées de la page (secours si le flux n'en a pas).
            meta = trafilatura.extract_metadata(rep.text, default_url=rep.url)
            if meta is not None and meta.date:
                resultat["date"] = meta.date  # chaîne "AAAA-MM-JJ"
            if not resultat["texte"]:
                resultat["erreur"] = "trafilatura n'a trouvé aucun texte"
        except requests.RequestException as e:
            resultat["erreur"] = f"erreur HTTP : {e}"
        except Exception as e:  # sécurité : une page bizarre ne doit rien arrêter
            resultat["erreur"] = f"erreur d'extraction : {e!r}"
        return resultat
