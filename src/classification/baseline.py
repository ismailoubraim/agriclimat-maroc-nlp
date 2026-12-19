"""
Baselines du module 2 (pertinence) : règle par mots-clés et TF-IDF +
régression logistique.

Ce module contient ce qui sert à la fois à l'entraînement
(scripts/entrainer_baseline.py) et, plus tard, au classement des nouveaux
articles : il faut préparer le texte exactement de la même façon dans les
deux cas.

Entrée des modèles : titre normalisé + texte_normalise. JAMAIS type_source ni
source (D8) : ces champs ne servent qu'à évaluer par groupe.
"""

# Mots du thème, sous forme de lemmes (texte_normalise est lemmatisé et en
# minuscules). La liste reprend les thèmes de la section 2 du guide
# d'annotation (eau, climat, agriculture). Elle est fixée à l'avance, sans
# regarder les résultats : la règle ne s'ajuste sur aucune donnée.
MOTS_THEME = {
    # eau
    "eau", "hydrique", "barrage", "nappe", "dessalement", "irrigation",
    "irriguer", "oued", "assainissement",
    # climat
    "climat", "climatique", "sécheresse", "pluie", "précipitation",
    "pluviométrie", "pluviométrique", "inondation", "crue", "canicule",
    "météo", "météorologique",
    # agriculture
    "agriculture", "agricole", "agriculteur", "agrume", "cheptel", "élevage",
    "éleveur", "récolte", "céréale", "céréalier", "ormva", "agroalimentaire",
}


def preparer_texte(titre_normalise: str, texte_normalise: str) -> str:
    """Texte donné aux modèles : titre normalisé puis texte normalisé."""
    return f"{titre_normalise} {texte_normalise}"


def regle_mots_cles(texte: str) -> bool:
    """Pertinent si le texte contient au moins un mot du thème."""
    return any(jeton in MOTS_THEME for jeton in texte.split())
