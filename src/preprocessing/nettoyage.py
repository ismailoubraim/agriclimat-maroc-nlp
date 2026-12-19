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


# --- 4. Noms de médias et formules de reprise (fuite de source, D28) -------
# Un nom de média (« consultée par TelQuel », « rapporte le quotidien
# Assabah ») ou une formule propre à un site signe la provenance : le
# classifieur apprendrait le site au lieu du sujet. On les retire du texte
# propre (et donc du texte normalisé, calculé à partir de lui).
#
# Seuls les noms SANS AMBIGUÏTÉ sont retirés partout. Les noms qui sont aussi
# des mots courants (Challenge, Le Matin, Aujourd'hui le Maroc, SNRT) ne sont
# retirés que dans une formule de reprise (« selon Challenge »...).
NOMS_MEDIAS = [
    r"Le360(?: Sport)?", r"Hespress(?: F[Rr])?", r"Tel ?[Qq]uel", r"M[ée]dias ?24",
    r"SNRT ?news", r"Les ?[ÉE]co", r"Yabiladi", r"Agri ?[Mm]aroc(?: 360°)?",
    r"Assabah", r"Al Akhbar", r"Al Ahdath(?: Al Maghribia)?", r"L'[ÉE]conomiste",
    r"Les Inspirations [ÉE]co", r"Fresh ?[Pp]laza", r"Fructidor", r"Hortoinfo",
    r"Finance News(?: Hebdo)?", r"Maroc Diplomatique", r"La Vie [ÉE]co",
    r"Le Matin du Sahara(?: et du Maghreb)?", r"(?:la )?MAP",
]
NOMS_AMBIGUS = [r"Challenge", r"Le Matin", r"Aujourd'hui le Maroc", r"SNRT"]
_N = "|".join(NOMS_MEDIAS)
_NA = "|".join(NOMS_MEDIAS + NOMS_AMBIGUS)
# Désignation d'un média : « le quotidien Assabah », « nos confrères de X »...
_MEDIA = (rf"(?:(?:le|du|au) (?:quotidien|journal|site|magazine|média|confrère)"
          rf"(?: \w+)? |l'hebdomadaire |nos confrères (?:de |d')?)?(?:{_NA})")
# Fin de formule fréquente : « dans son édition du jeudi 17 décembre ».
_EDITION = r"(?:,? dans (?:son|sa) (?:édition|numéro|version)[^,.;:»]*)?"
_VERBES = (r"rapporte|rapportent|indique|précise|explique|écrit|souligne|note|"
           r"relève|relaie|ajoute|révèle|affirme|annonce|signale|poursuit|apprend|"
           r"rappelle|informe|confesse|détaille|conclut|fait remarquer|fait savoir")

FORMULES_REPRISE = [
    # « …, rapporte le quotidien Assabah dans son édition du jeudi. »
    rf",? (?:{_VERBES}|nous apprend) {_MEDIA}{_EDITION}",
    # « Selon le quotidien Assabah, dans son édition du jeudi, … »
    rf"\b(?:[Ss]elon|[Dd]'après|[Cc]ité par|[Rr]epris par) {_MEDIA}{_EDITION},? ",
    # « …, consultée par TelQuel », « … parvenu jeudi à Challenge »
    rf",? (?:consulté|consultée|consultés|consultées|parvenu|parvenue|obtenu|obtenue)"
    rf"(?: \w+)?(?: \d+ \w+)? (?:par|à) {_MEDIA}",
    # « …, cité par FreshPlaza », « … rapportées par Hespress »
    rf",? (?:cité|citée|cités|repris|reprise|rapporté|rapportée|rapportées|rapportés)"
    rf"(?: \w+)? par {_MEDIA}{_EDITION}",
    # « Dans une déclaration à la MAP, … » -> « Dans une déclaration, … »
    rf"(?<=déclaration) (?:accordée )?à {_MEDIA}",
    rf"(?<=entretien) (?:accordé )?(?:à|au) {_MEDIA}",
    # Préposition + média après un verbe : « Interrogé par Le360 sur… » ->
    # « Interrogé sur… », « a déclaré à Hespress que… » -> « a déclaré que… »,
    # « selon les sources de Hespress, … » -> « selon les sources, … ».
    rf"(?<=\w) (?:par|à|au|pour|de) {_MEDIA}(?=[\s,.;:]|$)",
    # Reprise sans nom, typique des revues de presse : « …, ajoute le
    # quotidien. », « …, repris par le quotidien », « les sources du
    # quotidien » -> « les sources ».
    rf",? (?:{_VERBES}|repris par|cité par) (?:le|ce|du) (?:quotidien|journal|confrère)\b{_EDITION}",
    r"(?<=sources) du (?:quotidien|journal)\b",
]
RE_FORMULES = [re.compile(m) for m in FORMULES_REPRISE]
# Adresse d'un site cité : « fr.hespress.com », « LESECO.ma » (casse ignorée).
RE_DOMAINES = re.compile(
    r"\b(?:fr\.)?(?:hespress|le360|telquel|medias24|leseco|yabiladi|agrimaroc|snrtnews|"
    r"lavieeco|challenge|aujourdhui)\.(?:ma|com|press)\b", re.I)
