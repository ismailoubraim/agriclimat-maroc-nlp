"""
Faits « fiables » (module 5, guide partie 5) : taux de remplissage ou volume
stocké d'un barrage nommé. Ici, la précision passe avant le rappel : au moindre
doute, le chiffre n'est pas retenu.

Pour chaque nombre en % ou en m3 :
1. on cherche SON barrage : celui nommé juste après (« 42 % pour le barrage
   d'Agdz »), sinon le dernier nommé avant, dans la même proposition ;
2. on lit les mots entre les deux : une comparaison, un gain, un apport, une
   capacité, une prévision, un total de bassin… font rejeter le nombre ;
3. un nombre entre parenthèses suit le sort du nombre qu'il accompagne ;
4. contrôles : taux entre 0 et 100 %, volume au plus égal à la capacité connue.

Le lieu est le bassin du barrage dans le dictionnaire, jamais un lieu du texte.
"""

import re

from src.extraction.faits import MESURE, MOIS, convertir, lire_unite
from src.ner.noms import BARRAGES, DICO, decouper_phrases

CAPACITES = DICO.get("capacites_barrages", {})  # millions de m3
TOLERANCE = 1.05  # capacités déduites et arrondis des articles

# Une nouvelle proposition : le barrage nommé avant n'est plus le sujet.
COUPURE = re.compile(r";|\btandis qu|\balors qu|\bmais\b|\bquant (?:à|au)|\ben revanche\b", re.I)
COMPARAISON = re.compile(
    r"\bcontre\b|\bcompar|au lieu de|auparavant|plus tôt|\bil y a\b|précédent|dernière?\b|écoulée?|passée?\b(?! d)|"
    r"même (?:date|période)|glissement|\ben (?:19|20)\d\d", re.I)
VARIATION = re.compile(
    r"hausse|baisse|augment|progress|recul|chut|repli|diminu|gain|gagn|perd|pert|supplément|amélior|"
    r"apports?|reçu|précipit|excédent|déficit|écart|lâch|déverse|évacu|points?\b", re.I)
AUTRE_MESURE = re.compile(
    r"capacité|contenir|stocker|avancement|travaux|chantier|construction|surélévation|futur|envas|sédiment|"
    r"superficie|hectare|habitant|débit|transf|production|dessal|irrig|besoin|assur|digue|volume utile", re.I)
PREVISION = re.compile(r"devrai|pourrai|pourra|permettr|atteindra|prévoi|prévu|objectif|d['’]ici|horizon|viser?\b|seuil", re.I)
GROUPE = re.compile(
    r"\b(?:les|des|ces|autres|principaux|grands) (?:\w+ ){0,2}(?:barrages|retenues|ouvrages)|\bensemble\b|\bau total\b|(?:volume|retenue|réserve)s? total|moyen|"
    r"national|(?:taux|réserves?|retenues?|volume)[^,]{0,30}\bdu bassin|(?<!dans )\b(?:le|ce) bassin|cumul", re.I)
# Un autre ouvrage est nommé entre le barrage et le nombre (« le plus grand
# barrage de la région » décrit le même).
AUTRE_BARRAGE = re.compile(r"(?<!grand )(?<!important )\bbarrages?\b|\bcelui\b|\bcelle\b", re.I)
# « Y est, après X, le deuxième… » : X n'est pas le sujet.
PAS_SUJET = re.compile(r"\b(?:après|devant|derrière|entre|dépass\w+)\s(?:le barrage\s)?(?:de |d['’]|du )?$", re.I)
MOUVEMENT = re.compile(r"\bpass(?:e|é|ée|és|ées|er|ant)\b|évolu|grimp|remont|descend|relev", re.I)
VERS = r"\bà (?:environ |près de |plus de |quelque |seulement )?"
IMPARFAIT = re.compile(r"\b(?:était|étaient|affichait|atteignait|avait|enregistrait)\b", re.I)
DEBUT_PASSE = re.compile(r"^\W*(?:il y a|un an plus tôt|l['’]an(?:née)? derni|à la même|en (?:19|20)\d\d)", re.I)
# Le mot le plus proche qui annonce un stock : il remplace ce qui le précède.
STOCK_M3 = re.compile(r"réserves?|retenues?|volume(?! utile)|stock(?!er|age)\w*|disponibilité", re.I)
STOCK_TAUX = re.compile(r"taux(?: de remplissage)?|rempli\w*", re.I)
APRES = re.compile(  # mots juste après le nombre qui changent son sens
    r"\s?(?:/|par (?:an|jour|habitant|seconde)|annuel|de plus|supplément|de (?:hausse|baisse|gain)|d['’]apports?|"
    r"(?:à|a) la même|une année|un an\b|l['’]an(?:née)? (?:dernier|passé|précédent|écoulé)|durant la même|en glissement|"
    r"en (?:19|20)\d\d|(?:il y a|au cours|lors)|d(?:e (?:cette|ces?|la|l['’]|leurs?(?! capacité))|es |u (?!taux)))", re.I)
