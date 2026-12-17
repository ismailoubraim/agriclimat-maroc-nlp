"""
Schéma d'un document "article" stocké dans MongoDB.

MongoDB n'impose pas de schéma : c'est donc à nous de garantir que tous les
documents ont la même forme. On passe TOUJOURS par nouvel_article() pour en
créer un, ainsi la structure est définie à un seul endroit.
"""

from datetime import datetime, timezone

# Valeurs possibles du champ "statut". Les modules suivants le mettront à jour
# (ex. "pretraite" après le module 1).
STATUT_BRUT = "brut"                          # collecté, texte extrait
STATUT_ECHEC_EXTRACTION = "echec_extraction"  # collecté, mais texte vide/absent


def nouvel_article(
    titre: str,
    url: str,
    source: str,
    type_source: str,
    texte: str = "",
    date_publication: datetime | None = None,
    requete: str | None = None,
    resume_rss: str = "",
) -> dict:
    """
    Construit un document article prêt à être inséré.

    Champs :
    - titre, texte, url, source   : contenu et origine de l'article
    - date_publication            : date donnée par le flux ou la page (peut être None)
    - date_collecte               : date à laquelle NOUS l'avons collecté (UTC)
    - langue                      : vide pour l'instant, rempli au module 1
    - statut                      : "brut", ou "echec_extraction" si pas de texte
    - type_source                 : "rss" (flux d'un média) ou "google_news"
    - requete                     : mot-clé Google News ayant trouvé l'article
                                    (None pour les flux RSS des médias).
                                    ATTENTION : ce champ ne doit JAMAIS servir de
                                    feature à un classifieur. Il est très corrélé
                                    à la pertinence (on a cherché "barrage Souss"),
                                    le modèle apprendrait ce raccourci au lieu de
                                    lire le texte : fuite d'information (data
                                    leakage) et performances trompeuses. Il sert
                                    uniquement à analyser le biais de collecte.
    - resume_rss                  : description fournie par le flux (texte de
                                    secours si l'extraction échoue)
    """
    texte = (texte or "").strip()
    return {
        "titre": (titre or "").strip(),
        "texte": texte,
        "date_publication": date_publication,
        "source": source,
        "url": url,
        "date_collecte": datetime.now(timezone.utc),
        "langue": "",
        "statut": STATUT_BRUT if texte else STATUT_ECHEC_EXTRACTION,
        "type_source": type_source,
        "requete": requete,
        "resume_rss": (resume_rss or "").strip(),
    }
