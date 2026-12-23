"""
Extraction des entités (module 4) : LIEU, BARRAGE, ORGANISME, CULTURE.

Deux sources d'information :
- un modèle générique (spaCy ou CamemBERT NER), qui reconnaît lieux (LOC) et
  organismes (ORG), mais ni les barrages ni les cultures ;
- des dictionnaires (config/dictionnaires.yaml) et quelques motifs
  (« ministère de… », « Agence du bassin hydraulique de… »).

`extraire(texte, spans)` combine les deux ; `extraire_modele_seul` ne garde que
le modèle, pour la comparaison. Toutes les sorties passent par la même
normalisation des noms (src/ner/noms.py).
"""

import re
from collections import Counter

from src.ner.noms import (ARTICLES, BARRAGES, EXCLUS, INDEX, LIEUX, MOT, cle, cle_mot,
                          decouper_phrases, nom_reference)

TYPES = ("LIEU", "BARRAGE", "ORGANISME", "CULTURE")
LABELS = {"LOC": "LIEU", "GPE": "LIEU", "ORG": "ORGANISME"}
LONGUEUR_MAX = max(len(k) for index in INDEX.values() for k in index)

# Suite de mots commençant par une majuscule : « Béni Mellal-Khénifra ».
CAP = r"[A-ZÀ-ÝŒ][\w'’]*(?:[- ](?:(?:de|du|des|el|al|ben|ibn|la)[- ])?[A-ZÀ-ÝŒ0-9][\w'’]*)*"
DE = r"(?:de la |de l['’]|du |des |de |d['’])"

DOMAINES = {  # premier mot du domaine -> nom de référence du ministère
    "agriculture": "ministère de l'Agriculture", "equipement": "ministère de l'Équipement",
    "eau": "ministère de l'Équipement", "interieur": "ministère de l'Intérieur",
    "economie": "ministère de l'Économie et des Finances",
    "finance": "ministère de l'Économie et des Finances", "industrie": "ministère de l'Industrie",
    "energie": "ministère de la Transition énergétique",
    "transition": "ministère de la Transition énergétique", "sante": "ministère de la Santé",
    "education": "ministère de l'Éducation nationale", "commerce": "ministère du Commerce",
}
MOTIFS = [
    # Le motif avale la suite du nom (« …, de la Pêche maritime, du Développement rural… »).
    (re.compile(rf"\b[Mm]inist(?:re|ère)s? {DE}([\wÀ-ÿ]+)(?:(?:,| et|, et) {DE}?[A-ZÀ-Ý]\w+"
                r"(?: (?:maritime|rural|alimentaire|durable|et (?:des )?[Ff]orêts))?)*"),
     lambda m: DOMAINES.get(cle_mot(m.group(1)))),
    (re.compile(rf"\b(?:[Aa]gence (?:du |de )?[Bb]assins? [Hh]ydrauliques?|ABH) {DE}?({CAP})"),
     lambda m: "ABH " + re.sub(r"-?Draa$", "", nom_reference(m.group(1), "LIEU"))),
    (re.compile(r"\bABHS\b"), lambda m: "ABH Sebou"),
    (re.compile(rf"\b[Cc]hambre (?:régionale )?d['’][Aa]griculture (?:{DE}(?:région|province) )?{DE}?({CAP})"),
     lambda m: "Chambre d'agriculture de " + nom_reference(m.group(1), "LIEU")),
    (re.compile(r"\b[Dd]irections? régionales? de l['’][Aa]griculture|\bDRA\b"),
     lambda m: "direction régionale de l'Agriculture"),
    (re.compile(rf"\b[Uu]niversité {DE}?({CAP})"), lambda m: nom_reference("université " + m.group(1), "ORGANISME")),
    (re.compile(rf"\bSRM {DE}?({CAP})"), lambda m: "SRM " + nom_reference(m.group(1), "LIEU")),
]

# Noms de barrages qui désignent aussi autre chose (un roi, un prince, une
# ville) : retenus seulement s'ils suivent le mot « barrage ».
AMBIGUS = {"Hassan II", "Hassan 1er", "Mohammed V", "Moulay Youssef", "Moulay Abdellah",
           "Moulay Abderrahmane", "Idriss 1er", "Smir", "Fask", "Nakhla", "Ibn Battouta",
           "Tamri", "Agdz", "Toudgha", "Ghiss", "Sahla", "9 Avril 1947"} | {n for n in BARRAGES if cle(n) in INDEX["LIEU"]}
# Entre « barrage(s) » et le nom : noms propres, chiffres, « et », ponctuation.
LISTE_BARRAGES = re.compile(
    r"[Bb]arrages?(?:\s|de\b|du\b|des\b|d['’]|et\b|que\b|notamment\b|dont\b|[,:;()«»“”\"%\d.-]|"
    r"[A-ZÀ-ÝŒ][\w'’]*|el\b|al\b|ben\b|ibn\b|er\b)*$")
MAIS = re.compile("ï", re.I)