VERS_BARRAGE = re.compile(  # « … % (x m3) au niveau du barrage de »
    r"\)?\s?(?:\([^()]*\))?\s?(?:pour|au niveau|au|à|dans|de(?= \w+ barrages))(?: celui)?(?: les?| la| des?| du)?\s?"
    r"(?P<pluriel>(?:(?:deux|trois|quatre|cinq|six|sept) )?barrages\s?:?\s?)?(?:barrage\s?)?(?:les?\s|de\s|du\s|d['’])?", re.I)
AVEC = re.compile(r"^\W*avec un[^,;]*$", re.I)  # « Avec un taux de 93 %, le barrage X… »
# « 15 millions de m3 (64 %) au barrage de <nom inconnu> » : pas pour celui d'avant.
VERS_INCONNU = re.compile(r"\)?\s?(?:\([^()]*\))?\s?(?:pour|au niveau|au|à|dans)\b(?: \w+){0,2} (?:du |d['’])?barrages?\b", re.I)
ENTRE_NOMS = re.compile(r"\s?(?:,|et|,\s?et)\s?(?:de\s|d['’]|le barrage\s)?", re.I)
DATE_LIEE = re.compile(
    rf"(?:\bau|\ble|à la date du|en date du|jusqu['’]au) (\d{{1,2}}(?:er)? {MOIS}(?: \d{{4}})?)", re.I)


def _rejet(contexte: str, unite: str, avant_nom: str = "", nomme_apres: bool = False) -> bool:
    """Vrai si les mots qui mènent au nombre interdisent d'en faire un stock."""
    if COMPARAISON.search(contexte) or COUPURE.search(contexte):
        return True
    stocks = list((STOCK_M3 if unite == "m3" else STOCK_TAUX).finditer(contexte))
    if stocks:
        s = stocks[-1]
        # « hausse du taux de 5 % », « capacité de retenue de 700 Mm3 »
        if re.search(r"(?:hausse|baisse|augmentation|recul|progression|gain|capacité|apports?)\s(?:totale\s)?"
                     r"(?:de |du |des |d['’])(?:l['’]|la |son |sa |ses )?$", contexte[:s.start()], re.I):
            return True
        reste = contexte[s.start():]
    else:
        reste = avant_nom + " " + contexte
    if AUTRE_MESURE.search(reste) or PREVISION.search(contexte):
        return True
    if not nomme_apres and (GROUPE.search(contexte) or AUTRE_BARRAGE.search(contexte)):
        return True
    # « a augmenté à 48 % » donne un niveau, « a augmenté de 5 % » une variation.
    if re.search(VERS + r"(?:un taux (?:de remplissage )?de )?$", contexte, re.I):
        return False
    return bool(VARIATION.search(reste) or MOUVEMENT.search(contexte))


def _date(phrase: str, debut: int, fin_nombre: int) -> str:
    """Date collée au nombre, ou seule date entre le barrage et le nombre."""
    m = re.match(r"\s?,?\s?", phrase[fin_nombre:])
    colle = DATE_LIEE.match(phrase, fin_nombre + m.end())
    if colle:
        return colle.group(1)
    dates = DATE_LIEE.findall(phrase[debut:fin_nombre])
    if len(dates) == 1 and not re.search(r"depuis|entre|du \d", phrase[debut:fin_nombre], re.I):
        return dates[0]
    # « … (30 novembre 2020). » en fin de phrase date tous ses chiffres.
    finale = re.search(rf"\((\d{{1,2}}(?:er)? {MOIS} \d{{4}})\)\W*$", phrase, re.I)
    return finale.group(1) if finale else ""


