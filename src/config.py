"""
Configuration commune à tout le projet.

- Chemins du projet (calculés à partir de l'emplacement de ce fichier, pour que
  le code fonctionne quel que soit le dossier courant : terminal, notebook, Colab).
- Lecture du fichier .env (variables secrètes, ex. MONGO_URI).
- Lecture de config/sources.yaml (sources et mots-clés de collecte).
"""

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

# --- Chemins ---------------------------------------------------------------
# Ce fichier est dans src/, donc la racine du projet est le dossier parent.
RACINE = Path(__file__).resolve().parent.parent
DOSSIER_CONFIG = RACINE / "config"
DOSSIER_DATA = RACINE / "data"
DOSSIER_RAW = DOSSIER_DATA / "raw"
DOSSIER_PROCESSED = DOSSIER_DATA / "processed"
DOSSIER_ANNOTATED = DOSSIER_DATA / "annotated"
DOSSIER_MODELS = RACINE / "models"

FICHIER_SOURCES = DOSSIER_CONFIG / "sources.yaml"

# --- Variables d'environnement ----------------------------------------------
# load_dotenv lit le fichier .env et place ses variables dans os.environ.
# Si .env n'existe pas (ex. sur Colab), rien ne se passe : on peut alors définir
# les variables autrement (os.environ[...] = ...).
load_dotenv(RACINE / ".env")

# Nom de la base et de la collection (fixés par le projet, pas secrets).
NOM_BASE = os.getenv("MONGO_DB", "nlp_souss")
NOM_COLLECTION = "articles"


def get_mongo_uri() -> str:
    """Renvoie la chaîne de connexion MongoDB lue depuis l'environnement."""
    uri = os.getenv("MONGO_URI")
    if not uri:
        raise RuntimeError(
            "La variable MONGO_URI est introuvable. Copie .env.example en .env "
            "et renseigne MONGO_URI (ex. mongodb://localhost:27017)."
        )
    return uri


def charger_sources(chemin: Path = FICHIER_SOURCES) -> dict:
    """Charge le fichier YAML des sources de collecte et le renvoie en dict."""
    with open(chemin, encoding="utf-8") as f:
        return yaml.safe_load(f)