# Sigles : aucun lieu inconnu ne s'écrit en capitales (« STEP » = station
# d'épuration, « PDRMA » = programme, « RN1 » = route). Les lieux connus sous un
# sigle (« TTA ») sont dans le dictionnaire, donc reconnus avant.
SIGLE = re.compile(r"\b[A-ZÀ-Ý]{2,}\d*\b")
CHIFFRE_ROMAIN = re.compile(r"[IVX]+")
# Sigles d'organismes que le modèle prend souvent pour des lieux.
SIGLE_ORGANISME = re.compile(r"(?:ORMVA|ABH|SRM|DPA|DRA|ENA|IAV|APNI|IMBE|EPSA)[A-Z]{0,4}(?:-[A-Z]+)?")
# Sigles qui ne sont ni un lieu ni un organisme.
SIGLES_EXCLUS = {"STEP", "MENA", "PIB", "TVA", "TTC", "HT", "SAU", "PAR", "PDRMA", "PDAIRE", "PNE", "GES"}


def _mots(texte: str) -> list[tuple[str, int, int]]:
    return [(cle_mot(m.group()), m.start(), m.end()) for m in MOT.finditer(texte)]


def _dictionnaire(texte: str) -> list[tuple[int, int, str, str]]:
    """Noms des dictionnaires présents dans le texte : (début, fin, type, nom)."""
    mots, trouves, i = _mots(texte), [], 0
    a_barrage = "barrage" in texte.lower()
    while i < len(mots):
        pas = 1
        for n in range(min(LONGUEUR_MAX + 4, len(mots) - i), 0, -1):
            if mots[i][0] in ARTICLES or mots[i + n - 1][0] in ARTICLES:
                continue
            suite = tuple(m[0] for m in mots[i:i + n] if m[0] not in ARTICLES)
            debut, fin = mots[i][1], mots[i + n - 1][2]
            brut = texte[debut:fin]
            nom = None
            if suite in INDEX["CULTURE"]:
                nom, typ = INDEX["CULTURE"][suite], "CULTURE"
                # « mais » n'est pas « maïs », « vigilance orange » n'est pas un fruit.
                if nom == "maïs" and not MAIS.search(brut) or brut.lower() == "orange" \
                        or brut.lower().startswith("date"):  # « date » n'est pas « datte »
                    nom = None
            if nom is None and (brut[0].isupper() or brut[0].isdigit()):
                if suite in INDEX["BARRAGE"] and a_barrage:
                    b = INDEX["BARRAGE"][suite]
                    if b not in AMBIGUS or LISTE_BARRAGES.search(texte[max(0, debut - 200):debut]):
                        nom, typ = b, "BARRAGE"
                if nom is None and suite in INDEX["ORGANISME"]:
                    # Un sigle court doit être en majuscules dans le texte.
                    if n > 1 or len(brut) > 5 or brut.isupper() or brut in INDEX["ORGANISME"].values():
                        nom, typ = INDEX["ORGANISME"][suite], "ORGANISME"
                if nom is None and suite in INDEX["LIEU"]:
                    nom, typ = INDEX["LIEU"][suite], "LIEU"
                    if brut.lower() == "sous":  # la préposition, pas la plaine du Souss
                        nom = None
            if nom is not None:
                trouves.append((debut, fin, typ, nom))
                pas = n
                break
        i += pas
    return trouves


def _motifs(texte: str) -> list[tuple[int, int, str, str]]:
    sortie = []
    for motif, nommer in MOTIFS:
        for m in motif.finditer(texte):
            nom = nommer(m)
            if nom:
                sortie.append((m.start(), m.end(), "ORGANISME", nom))
    return sortie


def _recoller(texte: str, spans) -> list[tuple[int, int, str]]:
    """Étend chaque morceau aux mots entiers et recolle ceux que sépare une apostrophe."""
    sortie = []
    for debut, fin, label in spans:
        while debut > 0 and texte[debut].isalnum() and texte[debut - 1].isalnum():
            debut -= 1
        while fin < len(texte) and texte[fin - 1].isalnum() and texte[fin].isalnum():
            fin += 1
        if sortie and sortie[-1][2] == label and debut - sortie[-1][1] <= 1 and (
                debut <= sortie[-1][1] or texte[sortie[-1][1]] in "'’-"):
            sortie[-1] = (sortie[-1][0], max(fin, sortie[-1][1]), label)
        else:
            sortie.append((debut, fin, label))
    return sortie


