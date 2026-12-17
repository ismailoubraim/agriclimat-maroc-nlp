"""
Niveau 2 du prétraitement : texte normalisé, pour les méthodes "sac de mots"
(TF-IDF au module 2, LDA au module 6).

Ces méthodes ne voient que des mots isolés : on réduit donc les variations qui
n'apportent pas de sens pour elles :
- minuscules et lemmes (« barrages », « barrage » -> barrage ; « irriguent » -> irriguer) ;
- suppression des mots vides (le, de, et...) et de la ponctuation ;
- chaque nombre devient le jeton NUM (sinon « 45 », « 46 », « 2026 » seraient
  autant de mots rares sans intérêt) ;
- les unités sont unifiées (m³, m3, mètres cubes -> m3).
Les nombres exacts restent disponibles dans le texte propre (NER, extraction).

Outil : spaCy avec le modèle français fr_core_news_sm (petit, rapide, assez
bon pour la lemmatisation). On désactive l'analyse syntaxique et la NER, inutiles
ici, pour aller plus vite.
"""

import re

import spacy

MODELE = "fr_core_news_sm"
_nlp = None


def get_nlp():
    """Charge le modèle spaCy une seule fois (c'est lent : ~1 s)."""
    global _nlp
    if _nlp is None:
        _nlp = spacy.load(MODELE, disable=["parser", "ner"])
    return _nlp


# Remplacements appliqués AVANT spaCy (ordre important).
# 1) « 1 800 » -> « 1800 » : un nombre écrit avec un séparateur de milliers ne
#    doit faire qu'un seul jeton.
# 2) unités : plusieurs écritures -> une forme unique.
REMPLACEMENTS = [
    (r"(?<=\d)[ .](?=\d{3}\b)", ""),
    (r"\b(?:hm3|hm³|hectom[eè]tres? cubes?)\b", " hm3 "),
    (r"\b(?:m3|m³|m[eè]tres? cubes?)(?!\w)", " m3 "),
    (r"%|\bpour ?cent\b", " pourcent "),
    (r"\b(?:mm|millim[eè]tres?)\b", " mm "),
    (r"\b(?:ha|hectares?)\b", " ha "),
    (r"\b(?:dh|dhs|dirhams?|mad)\b", " dh "),
    (r"°\s?c\b|\bdegr[ée]s? celsius\b", " degre "),
]
RE_REMPLACEMENTS = [(re.compile(m, re.I), r) for m, r in REMPLACEMENTS]
UNITES = {"hm3", "m3", "pourcent", "mm", "ha", "dh", "degre"}
RE_NOMBRE = re.compile(r"^\d+(?:[.,]\d+)?$")


def _avant_spacy(texte: str) -> str:
    for motif, remplacement in RE_REMPLACEMENTS:
        texte = motif.sub(remplacement, texte)
    return texte


def _jetons(doc) -> list[str]:
    """Transforme un Doc spaCy en liste de jetons normalisés."""
    mots_vides = get_nlp().Defaults.stop_words  # liste française de spaCy
    sortie = []
    for tok in doc:
        if tok.is_space or tok.is_punct:
            continue
        forme = tok.lower_
        lemme = tok.lemma_.lower()
        if forme in UNITES:
            sortie.append(forme)
        elif tok.like_num or RE_NOMBRE.match(forme):
            sortie.append("NUM")
        # Mot vide testé sur la forme ET sur le lemme : « était » ou
        # « nouvelles » ne sont pas dans la liste, mais « être » et « nouveau » oui.
        elif tok.is_stop or lemme in mots_vides or len(forme) < 2 \
                or not any(c.isalpha() for c in forme):
            continue
        else:
            sortie.append(lemme)
    return sortie


def normaliser(textes: list[str], taille_lot: int = 32) -> list[str]:
    """
    Normalise une liste de textes propres. Renvoie des chaînes de jetons
    séparés par des espaces (format attendu par TfidfVectorizer ou gensim).
    nlp.pipe traite les textes par lots : bien plus rapide qu'un par un.
    """
    nlp = get_nlp()
    textes = [_avant_spacy(t) for t in textes]
    return [" ".join(_jetons(doc)) for doc in nlp.pipe(textes, batch_size=taille_lot)]