RE_NOMS = re.compile(rf"(?<![\w'-])(?:{_N})(?![\w-])")

# Lignes entières qui signent un média : signature et date de mise en ligne
# (« Par Le360 (avec MAP) », « Le 16/12/2026 à 19h49 »), « Source : … »,
# encart publicitaire d'Agrimaroc, invitation à suivre un média.
LIGNES_SIGNATURE = [
    r"par [^,.;:!?«»]{1,50}",                       # « Par Le360 (avec MAP) », « Par Nom Prénom »
    r"le \d{1,2}/\d{1,2}/\d{4} à \d{1,2}h\d{2}",     # date de mise en ligne Le360
    r"\w+ \d{1,2} \w+ \d{4} - \d{1,2}:\d{2}",        # « mardi 13 juin 2023 - 15:26 » (Hespress)
    r"sources? ?: .{1,80}",                          # « Source : MAP »
    r"360°",
    r"agri ?maroc 360°.*",
    r"suivez les dernières actualités de .*",
]
RE_SIGNATURES = [re.compile(rf"^{m}$", re.I) for m in LIGNES_SIGNATURE]


def retirer_mentions_source(ligne: str) -> str:
    """Retire les formules de reprise, puis les noms de médias restants."""
    avant = ligne
    for motif in RE_FORMULES:
        ligne = motif.sub("", ligne)
    ligne = RE_DOMAINES.sub("", ligne)
    ligne = RE_NOMS.sub("", ligne)
    if ligne == avant:
        return ligne  # rien retiré : la ligne reste telle quelle
    # Nettoyage des restes (seulement sur les lignes modifiées) : espaces
    # doubles, espace laissée avant une virgule ou un point, parenthèses ou
    # virgules vides.
    ligne = re.sub(r"\(\s*\)", "", ligne)
    ligne = re.sub(r"\s+([,.)])", r"\1", ligne)
    ligne = re.sub(r",\s*,", ",", ligne)
    ligne = re.sub(r"\s{2,}", " ", ligne).strip(" ,")
    # Une phrase qui commençait par « Selon X, … » commence maintenant par une
    # minuscule : on remet la majuscule qu'avait la ligne d'origine.
    if ligne and avant[:1].isupper():
        ligne = ligne[:1].upper() + ligne[1:]
    return ligne


# --- 5. Titres : marqueurs de rubrique (fuite de source, D31) --------------
# Chaque média a ses propres étiquettes de rubrique dans les titres (Le360 :
# « Revue du web. », « Interview360. » ; TelQuel : « [Tribune] » ; LesEco :
# « (VIDEO) », « (Edito) » ; MAP : « (Bulletin d'alerte) »...). Elles disent
# QUI publie, pas DE QUOI parle l'article : on les retire.
_RUBRIQUES = (r"vid[ée]os?|photos?|diaporama|live|direct|exclusif|tribune|[ée]dito|"
              r"[ée]ditorial|chronique|interview|entretien|infographie|podcast|"
              r"bulletin d'alerte|revue du web|revue de presse|opinion|analyse|"
              r"reportage|portrait|décryptage|breaking|urgent|\w+360")
MARQUEURS_TITRE = [
    rf"\[\s*(?:{_RUBRIQUES})\s*\]",            # « [Tribune] », « [Vidéo] »
    rf"\(\s*(?:{_RUBRIQUES})\s*\)",            # « (VIDEO) », « (Edito) »
    rf"^(?:{_RUBRIQUES})\s*[.:|-]\s*",         # « Revue du web. », « Interview360: »
    r"(?<![\w'-])\w+360(?![\w-])",             # « Interview360 », « Vidéo360 » ailleurs
]
RE_MARQUEURS_TITRE = [re.compile(m, re.I) for m in MARQUEURS_TITRE]


def nettoyer_titre(titre: str) -> str:
    """
    Titre propre : mêmes caractères normalisés que texte_propre, sans
    marqueurs de rubrique ni noms de médias. Le champ "titre" n'est pas modifié.
    """
    t = unicodedata.normalize("NFC", titre or "")
    t = t.translate(ESPACES_SPECIALES).translate(INVISIBLES).translate(APOSTROPHES)
    t = re.sub(r"\s+", " ", t).strip()
    avant = t
    for motif in RE_MARQUEURS_TITRE:
        t = motif.sub(" ", t)
    t = retirer_mentions_source(re.sub(r"\s{2,}", " ", t).strip())
    if t != avant:
        # Restes : préposition finale (« les plus lus de la semaine sur »),
        # ponctuation en début de titre, majuscule perdue.
        t = re.sub(r"\s+(?:sur|de|par|à|au|du|des)$", "", t)
        t = re.sub(r"^[\s.:|,-]+", "", t).strip()
        if t and avant[:1].isupper():
            t = t[:1].upper() + t[1:]
    return t


# --- 6. Articles tronqués par un paywall ------------------------------------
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
        if any(m.match(ligne) for m in RE_LIGNES) or any(m.match(ligne) for m in RE_SIGNATURES):
            continue
        ligne = retirer_mentions_source(RE_URL.sub("", ligne).strip())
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
