"""
Relecture humaine (module 3 et 4) : valider ou corriger 30 types d'événement et
20 entités tirés au hasard, puis lire le taux d'accord.

Les réponses vont dans une collection à part, "relectures" : les annotations et
les prédictions des articles ne sont jamais modifiées. L'échantillon est tiré
une seule fois (graine 42) et gardé avec la proposition du moment ; on peut
fermer la page et reprendre plus tard.

Usage :
    streamlit run dashboard/relecture.py --server.port 8502
"""

import random
import re
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.collect.db import get_client, get_collection  # noqa: E402
from src.config import NOM_BASE  # noqa: E402
from src.ner.noms import cle_mot, decouper_phrases  # noqa: E402
from src.pipeline.selection import FILTRE_PERTINENTS, type_article  # noqa: E402

st.set_page_config(page_title="Relecture", page_icon="✅", layout="centered")

NB_TYPES, NB_ENTITES, GRAINE = 30, 20, 42
TYPES = {
    "meteo_inondations": "Météo et inondations", "secheresse_ressources": "Sécheresse et ressources en eau",
    "infrastructures_eau": "Infrastructures de l'eau", "production_agricole": "Production agricole",
    "marches_prix": "Marchés et prix", "politiques_aides": "Politiques et aides", "autre": "Autre"}
ENTITES = {"LIEU": "Lieu", "BARRAGE": "Barrage", "ORGANISME": "Organisme", "CULTURE": "Culture ou élevage",
           "AUCUNE": "Aucun des quatre (erreur)"}
RELECTURES = get_client()[NOM_BASE]["relectures"]


def phrase_de(nom: str, texte: str) -> str:
    """Première phrase qui contient le nom (ou une variante : premiers mots de même clé)."""
    mots = [cle_mot(m) for m in re.findall(r"[^\W_]{3,}", nom)]
    for _, phrase in decouper_phrases(texte):
        dedans = {cle_mot(m) for m in re.findall(r"[^\W_]+", phrase)}
        if mots and all(m in dedans for m in mots):
            return phrase.strip()
    return ""


def tirer_echantillon() -> None:
    """Crée les 50 questions au premier lancement ; ne fait rien ensuite."""
    if RELECTURES.count_documents({}):
        return
    articles = list(get_collection().find(FILTRE_PERTINENTS).sort("_id", 1))
    alea = random.Random(GRAINE)
    questions = []
    for a in alea.sample([a for a in articles if type_article(a)], NB_TYPES):
        questions.append({"genre": "type", "article_id": a["_id"], "proposition": type_article(a),
                          "origine": "annotation" if a.get("type_evenement") else "modèle"})
    entites = [(a, t, e["nom"]) for a in articles for t, noms in (a.get("entites") or {}).items() for e in noms]
    for a, t, nom in alea.sample(entites, NB_ENTITES):
        questions.append({"genre": "entite", "article_id": a["_id"], "nom": nom, "proposition": t, "origine": "modèle"})
    for i, q in enumerate(questions, 1):
        q.update(_id=f"{q['genre']}_{i:02d}", reponse=None)
    RELECTURES.insert_many(questions)


def enregistrer(question: dict, reponse: str, note: str) -> None:
    RELECTURES.update_one({"_id": question["_id"]}, {"$set": {
        "reponse": reponse, "note": note.strip(), "date": datetime.now()}})


def accord(questions: list[dict]) -> str:
    """« 25 sur 30 (83 %) », avec l'intervalle de Wilson à 95 % car l'échantillon est petit."""
    faites = [q for q in questions if q["reponse"]]
    if not faites:
        return "aucune réponse"
    n, k = len(faites), sum(q["reponse"] == q["proposition"] for q in faites)
    p, z = k / n, 1.96
    centre, marge = p + z * z / (2 * n), z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5
    bas, haut = (centre - marge) / (1 + z * z / n), (centre + marge) / (1 + z * z / n)
    return f"{k} sur {n} ({100 * p:.0f} %), entre {100 * bas:.0f} et {100 * haut:.0f} % à 95 %"


