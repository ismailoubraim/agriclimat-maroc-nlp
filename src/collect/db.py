"""
Connexion à MongoDB et opérations de base sur la collection "articles".

Choix technique : l'anti-doublon repose sur un INDEX UNIQUE sur le champ "url".
C'est MongoDB lui-même qui refuse un second document avec la même URL : c'est
plus fiable qu'une vérification "à la main" en Python (pas de cas oublié, même
si deux collectes tournaient en même temps).
"""

from pymongo import ASCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError

from src.config import NOM_BASE, NOM_COLLECTION, get_mongo_uri

# On garde un seul client pour tout le programme : MongoClient gère lui-même un
# "pool" de connexions, il ne faut pas en recréer un à chaque requête.
_client = None


def get_client() -> MongoClient:
    """Renvoie le client MongoDB (créé une seule fois)."""
    global _client
    if _client is None:
        # serverSelectionTimeoutMS : on abandonne au bout de 5 s si le serveur
        # ne répond pas, au lieu d'attendre 30 s par défaut.
        _client = MongoClient(get_mongo_uri(), serverSelectionTimeoutMS=5000)
    return _client


def get_collection() -> Collection:
    """Renvoie la collection nlp_souss.articles."""
    return get_client()[NOM_BASE][NOM_COLLECTION]


def creer_index(collection: Collection | None = None) -> None:
    """
    Crée les index de la collection. Sans danger si on l'appelle plusieurs
    fois : MongoDB ne recrée pas un index qui existe déjà.
    """
    collection = collection if collection is not None else get_collection()
    # Index unique : empêche les doublons d'URL.
    collection.create_index([("url", ASCENDING)], unique=True, name="url_unique")
    # Index simples pour accélérer les requêtes des modules suivants
    # (ex. "tous les articles au statut brut", "articles d'une source").
    collection.create_index([("statut", ASCENDING)], name="statut")
    collection.create_index([("source", ASCENDING)], name="source")


def url_existe(url: str, collection: Collection | None = None) -> bool:
    """Vrai si un article avec cette URL est déjà en base."""
    collection = collection if collection is not None else get_collection()
    return collection.count_documents({"url": url}, limit=1) > 0


def inserer_article(doc: dict, collection: Collection | None = None) -> bool:
    """
    Insère un article. Renvoie True s'il a été inséré, False s'il existait
    déjà (même URL). Aucune exception n'est levée pour un doublon.
    """
    collection = collection if collection is not None else get_collection()
    try:
        collection.insert_one(doc)
        return True
    except DuplicateKeyError:
        return False
