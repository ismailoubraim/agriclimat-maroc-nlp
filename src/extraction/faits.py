"""
Extraction de faits chiffrés par règles (module 5), sur texte_propre.

Pour chaque phrase :
1. on repère les nombres suivis d'une unité connue (%, m3, mm, ha, tonnes,
   quintaux, têtes, dirhams, euros…) ;
2. l'unité et les mots voisins donnent l'indicateur (« % » n'est un fait que
   s'il s'agit d'un taux de remplissage) ;
3. le sujet est le nom le plus proche avant le nombre, dans la même
   proposition : barrage, bassin, culture ou mot du domaine ; à défaut, celui
   du fait précédent de même indicateur ;
4. la date et le lieu sont pris dans la même proposition, sinon laissés vides.

Un fait garde toujours sa phrase source. Guide : docs/guide_entites_faits.md.
"""

import re

from src.ner.noms import BARRAGES, LIEUX, decouper_phrases

NOMBRE = r"\d{1,3}(?:[   .]\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?"
MULTIPLES = {"million": 1e6, "millions": 1e6, "milliard": 1e9, "milliards": 1e9,
             "mille": 1e3, "mm3": 1e6, "mdh": 1e6, "mmdh": 1e9, "mdhs": 1e6, "mqx": 1e6}
UNITES = (
    r"%|pour ?cent\b|pc\b|"
    r"m(?:è|e)tres? cubes?|km3|MMm3|Mm3|mm3|[mM]3|"
    r"millim(?:è|e)tres?|mm\b|"
    r"hectares?|ha\b|"
    r"tonnes?|quintaux|quintal|Mqx|qx\b|t(?=[ .,;)])|têtes?|"
    r"(?:MMDH|MDH|DH|Dh|dh)s?\b|dirhams?|euros?|€|dollars?|\$|livres? sterling")
# « 5,5 à 6 millions de têtes » : le premier nombre prend le multiple et
# l'unité du second.
MESURE = re.compile(
    rf"(?<![\w,.])(?:(?P<n1>{NOMBRE})\s?(?P<mult1>millions?|milliards?|mille)?\s?(?:%|DH|mm|dirhams)?\s?(?:à|et|-|–)\s?)?"
    rf"(?P<n>{NOMBRE})\s?(?P<mult>millions?|milliards?|mille)?\s?(?:d['’e]\s?)?(?P<unite>{UNITES})"
    r"(?P<suite>\s?(?:/|le |par |la )\s?(?:kg|kilo(?:gramme)?s?|litre|quintal|m3|mètre cube|tonne|tête|jour|an\b))?", re.I)

MOIS = r"(?:janvier|février|mars|avril|mai|juin|juillet|aoû?t|septembre|octobre|novembre|décembre)"
DATE = re.compile(
    rf"\b(?:(?:début|fin|mi)[ -](?:du mois (?:de |d['’]))?)?\d{{1,2}}(?:er)?(?: {MOIS})?(?: au \d{{1,2}}(?:er)?)? {MOIS}(?: \d{{4}})?"
    rf"|\b(?:début|fin|mi)[ -](?:du mois (?:de |d['’])?)?{MOIS}(?: \d{{4}})?|\b{MOIS} \d{{4}}"
    r"|\b(?:19|20)\d{2}(?:\s?[-/]\s?(?:20)?\d{2})?\b", re.I)

# Mots du domaine acceptés comme sujet, en plus des entités.
SUJETS = re.compile(
    r"stations? de dessalement|dessalement|eau potable|irrigation|assainissement|pluies?|"
    r"précipitations|cumul pluviométrique|barrages?(?: nationaux| du royaume| à usage agricole)?|"
    r"réserves?|retenues|viandes?(?: rouges?)?|lait|huile d['’]olive|programme|projet|financement|"
    r"prêt|budget|enveloppe|investissement|subventions?|aides?|conventions?|exportations|importations|"
    r"assurance|nappes?|superficies?|surfaces?|réservoir|aquaculture", re.I)