def page_questions(genre: str) -> None:
    questions = list(RELECTURES.find({"genre": genre}).sort("_id", 1))
    faites = sum(bool(q["reponse"]) for q in questions)
    st.progress(faites / len(questions), f"{faites} sur {len(questions)}")
    revoir = st.toggle("Revoir mes réponses", key=f"revoir_{genre}")
    restantes = questions if revoir else [q for q in questions if not q["reponse"]]
    if not restantes:
        st.success("Terminé. Le taux d'accord est dans l'onglet « Résultats ».")
        return
    if revoir:
        rang = st.number_input("Question", 1, len(restantes), 1, key=f"rang_{genre}")
        q = restantes[int(rang) - 1]
    else:
        q = restantes[0]
    a = get_collection().find_one({"_id": q["article_id"]}, {"titre_propre": 1, "texte_propre": 1})
    choix = TYPES if genre == "type" else ENTITES
    st.subheader(a["titre_propre"])
    if genre == "type":
        st.text(a["texte_propre"][:900] + ("…" if len(a["texte_propre"]) > 900 else ""))
        with st.expander("Lire tout l'article"):
            st.text(a["texte_propre"])
        st.markdown(f"Type proposé : **{choix[q['proposition']]}**")
    else:
        st.text(phrase_de(q["nom"], f"{a['titre_propre']}\n{a['texte_propre']}") or "(phrase non retrouvée : lire l'article)")
        with st.expander("Lire tout l'article"):
            st.text(a["texte_propre"])
        st.markdown(f"« **{q['nom']}** » est proposé comme : **{choix[q['proposition']]}**")
    actuelle = q["reponse"] or q["proposition"]
    with st.form(f"form_{q['_id']}", border=False):
        reponse = st.radio("Ta réponse (laisse le choix proposé s'il est juste)", list(choix), format_func=choix.get,
                           index=list(choix).index(actuelle))
        note = st.text_input("Remarque (facultatif)", q.get("note", ""))
        if st.form_submit_button("Enregistrer", type="primary"):
            enregistrer(q, reponse, note)
            st.rerun()


def page_resultats() -> None:
    questions = list(RELECTURES.find().sort("_id", 1))
    types = [q for q in questions if q["genre"] == "type"]
    st.markdown(f"**Types d'événement** : {accord(types)}")
    for origine in ("annotation", "modèle"):
        part = [q for q in types if q["origine"] == origine]
        if part:
            st.markdown(f"- dont {len(part)} type(s) venant de {'l’annotation' if origine == 'annotation' else 'CamemBERT'} : {accord(part)}")
    st.markdown(f"**Entités** : {accord([q for q in questions if q['genre'] == 'entite'])}")
    st.caption("Accord = part des propositions laissées telles quelles. La proposition est affichée avant la réponse, "
               "ce qui pousse un peu à l'accepter. Pour les entités, cette mesure ne voit pas les noms oubliés.")
    corrections = [q for q in questions if q["reponse"] and q["reponse"] != q["proposition"]]
    if corrections:
        noms = {**TYPES, **ENTITES}
        titres = {a["_id"]: a["titre_propre"] for a in get_collection().find(
            {"_id": {"$in": [q["article_id"] for q in corrections]}}, {"titre_propre": 1})}
        st.markdown("**Corrections**")
        st.dataframe([{"Article": titres[q["article_id"]], "Entité": q.get("nom", ""), "Proposé": noms[q["proposition"]],
                       "Ta réponse": noms[q["reponse"]], "Remarque": q.get("note", "")} for q in corrections],
                     hide_index=True, width="stretch")


tirer_echantillon()
st.title("Relecture")
onglets = st.tabs(["Types (30)", "Entités (20)", "Résultats"])
with onglets[0]:
    page_questions("type")
with onglets[1]:
    page_questions("entite")
with onglets[2]:
    page_resultats()
