"""
Thèmes (module 6) : ce qui sert à la fois à la comparaison
(scripts/comparer_themes.py) et à l'attribution quotidienne
(scripts/traiter_articles.py).

- LDA (gensim) lit texte_normalise (lemmes) ;
- BERTopic lit titre_propre + début de texte_propre, transformés en vecteurs
  par un modèle de phrases multilingue.
"""

import re

MODELE_PHRASES = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
# Lemmes présents partout dans ce corpus : ils n'aident à distinguer aucun thème.
VIDES = {"num", "pourcent", "maroc", "marocain", "national", "royaume", "an", "année", "dh",
         "ministre", "ministère", "selon", "million", "milliard", "dirham", "mois", "jour",
         "monsieur", "mohammed", "mohamed", "faire", "mettre", "permettre", "annoncer", "indiquer"}


def jetons(article: dict) -> list[str]:
    """Lemmes utiles de l'article (LDA, et cohérence des deux méthodes)."""
    return [m for m in article["texte_normalise"].split()
            if len(m) > 2 and m.lower() not in VIDES and re.search(r"[a-zà-ÿ]", m)]


def texte_bertopic(article: dict) -> str:
    """Le modèle de phrases lit environ 128 jetons : titre et début du texte."""
    return f"{article['titre_propre']}. {article['texte_propre'][:600]}"