REMPLISSAGE = re.compile(r"rempli|remplissage|retenues? (?:des|du) barrage", re.I)
EVOLUTION = re.compile(
    r"(?:hausse|baisse|augment\w*|progress\w*|recul\w*|chut\w*|repli|diminu\w*|croissance|croître|"
    r"bondi\w*|écart|déficit|seuil|en deçà|barre|gagn\w*|perd\w*|hausses?|supplémentaires?|inférieure?|supérieure?)"
    r"(?:\s\w+){0,3}?\s(?:de |d['’]|à )?(?:près de |plus de |environ |quelque |seulement )?$", re.I)
ECHANGE = re.compile(r"export\w*|import\w*|expédi\w*|contingents?|quotas?|distribu\w*|vaccin\w*", re.I)
PRODUCTION = re.compile(r"produ|récolt|stock|rendement|collect", re.I)
PLUIE = re.compile(r"plui|précipit|pluviom|cumul|averse|arros", re.I)
NEIGE = re.compile(r"neige|vent|rafale|vague|houle", re.I)


def convertir(nombre: str, multiple: str | None = None) -> float:
    """« 4.425,9 » -> 4425.9 ; « 47.510 » -> 47510 ; « 13.5 » -> 13.5."""
    n = re.sub(r"[   ]", "", nombre)
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", n):
        # Point suivi de 3 chiffres : séparateur de milliers, sauf devant un
        # multiple (« 2.619 milliards » est un nombre décimal).
        n = n if multiple and multiple.lower().startswith("milliard") and n.count(".") == 1 else n.replace(".", "")
    return float(n.replace(",", ".")) * MULTIPLES.get((multiple or "").lower(), 1)


def lire_unite(unite: str, suite: str | None) -> tuple[str, float]:
    """Unité de référence et facteur de conversion."""
    u, s = unite.lower(), (suite or "").lower()
    par = next((p for p, motif in (("jour", "jour"), ("an", r"\ban\b"), ("kg", "kg|kilo"), ("litre", "litre"),
                                   ("m3", "m3|mètre"), ("tonne", "tonne"), ("quintal", "quintal"))
                if re.search(motif, s)), None)
    if u in ("%", "pc") or u.startswith("pour"):
        return "%", 1
    if "cube" in u or u in ("m3", "mm3", "mmm3", "km3"):
        facteur = {"mm3": 1e6, "mmm3": 1e9, "km3": 1e9}.get(u, 1)
        return "m3" + (f"/{par}" if par in ("jour", "an") else ""), facteur
    if u.startswith("millim") or u == "mm":
        return "mm", 1
    if u.startswith("hectare") or u == "ha":
        return "ha", 1
    if u.startswith("tonne") or u == "t":
        return "tonnes", 1
    if u.startswith("q") or u == "mqx":
        return "quintaux", 1e6 if u == "mqx" else 1
    if u.startswith("tête"):
        return "têtes", 1
    devise = ("EUR" if u.startswith("euro") or u == "€" else "USD" if u.startswith("dollar") or u == "$"
              else "GBP" if u.startswith("livre") else "DH")
    facteur = 1e9 if u.startswith("mmdh") else 1e6 if u.startswith("mdh") else 1
    return devise + (f"/{par}" if par in ("kg", "litre", "m3", "tonne", "quintal") else ""), facteur