def _nettoyer_modele(texte: str, spans) -> list[tuple[int, int, str, str]]:
    """Entités LOC et ORG du modèle, sans les noms exclus ni les débris."""
    sortie = []
    for debut, fin, label in _recoller(texte, spans):
        typ = LABELS.get(label)
        nom = texte[debut:fin].strip(" \n,.;:«»“”\"'’()-–")
        k = cle(nom)
        if not typ or not k or k in EXCLUS or len(nom) < 3 or not re.search(r"[A-ZÀ-Ý]", nom):
            continue
        # « Nom complet (SIGLE) » : on garde le sigle comme nom.
        sigle = re.match(r"\s?\(([A-Z][\w&-]{1,12})\)", texte[fin:fin + 18])
        if typ == "ORGANISME" and sigle and k not in INDEX["ORGANISME"]:
            nom = sigle.group(1)
        # Le modèle peut confondre lieu et organisme : le dictionnaire tranche.
        autre = "LIEU" if typ == "ORGANISME" else "ORGANISME"
        if cle(nom) not in INDEX[typ] and cle(nom) in INDEX[autre]:
            typ = autre
        sigles = [s for s in SIGLE.findall(nom) if not CHIFFRE_ROMAIN.fullmatch(s) and s not in ("AL", "EL", "AI")]
        if typ == "LIEU" and sigles and cle(nom) not in INDEX["LIEU"]:
            if not SIGLE_ORGANISME.fullmatch(nom):
                continue
            typ = "ORGANISME"
        if nom in SIGLES_EXCLUS:
            continue
        # Petits mots pris avec le nom : « pour l'Afrique du Nord ».
        nom = re.sub(r"^(?:(?:[a-zà-ÿ]+|L[ae]s?)\s|[LlDd]['’])+(?=[A-ZÀ-Ý])", "", nom)
        sortie.append((debut, fin, typ, nom_reference(nom, typ)))
    return sortie


def compter(entites) -> dict[str, dict[str, int]]:
    """{type: {nom: nombre de citations}}, en fusionnant les écritures proches."""
    sortie = {t: {} for t in TYPES}
    for typ in TYPES:
        formes = Counter(nom for _, _, t, nom in entites if t == typ)
        par_cle = {}
        for nom, n in formes.most_common():
            par_cle.setdefault(cle(nom), [nom, 0])[1] += n
        sortie[typ] = {nom: n for nom, n in par_cle.values()}
    return sortie


def extraire_modele_seul(texte: str, spans) -> dict[str, dict[str, int]]:
    """Entités du modèle seul (pour la comparaison)."""
    return compter(_nettoyer_modele(texte, spans))


def extraire_spans(texte: str, spans) -> list[tuple[int, int, str, str]]:
    """Motifs, puis dictionnaires, puis modèle : le premier trouvé garde sa place."""
    retenus = []

    def libre(d, f):
        return all(f <= a or d >= b for a, b, *_ in retenus)

    for source in (_motifs(texte), _dictionnaire(texte), _nettoyer_modele(texte, spans)):
        for d, f, typ, nom in source:
            if libre(d, f):
                # Lieu inconnu juste après « barrage » : c'est un barrage.
                if typ == "LIEU" and nom not in LIEUX and re.search(
                        r"\b[Bb]arrage (?:de |d['’]|du )?$", texte[max(0, d - 14):d]):
                    typ = "BARRAGE"
                retenus.append((d, f, typ, nom))
    return sorted(retenus)


def extraire(texte: str, spans) -> dict[str, dict[str, int]]:
    return compter(extraire_spans(texte, spans))


def _souss(typ: str, nom: str) -> bool:
    return (typ == "LIEU" and LIEUX.get(nom, {}).get("region") == "Souss-Massa"
            or typ == "BARRAGE" and BARRAGES.get(nom) == "Souss-Massa")


def region_souss(texte: str, entites, categorie: str | None = None) -> bool:
    """
    Vrai si une phrase apporte une information sur un lieu ou un barrage de
    Souss-Massa. Une simple énumération (4 lieux ou plus dans la phrase) ne
    compte pas, sauf pour la météo : une alerte liste les provinces touchées.
    """
    for debut, phrase in decouper_phrases(texte):
        fin = debut + len(phrase)
        dedans = [(t, n) for d, _, t, n in entites if debut <= d < fin and t in ("LIEU", "BARRAGE")]
        if any(_souss(t, n) for t, n in dedans):
            lieux = {n for t, n in dedans if t == "LIEU"}
            if len(lieux) < 4 or categorie == "meteo_inondations":
                return True
    return False


# --- Modèles génériques ------------------------------------------------------

def charger_spacy():
    import spacy
    return spacy.load("fr_core_news_sm", disable=["lemmatizer", "parser", "attribute_ruler"])


def spans_spacy(nlp, textes: list[str]) -> list[list[tuple[int, int, str]]]:
    return [[(e.start_char, e.end_char, e.label_) for e in doc.ents] for doc in nlp.pipe(textes)]


MODELE_NER = "Jean-Baptiste/camembert-ner"


def charger_camembert():
    from transformers import pipeline
    return pipeline("ner", model=MODELE_NER, aggregation_strategy="simple", device=-1)


def spans_camembert(ner, textes: list[str], taille: int = 1000) -> list[list[tuple[int, int, str]]]:
    """Le modèle lit 512 jetons au plus : le texte est donné par blocs de phrases."""
    sortie = []
    for texte in textes:
        blocs, courant = [], None
        for debut, phrase in decouper_phrases(texte):
            fin = debut + len(phrase)
            if courant and fin - courant[0] <= taille:
                courant[1] = fin
            else:
                courant = [debut, fin]
                blocs.append(courant)
        spans = []
        if blocs:
            for (d, _), ents in zip(blocs, ner([texte[a:b] for a, b in blocs], batch_size=4)):
                spans += [(d + e["start"], d + e["end"], e["entity_group"]) for e in ents]
        sortie.append(spans)
    return sortie
