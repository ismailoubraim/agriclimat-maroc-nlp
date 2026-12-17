"""
Normalisation des URL.

Pourquoi ? L'index unique compare les URL caractère par caractère. Or un même
article peut apparaître sous plusieurs formes :
    https://site.ma/article-123/?utm_source=rss&utm_medium=feed
    https://site.ma/article-123#commentaires
    https://SITE.ma/article-123
Sans normalisation, ce seraient 3 documents différents => doublons.
"""

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# Paramètres de suivi (tracking) à supprimer : ils ne changent pas le contenu
# de la page, ils servent seulement aux statistiques des sites.
PREFIXES_SUIVI = ("utm_",)
# Liste volontairement prudente : on ne retire que des paramètres connus pour
# être du suivi. Retirer un paramètre "utile" (ex. ?id=123) mènerait à une
# autre page, ce qui serait pire qu'un doublon.
PARAMS_SUIVI = {
    "fbclid", "gclid", "dclid", "msclkid", "yclid", "mc_cid", "mc_eid",
    "igshid", "ref_src", "xtor", "at_medium", "at_campaign", "cmpid", "ito",
}


def normaliser_url(url: str) -> str:
    """
    Renvoie une forme canonique de l'URL :
    - schéma et nom de domaine en minuscules ;
    - paramètres de suivi supprimés (utm_*, fbclid, ...), les autres triés ;
    - fragment (#...) supprimé ;
    - slash final supprimé (sauf pour la racine du site).
    """
    url = (url or "").strip()
    parties = urlsplit(url)

    # On garde les paramètres "utiles" (ex. ?id=123), triés pour que l'ordre
    # n'ait pas d'importance (?a=1&b=2 == ?b=2&a=1).
    params = [
        (cle, valeur)
        for cle, valeur in parse_qsl(parties.query, keep_blank_values=True)
        if not cle.lower().startswith(PREFIXES_SUIVI) and cle.lower() not in PARAMS_SUIVI
    ]
    query = urlencode(sorted(params))

    chemin = parties.path
    if len(chemin) > 1:
        chemin = chemin.rstrip("/")

    return urlunsplit((
        parties.scheme.lower(),
        parties.netloc.lower(),
        chemin,
        query,
        "",  # fragment supprimé
    ))


def domaine(url: str) -> str:
    """Renvoie le nom de domaine d'une URL (ex. 'fr.hespress.com')."""
    return urlsplit(url).netloc.lower()