def choisir_indicateur(unite: str, avant: str, phrase: str) -> str | None:
    """Indicateur, ou None si le nombre n'est pas un fait au sens du guide."""
    if unite == "%":
        # « Le barrage X est à 84 % » : la phrase doit parler de remplissage.
        return "taux_remplissage" if REMPLISSAGE.search(phrase) or (
            re.search(r"barrage|bassin", avant, re.I) and re.search(
                r"(?:taux(?: de)?|à(?: plus(?: de)?)?|attei\w+|enregistr\w+|affich\w+|environ|contre)\s?$", avant)) else None
    if unite.startswith("m3"):
        return "volume_eau"
    if unite == "mm":
        return "pluie" if PLUIE.search(phrase) and not NEIGE.search(avant[-40:]) else None
    if unite == "ha":
        return "surface"
    if unite in ("tonnes", "quintaux", "têtes"):
        # Des tonnes ne sont une production que si la phrase le dit.
        dit = unite == "têtes" or PRODUCTION.search(phrase)
        return "production" if dit and not ECHANGE.search(phrase) else None
    if "/" in unite:
        return "prix"
    return "montant"


COUPE = re.compile(r";| tandis qu(?:e |['’])| alors qu(?:e |['’])|,? contre |,? comparé à | au lieu de ")
# « 9 millions de têtes, contre 7 millions » : le second nombre n'a pas d'unité.
CONTRE = re.compile(rf"[^.;\d]{{0,25}}?\b(?:contre|au lieu de)\s(?:seulement |environ |près de )?(?P<n>{NOMBRE})"
                    rf"(?:\s(?P<mult>millions?|milliards?))?(?![\d,.]*\d|\s?(?:{UNITES}))(?=[\s,.;)]|$)", re.I)


def _proposition(phrase: str, position: int) -> tuple[int, int]:
    """Bornes de la proposition qui contient la position."""
    debut = max([m.end() for m in COUPE.finditer(phrase) if m.end() <= position], default=0)
    fin = min([m.start() for m in COUPE.finditer(phrase) if m.start() > position], default=len(phrase))
    return debut, fin


def _sujets(phrase: str, bornes, mesure, noms, indicateur: str) -> list[str]:
    """Nom le plus proche avant le nombre ; à défaut, le premier juste après."""
    if indicateur == "pluie":
        return ["pluie"]
    debut, position = bornes[0], mesure.start()
    if indicateur in ("taux_remplissage", "volume_eau"):
        barrages = [(d, f, n) for d, f, t, n in noms if t == "BARRAGE"]
        # « 42 % pour le barrage d'Agdz »
        apres = [n for d, _, n in barrages if d > position and re.fullmatch(
            r"\s?(?:pour|au niveau du|à|au)\s(?:le )?(?:barrage )?(?:de |d['’])?", phrase[mesure.end():d])]
        if apres:
            return apres[:1]
        avant = [b for b in barrages if debut <= b[0] < position]
        if avant:
            # « Les barrages X et Y sont remplis à 100 % » : un fait par barrage.
            liste = [avant[-1]]
            for b in reversed(avant[:-1]):
                if not re.fullmatch(r"\s?,?\s?(?:et )?(?:le barrage )?", phrase[b[1]:liste[-1][0]]):
                    break
                liste.append(b)
            pluriel = "respectivement" not in phrase and re.search(r"\b(?:sont|ont|affichent)\b", phrase[avant[-1][1]:position])
            return [n for _, _, n in (liste if pluriel else liste[:1])]
        if indicateur == "volume_eau":
            m = re.search(r"dessal\w+|nappes?|envasement|eaux usées", phrase[debut:position], re.I)
            if m:
                return ["station de dessalement" if m.group().lower().startswith("dessal") else m.group().lower()]
        return ["barrages à usage agricole" if "agricole" in phrase[:position] else "barrages"]
    voulus = ("ORGANISME", "CULTURE") if indicateur == "montant" else ("CULTURE",)
    for borne in (debut, 0):  # la proposition, puis toute la phrase
        avant = [(d, n) for d, _, t, n in noms if t in voulus and borne <= d < position
                 # « viande de bœuf » : le sujet est la viande.
                 and not re.search(r"viandes? (?:rouges )?(?:de |d['’])$", phrase[:d], re.I)]
        mots = [(borne + m.start(), m.group().lower()) for m in SUJETS.finditer(phrase[borne:position])]
        if indicateur == "montant" and mots:  # l'objet financé, plutôt que l'organisme
            avant = [(d, n) for d, n in avant if not any(d == e and t == "ORGANISME" for e, _, t, _ in noms)]
        if avant + mots:
            return [max(avant + mots)[1]]
    fin = mesure.end()
    apres = [(d, n) for d, _, t, n in noms if t in voulus and fin <= d < fin + 60]
    apres += [(fin + m.start(), m.group().lower()) for m in SUJETS.finditer(phrase[fin:fin + 60])]
    return [min(apres)[1]] if apres else [""]