def _liste_avant(phrase: str, noms: list, k: int) -> list:
    """Barrages énumérés jusqu'au k-ième : « les barrages X, Y et Z »."""
    i = k
    while i > 0 and ENTRE_NOMS.fullmatch(phrase[noms[i - 1][1]:noms[i][0]]):
        i -= 1
    return noms[i:k + 1]


def _faits_phrase(phrase: str, noms: list, theme_stock: bool) -> list[tuple]:
    """(barrage, indicateur, valeur, unité, date) de la phrase ; noms = [(début, fin, barrage)]."""
    faits, precedent = [], None  # precedent : (fin, barrages retenus ou None, date)
    respectif = {}               # rang du prochain nombre dans « respectivement »
    for m in MESURE.finditer(phrase):
        unite, facteur = lire_unite(m["unite"], m["suite"])
        if unite not in ("%", "m3"):
            continue
        debut, fin = m.start(), m.end()
        valeur = convertir(m["n"], m["mult"]) * facteur
        paire = bool(m["n1"]) and " et " in m.group()  # « 14 % et 19 % »
        if m["n1"] and not paire:  # « de 6 % à 5,7 % » : la plus récente ; « 5 à 6 % » : rien
            if not re.search(r"\b(?:de|d['’])\s?(?:environ |près de )?$", phrase[:debut], re.I):
                precedent = (fin, None, "")
                continue
        suite = phrase[fin:]
        entre = phrase[precedent[0]:debut] if precedent else None
        jumeau = entre is not None and re.fullmatch(
            r"\s?(?:\((?:soit |environ )?|,? soit (?:un volume d['’]eau de |un volume de |une réserve de |une retenue de |"
            r"une disponibilité d['’]eau de |un taux de(?: remplissage(?: d['’]environ| de)?)? ?)?(?:environ |près de )?)", entre, re.I)
        if jumeau:  # même sujet et même sort que le nombre qui précède
            cibles, date = precedent[1], precedent[2]
        else:
            cibles, date = None, ""
            depart = "de" if not m["n1"] and re.search(r"\bde (?:environ |près de )?$", phrase[:debut]) and re.match(
                r"\s?(?:\([^()]*\)\s?)?(?:[^,;()]{0,45}\s)?à (?:environ |près de |plus de )?\d", suite) else ""
            suivants = [n for n in noms if n[0] >= fin]
            lien = VERS_BARRAGE.fullmatch(phrase[fin:suivants[0][0]]) if suivants else None
            if suivants and not lien and AVEC.match(phrase[:debut]):
                lien = re.fullmatch(r",\s(?:la retenue du |le )(?P<pluriel>x{9})?barrage (?:de |d['’])?", phrase[fin:suivants[0][0]], re.I)
            avant = [i for i, n in enumerate(noms) if n[1] <= debut]
            if depart or APRES.match(suite) or DEBUT_PASSE.match(phrase):
                pass  # valeur de départ, ou nombre d'une autre période
            elif lien:
                k = noms.index(suivants[0])
                cibles = [noms[k][2]]
                while lien["pluriel"] and k + 1 < len(noms) and ENTRE_NOMS.fullmatch(phrase[noms[k][1]:noms[k + 1][0]]):
                    k += 1
                    cibles.append(noms[k][2])
                borne = max([precedent[0] if precedent else 0] + [c.end() for c in COUPURE.finditer(phrase[:debut])])
                stock = STOCK_M3 if unite == "m3" else STOCK_TAUX
                contexte = re.sub(r"^.*\bcontre\s*$", "", phrase[borne:debut])  # « 42 % pour X contre 18 % pour Y »
                if paire or _rejet(contexte, unite, nomme_apres=True) or APRES.match(phrase[noms[k][1]:]) or (
                        not stock.search(phrase[:debut]) and (unite == "m3" or not theme_stock)) or (
                        unite == "m3" and len(cibles) > 1):
                    cibles = None
            elif avant:
                liste = _liste_avant(phrase, noms, avant[-1])
                nom_debut, nom_fin, nom = noms[avant[-1]]
                contexte = phrase[nom_fin:debut]
                avant_nom = COUPURE.split(phrase[:liste[0][0]])[-1]
                pluriel = len(liste) > 1 and re.search(r"barrages\s?(?:de |d['’]|du )?$", phrase[:liste[0][0]], re.I)
                entre_eux = bool(re.search(r"respecti", phrase[liste[0][0]:]))
                if len(contexte) > 170 or contexte.strip() in (",", "et") or VERS_INCONNU.match(suite) or _rejet(contexte, unite, avant_nom) or PAS_SUJET.search(avant_nom):
                    cibles = None
                elif len(liste) == 1:
                    cibles = [nom]
                elif pluriel and entre_eux:
                    rang = respectif.get((avant[-1], unite), 0)
                    respectif[(avant[-1], unite)] = rang + 1 + paire
                    cibles = [n[2] for n in liste[rang:rang + 1 + paire]]
                elif pluriel and unite == "%":
                    cibles = [n[2] for n in liste]
                if paire and not (pluriel and entre_eux and unite == "%" and len(cibles) == 2):
                    cibles = None
                if cibles and unite == "m3" and not (STOCK_M3.search(contexte) or re.search(
                        STOCK_M3.pattern + r"[^,;]{0,40}$", avant_nom, re.I)):
                    cibles = None  # rien ne dit qu'il s'agit d'un volume stocké
                if cibles and unite == "%" and not (STOCK_TAUX.search(contexte) or STOCK_TAUX.search(avant_nom) or theme_stock
                        and re.search(r"(?:\best|\bsont|était|attei\w+|affich\w+|enregistr\w+|\bà|[(:]"
                                      r")\s?(?:actuellement |environ |près de |plus de |à )*$", contexte, re.I)):
                    cibles = None
                # Deuxième nombre du même barrage, sans mot qui le relie : douteux.
                if cibles and precedent and precedent[0] > nom_fin and not entre_eux and not (
                        STOCK_M3 if unite == "m3" else STOCK_TAUX).search(phrase[precedent[0]:debut]):
                    cibles = cibles if re.fullmatch(r"[^\d]*\bà (?:environ |près de |plus de )?", phrase[precedent[0]:debut]) else None
                if cibles:
                    date = _date(phrase, nom_fin, fin)
                    if IMPARFAIT.search(contexte) and not date:
                        cibles = None  # une valeur passée, sans dire quand
        precedent = (fin, cibles, date)
        premiere = convertir(m["n1"], m["mult1"] or m["mult"]) * facteur if paire else valeur
        for barrage, valeur in zip(cibles or [], [premiere, valeur] if paire else [valeur] * len(cibles or [])):
            if unite == "%" and not 0 <= valeur <= 100:
                continue
            capacite = CAPACITES.get(barrage)
            if unite == "m3" and (valeur < 1e4 or capacite and valeur > capacite * 1e6 * TOLERANCE):
                continue
            faits.append((barrage, "taux_remplissage" if unite == "%" else "volume_eau", valeur, unite, date))
    return faits


def extraire_faits_fiables(texte: str, entites) -> list[dict]:
    """Faits fiables du texte ; `entites` vient de src.ner.entites.extraire_spans."""
    faits, vus = [], set()
    theme_stock = bool(re.search(r"rempli", texte, re.I))
    for base, brute in decouper_phrases(texte):
        phrase = brute.replace("³", "3")
        noms = sorted((d - base, f - base, n) for d, f, t, n in entites
                      if t == "BARRAGE" and n in BARRAGES and base <= d < base + len(brute))
        for barrage, indicateur, valeur, unite, date in _faits_phrase(phrase, noms, theme_stock) if noms else []:
            if (barrage, indicateur, valeur) not in vus:  # répété dans le titre puis le texte
                vus.add((barrage, indicateur, valeur))
                faits.append({"sujet": barrage, "indicateur": indicateur, "valeur": valeur, "unite": unite,
                              "date": date, "lieu": BARRAGES[barrage], "phrase_source": brute.strip()})
    return faits
