"""
Détection des doublons exacts et des quasi-doublons (mêmes dépêches reprises
par plusieurs médias, souvent une dépêche MAP).

Méthode (journal, D11) :
- On découpe chaque texte propre en "shingles" : toutes les suites de 5 mots
  consécutifs. Deux reprises d'une même dépêche partagent la plupart de leurs
  suites, même si un média ajoute une phrase ou change le titre.
- Similarité de Jaccard  = |A ∩ B| / |A ∪ B|        (textes globalement identiques)
- Inclusion (containment) = |A ∩ B| / min(|A|, |B|) (un texte repris dans un
  texte plus long, ex. dépêche + paragraphe de contexte)
- Quasi-doublons si Jaccard >= 0,5 ou inclusion >= 0,8, et si les dates de
  publication sont à 3 jours d'écart au plus.
- Les paires forment des groupes (un groupe = une même information) ; dans
  chaque groupe on garde l'article le PLUS ANCIEN.

Calcul exact, sans bibliothèque spécialisée : suffisant pour quelques milliers
d'articles. Pour beaucoup plus, on passerait à MinHash/LSH (datasketch).
"""

import hashlib
import re
from datetime import timedelta

TAILLE_SHINGLE = 5
SEUIL_JACCARD = 0.5
SEUIL_INCLUSION = 0.8
FENETRE = timedelta(days=3)


def shingles(texte: str) -> set[tuple[str, ...]]:
    """Ensemble des suites de TAILLE_SHINGLE mots (en minuscules)."""
    mots = re.findall(r"\w+", texte.lower())
    return {tuple(mots[i:i + TAILLE_SHINGLE]) for i in range(len(mots) - TAILLE_SHINGLE + 1)}


def empreinte(texte: str) -> str:
    """Empreinte MD5 du texte (minuscules, espaces normalisées) : doublons exacts."""
    return hashlib.md5(" ".join(texte.lower().split()).encode("utf-8")).hexdigest()


def similarite(a: set, b: set) -> tuple[float, float]:
    """Renvoie (jaccard, inclusion) entre deux ensembles de shingles."""
    if not a or not b:
        return 0.0, 0.0
    commun = len(a & b)
    return commun / len(a | b), commun / min(len(a), len(b))


def date_ref(doc: dict):
    """Date utilisée pour comparer et ordonner (publication, sinon collecte)."""
    return doc.get("date_publication") or doc["date_collecte"]


def grouper(nouveaux: list[dict], existants: list[dict]) -> list[list[dict]]:
    """
    Regroupe les doublons. On compare chaque NOUVEL article à tous les autres
    (nouveaux et déjà gardés) ; les paires entre anciens ont déjà été
    comparées lors d'une exécution précédente.

    Chaque doc doit avoir : _id, texte_propre, date_publication/date_collecte.
    Renvoie la liste des groupes de taille >= 2.
    """
    tous = {d["_id"]: d for d in existants + nouveaux}
    sh = {i: shingles(d["texte_propre"]) for i, d in tous.items()}

    # Union-Find : structure classique pour fusionner des paires en groupes.
    parent = {i: i for i in tous}

    def racine(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    deja_compares = set()  # nouveaux déjà traités (évite de tester 2 fois une paire)
    for n in nouveaux:
        i = n["_id"]
        for j, autre in tous.items():
            if j == i or j in deja_compares:
                continue
            if abs(date_ref(n) - date_ref(autre)) > FENETRE:
                continue
            jac, inc = similarite(sh[i], sh[j])
            if jac >= SEUIL_JACCARD or inc >= SEUIL_INCLUSION:
                parent[racine(i)] = racine(j)
        deja_compares.add(i)

    groupes = {}
    for i in tous:
        groupes.setdefault(racine(i), []).append(tous[i])
    return [g for g in groupes.values() if len(g) > 1]


def choisir_original(groupe: list[dict]) -> dict:
    """L'article gardé : le plus ancien (puis le premier collecté à égalité)."""
    return min(groupe, key=lambda d: (date_ref(d), d["date_collecte"]))
