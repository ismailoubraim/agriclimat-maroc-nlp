"""
Normalisation des noms (module 4) : deux écritures d'un même nom doivent donner
la même clé. « Bin El-Ouidane », « Bine El Ouidane » et « Ben Al Ouidane »
deviennent ("ben", "al", "ouidane").

Les noms de référence et leurs variantes sont dans config/dictionnaires.yaml.
"""

import re
import unicodedata

import yaml

from src.config import DOSSIER_CONFIG, charger_sources

MOT = re.compile(r"[^\W_]+")
ARTICLES = {"l", "la", "le", "les", "d", "de", "du", "des"}
EQUIVALENTS = {"al": "al", "el": "al", "ibn": "ben", "bin": "ben", "bine": "ben", "ben": "ben"}


def cle_mot(mot: str) -> str:
    """Un mot sans casse, accents, lettres doublées ni marque de pluriel."""
    m = "".join(c for c in unicodedata.normalize("NFD", mot.lower()) if not unicodedata.combining(c))
    m = m.replace("œ", "oe")
    if m in EQUIVALENTS:
        return EQUIVALENTS[m]
    if re.fullmatch(r"[ivx]+", m):  # chiffre romain : « Hassan II » n'est pas « Hassan I »
        return m
    m = re.sub(r"([a-z])\1", r"\1", m)
    return m[:-1] if len(m) > 3 and m[-1] in "sx" else m


def cle(nom: str) -> tuple[str, ...]:
    """Clé de comparaison d'un nom complet (articles et « de » retirés)."""
    return tuple(c for c in map(cle_mot, MOT.findall(nom)) if c not in ARTICLES)


def _charger() -> dict:
    with open(DOSSIER_CONFIG / "dictionnaires.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


DICO = _charger()
LIEUX = {n: {"lat": v[0], "lon": v[1], "region": v[2]} for n, v in DICO["lieux"].items()}
BARRAGES = {n: v[0] for n, v in DICO["barrages"].items()}

# INDEX[type][clé] = nom de référence
INDEX = {"LIEU": {}, "BARRAGE": {}, "ORGANISME": {}, "CULTURE": {}}
for _type, _table, _variantes in (
        ("LIEU", "lieux", lambda v: v[3]), ("BARRAGE", "barrages", lambda v: v[1]),
        ("ORGANISME", "organismes", lambda v: v), ("CULTURE", "cultures", lambda v: v)):
    for _nom, _v in DICO[_table].items():
        for _forme in [str(_nom), *_variantes(_v)]:
            INDEX[_type][cle(_forme)] = str(_nom)

# Noms à ne jamais compter comme entités : le pays lui-même, les médias, les
# programmes et quelques mots que les modèles prennent pour des noms propres.
EXCLUS = {cle(n) for n in (
    "Maroc", "Royaume", "Royaume du Maroc", "État", "Gouvernement", "Exécutif", "Parlement",
    "Covid", "Covid-19", "Coronavirus", "Génération Green", "Plan Maroc Vert", "PMV", "PNAEPI",
    "Aïd", "Aïd Al-Adha", "Ramadan", "Majesté", "Sa Majesté", "SM", "Sa Majesté le Roi", "Roi",
    "El Niño", "Maa Dialna", "SIAM", "Conseil des ministres", "Conseil de gouvernement",
    "Bulletin officiel", "Souverain", "DH", "MDH", "MMDH", "Mm3", "PIB", "TVA",
    "Le Desk", "Le Matin", "L'Économiste", "Libération", "Assabah", "Al Massae", "Reuters", "AFP",
    "Aujourd'hui le Maroc", "Finances News Hebdo", "Bladi", "La Vie éco", "Hespress", "AgriMaroc",
    "Nord", "Sud", "Est", "Ouest", "Centre", "Région du Nord", "Commune", "Institut", "Fédération",
    "Agence", "Office", "National", "Eau", "Eaux", "Forêts", "Pêche", "Agriculture",
    "MAP", "SNRTnews", "SNRT", "Le360", "LesEco", "TelQuel", "Yabiladi", "Challenge", "Medias24")}
EXCLUS |= {cle(f["nom"]) for f in charger_sources().get("flux_rss", [])}


def nom_reference(nom: str, type_entite: str) -> str:
    """Nom de référence s'il est connu, sinon le nom tel quel (espaces nettoyés)."""
    return INDEX[type_entite].get(cle(nom), " ".join(nom.split()))


FIN_PHRASE = re.compile(r"(?<=[.!?…])[\s»”\"]+(?=[A-ZÀ-ÝŒ«“\"(–-])")


def decouper_phrases(texte: str) -> list[tuple[int, str]]:
    """Phrases du texte avec leur position : [(début, phrase)]."""
    phrases, debut = [], 0
    for ligne in re.finditer(r"[^\n]+", texte):
        debut = ligne.start()
        for coupe in FIN_PHRASE.finditer(ligne.group()):
            fin = ligne.start() + coupe.start()
            phrases.append((debut, texte[debut:fin]))
            debut = ligne.start() + coupe.end()
        phrases.append((debut, texte[debut:ligne.end()]))
    return [(d, p) for d, p in phrases if p.strip()]
