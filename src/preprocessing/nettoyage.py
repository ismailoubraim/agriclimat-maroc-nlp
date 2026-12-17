"""
Niveau 1 du prétraitement : texte propre, filtres et langue.

Le "texte propre" garde le texte naturel (casse, ponctuation, mots vides,
nombres) : il sert à CamemBERT, au NER, à l'extraction de faits et au résumé.
On n'enlève que ce qui n'appartient pas à l'article : encarts « Lire aussi »,
signatures, intertitres fixes d'un média, tweets intégrés, URL...

Le texte brut (champ "texte") n'est jamais modifié.
"""

import re
import unicodedata

from langdetect import DetectorFactory, LangDetectException, detect

from src.collect.fetch import diagnostic_echec

# Seuil validé (journal, D11) : en dessous, l'article est écarté.
LONGUEUR_MIN = 150

# langdetect est aléatoire par défaut : une graine fixe rend le résultat
# reproductible d'une exécution à l'autre.
DetectorFactory.seed = 0

# --- 1. Normalisation des caractères ----------------------------------------
# Espaces spéciales fréquentes en français (insécable avant « : ; ? ! % »,
# espace fine...) -> espace normale. Caractères invisibles -> supprimés.
ESPACES_SPECIALES = dict.fromkeys(map(ord, "      "), " ")
INVISIBLES = dict.fromkeys(map(ord, "​‌‍‎‏﻿­"), None)
APOSTROPHES = dict.fromkeys(map(ord, "’‘ʼ´"), "'")
RE_URL = re.compile(r"https?://\S+|www\.\S+|pic\.twitter\.com/\S+")

# --- 2. Lignes à supprimer (toutes sources) ---------------------------------
# Chaque motif décrit une LIGNE ENTIÈRE (on ne touche pas aux phrases).
LIGNES_A_SUPPRIMER = [
    r"(?:>\s*)?(?:à )?lire aussi\b.*",              # « Lire aussi | titre », « > Lire aussi : »
    r"voir aussi\b.*",
    r"voir cette publication sur (?:instagram|facebook|x|twitter)",
    r".*pic\.twitter\.com/\S+.*",                   # tweet intégré (Le360)
    r"—\s.*\(@\w+\).*",                             # attribution de tweet « — Nom (@compte) date »
    r"(?:\w+\s)?\(?avec (?:map|afp|reuters|ap)\)?",  # « (Avec MAP) », « Challenge (Avec AFP) »
    r".{1,60}\s/\sles inspirations éco",           # signature LesEco
]
RE_LIGNES = [re.compile(rf"^{m}$", re.I) for m in LIGNES_A_SUPPRIMER]

# --- 3. Règles propres à une source ------------------------------------------
# "couper_a" : à partir de cette ligne, tout le reste est supprimé (blocs de
#              liens vers d'autres articles, toujours placés en fin de texte).
# "lignes"   : lignes exactes à supprimer (intertitres fixes du média : ils
#              signeraient la source et le classifieur pourrait apprendre
#              « TelQuel » au lieu du sujet).
REGLES_SOURCES = {
    # Médias24 : « à lire aussi » ouvre un bloc de liens vers d'autres articles
    # (titre + chapeau) ; « je m'abonne » et « à découvrir » sont des éléments
    # d'interface en fin d'article (le 1er signale un article abonnés tronqué).
    "Medias24": {"couper_a": ["à lire aussi", "je m'abonne", "à découvrir"]},
    "SNRTnews": {"couper_a": ["articles en relation"]},
    "TelQuel": {"lignes": [
        "ce qu'il s'est passé", "pourquoi c'est important", "à suivre",
        "pour aller plus loin", "ce qu'il a dit", "ce qu'elle a dit",
        "ce qui est prévu", "ce qu'il faut suivre", "le contexte",
    ]},
}


# --- 4. Articles tronqués par un paywall ------------------------------------
# Lignes qui signalent que la suite de l'article est réservée aux abonnés
# (on n'a alors que le début, souvent le chapeau). L'article est GARDÉ, mais
# marqué tronque=True (journal, D14). Compléter la liste si besoin.
MARQUEURS_TRONCATURE = {
    "je m'abonne",  # Médias24
}


def est_tronque(texte: str) -> bool:
    """Vrai si le texte BRUT contient une ligne marquant une coupure par paywall."""
    t = (texte or "").translate(APOSTROPHES)
    return any(ligne.strip().lower() in MARQUEURS_TRONCATURE for ligne in t.split("\n"))


def nettoyer(texte: str, source: str) -> str:
    """Renvoie le texte propre d'un article (paragraphes séparés par \\n)."""
    t = unicodedata.normalize("NFC", texte or "")  # forme canonique des accents
    t = t.translate(ESPACES_SPECIALES).translate(INVISIBLES).translate(APOSTROPHES)
    regles = REGLES_SOURCES.get(source, {})
    couper_a = set(regles.get("couper_a", []))
    lignes_source = set(regles.get("lignes", []))

    lignes_gardees = []
    for ligne in t.split("\n"):
        ligne = re.sub(r"[ \t]+", " ", ligne).strip()
        cle = ligne.lower()
        if cle in couper_a:
            break                       # tout ce qui suit est un bloc de liens
        if not ligne or cle in lignes_source:
            continue
        if any(m.match(ligne) for m in RE_LIGNES):
            continue
        ligne = RE_URL.sub("", ligne).strip()
        if ligne:
            lignes_gardees.append(ligne)
    return "\n".join(lignes_gardees)


def detecter_langue(texte: str) -> str:
    """Code ISO de la langue ("fr", "en", "es"...), ou "inconnue"."""
    try:
        # Les 2 000 premiers caractères suffisent et accélèrent la détection.
        return detect(texte[:2000])
    except LangDetectException:  # texte sans lettres
        return "inconnue"


def raison_exclusion(texte_propre: str, langue: str) -> str | None:
    """
    Applique les filtres dans l'ordre ; la première raison trouvée l'emporte.
    Renvoie None si l'article est gardé.
    """
    if not texte_propre:
        return "texte_vide"
    if diagnostic_echec(texte_propre):          # parasite ou paywall (module 0)
        return "extraction_invalide"
    if len(texte_propre) < LONGUEUR_MIN:
        return "texte_trop_court"
    if langue != "fr":
        return "langue_non_fr"
    return None