def _date(phrase: str, bornes, mesure) -> str:
    """Date la plus proche du nombre, dans la même proposition."""
    dates = [m for m in DATE.finditer(phrase) if bornes[0] <= m.start() < bornes[1]
             and not mesure.start() <= m.start() < mesure.end()]
    if not dates:
        return ""
    return min(dates, key=lambda d: d.start() - mesure.end() if d.start() >= mesure.end()
               else mesure.start() - d.end()).group()


def _lieu(sujet: str, bornes, position: int, noms) -> str:
    """Lieu le plus proche ; pour un barrage, une ville ou province, pas son bassin."""
    lieux = [(abs(d - position), n) for d, _, t, n in noms if t == "LIEU" and bornes[0] <= d < bornes[1]]
    if sujet in BARRAGES:
        lieux = [x for x in lieux if LIEUX.get(x[1], {}).get("region")]
    return min(lieux)[1] if lieux else ""


def extraire_faits(texte: str, entites) -> list[dict]:
    """Faits du texte ; `entites` vient de src.ner.entites.extraire_spans(texte, …)."""
    faits, vus, dernier_sujet = [], set(), {}

    def ajouter(sujets, indicateur, valeurs, unite, date, lieu, phrase):
        for sujet in sujets:
            for v in valeurs:
                cle_fait = (sujet, indicateur, v, unite)
                if cle_fait not in vus:  # même chiffre répété (titre puis texte) : une fois
                    vus.add(cle_fait)
                    faits.append({"sujet": sujet, "indicateur": indicateur, "valeur": v, "unite": unite,
                                  "date": date, "lieu": lieu, "phrase_source": phrase.strip()})

    for base, brute in decouper_phrases(texte):
        phrase = brute.replace("³", "3")
        noms = [(d - base, f - base, t, n) for d, f, t, n in entites if base <= d < base + len(brute)]
        for m in MESURE.finditer(phrase):
            unite, facteur = lire_unite(m["unite"], m["suite"])
            avant = phrase[:m.start()]
            indicateur = choisir_indicateur(unite, avant, phrase)
            if indicateur is None or EVOLUTION.search(avant[-70:]):
                continue
            if re.match(r"\s?(?:/|par |à l['’])\s?(?:ha\b|hectare|m2|habitant|personne|sem)", phrase[m.end():], re.I):
                continue  # rendement, dose, dotation par habitant
            bornes = _proposition(phrase, m.start())
            sujets = _sujets(phrase, bornes, m, noms, indicateur)
            if sujets == [""]:
                sujets = [dernier_sujet.get(indicateur, "")]
            dernier_sujet[indicateur] = sujets[-1]
            valeurs = [convertir(m["n"], m["mult"]) * facteur]
            if m["n1"]:
                valeurs.insert(0, convertir(m["n1"], m["mult1"] or m["mult"]) * facteur)
            ajouter(sujets, indicateur, valeurs, unite, _date(phrase, bornes, m),
                    _lieu(sujets[0], bornes, m.start(), noms), brute)
            suite = CONTRE.match(phrase, m.end())
            if suite:
                bornes = _proposition(phrase, suite.start("n"))
                ajouter(sujets, indicateur, [convertir(suite["n"], suite["mult"]) * facteur], unite,
                        _date(phrase, bornes, suite), "", brute)
    return faits
