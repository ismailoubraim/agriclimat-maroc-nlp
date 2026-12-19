"""
Interface d'annotation de la pertinence (module 2), avec Streamlit.

Lancement :
    streamlit run scripts/annoter.py

Principes (voir D20 dans reports/journal.md et docs/guide_annotation.md) :
- on annote les articles qui ont un champ "split" (voir scripts/creer_splits.py) ;
- l'interface n'affiche JAMAIS la source, le type de source, l'URL ni la date :
  l'annotateur juge le texte seul, sans indice sur l'origine de l'article (D15) ;
  ces champs ne sont même pas lus depuis MongoDB pour l'affichage ;
- ordre aléatoire mais fixe : chaque article reçoit un rang calculé à partir
  de son identifiant et d'une graine, donc l'ordre est le même à chaque
  lancement et mélange train, validation, test, archive et rss ;
- reprise automatique : on ouvre le premier article non annoté dans cet
  ordre (rien n'est stocké en dehors de MongoDB) ;
- chaque étiquette est enregistrée dans l'article, champ "annotation" :
  {etiquette, note, date, version_guide, annotateur: "humain"}. Si on change une étiquette,
  l'ancienne est gardée dans "annotations_precedentes".

Deux modes (barre latérale) :
- « Annoter » : les articles pas encore annotés ;
- « Trancher les À revoir » : seulement les articles « a_revoir », avec la
  note laissée (étape 6 de la procédure du guide).
"""

import hashlib
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.collect.db import get_collection  # noqa: E402
from src.config import RACINE  # noqa: E402

GRAINE = 42
LONGUEUR_DEBUT = 1500  # ~2 ou 3 paragraphes : ce que le guide demande de lire d'abord
ETIQUETTES = {
    "pertinent": "✅ Pertinent",
    "non_pertinent": "❌ Non pertinent",
    "a_revoir": "❓ À revoir",
}


# --- Accès aux données ---------------------------------------------------------
@st.cache_resource
def collection():
    """Connexion MongoDB ouverte une seule fois (Streamlit relance le script à chaque clic)."""
    return get_collection()


def version_guide() -> str:
    """Version lue dans le guide lui-même : pas de copie à tenir à jour à la main."""
    texte = (RACINE / "docs" / "guide_annotation.md").read_text(encoding="utf-8")
    trouve = re.search(r"\*\*Version :\*\*\s*([\d.]+)", texte)
    if not trouve:
        st.error("Version introuvable dans docs/guide_annotation.md")
        st.stop()
    return trouve.group(1)


def rang(id_article) -> str:
    """Rang pseudo-aléatoire fixe : empreinte md5 de la graine et de l'identifiant."""
    return hashlib.md5(f"{GRAINE}-{id_article}".encode()).hexdigest()


def articles_ordonnes() -> list[dict]:
    """Les articles à annoter (identifiant + étiquette éventuelle), dans l'ordre fixe."""
    docs = collection().find({"split": {"$exists": True}}, {"annotation.etiquette": 1})
    return sorted(docs, key=lambda d: rang(d["_id"]))


def etiquette_de(doc: dict):
    return doc.get("annotation", {}).get("etiquette")


def enregistrer(id_article, etiquette: str, note: str) -> None:
    """Écrit l'annotation ; une annotation précédente est conservée, pas écrasée."""
    col = collection()
    ancienne = col.find_one({"_id": id_article}, {"annotation": 1}).get("annotation")
    operation = {"$set": {"annotation": {
        "etiquette": etiquette,
        "note": note.strip(),
        "date": datetime.now(timezone.utc),
        "version_guide": version_guide(),
        "annotateur": "humain",
    }}}
    if ancienne:
        operation["$push"] = {"annotations_precedentes": ancienne}
    col.update_one({"_id": id_article}, operation)


# --- Affichage -----------------------------------------------------------------
def afficher_compteurs(articles: list[dict]) -> None:
    """Avancement global (pas de détail par split : il dirait où l'on se trouve)."""
    total = len(articles)
    comptes = {e: sum(etiquette_de(d) == e for d in articles) for e in ETIQUETTES}
    faits = sum(comptes.values())
    st.sidebar.progress(faits / total if total else 0.0, text=f"{faits} / {total} annotés")
    for e, libelle in ETIQUETTES.items():
        st.sidebar.write(f"{libelle} : {comptes[e]}")


def afficher_article(id_article, mode: str) -> None:
    """Titre, début du texte, suite repliée, puis boutons et note."""
    # Projection volontairement limitée : ni source, ni type_source, ni url, ni date.
    doc = collection().find_one(
        {"_id": id_article},
        {"titre": 1, "texte_propre": 1, "tronque": 1, "annotation": 1},
    )
    annotation = doc.get("annotation", {})
    texte = doc.get("texte_propre", "")

    st.subheader(doc["titre"])
    if doc.get("tronque"):
        st.caption("⚠️ Texte tronqué (réservé aux abonnés) : juger sur le texte disponible (règle 9).")
    if annotation:
        # Étiquette existante, avec ce qui l'explique : règle du guide,
        # justification (annotations de Claude Code), note, auteur.
        lignes = [f"Étiquette actuelle : {ETIQUETTES[annotation['etiquette']]}"]
        if annotation.get("regle"):
            lignes.append(f"Règle du guide : {annotation['regle']}")
        if annotation.get("justification"):
            lignes.append(f"Justification : {annotation['justification']}")
        if annotation.get("note"):
            lignes.append(f"Note : « {annotation['note']} »")
        if annotation.get("annotateur"):
            lignes.append(f"Annotateur : {annotation['annotateur']}")
        st.info("  \n".join(lignes))  # deux espaces + \n = retour à la ligne en Markdown

    # Début du texte, coupé à la fin d'un paragraphe si possible.
    coupure = texte.rfind("\n", 0, LONGUEUR_DEBUT) if len(texte) > LONGUEUR_DEBUT else len(texte)
    if coupure <= 0:
        coupure = min(len(texte), LONGUEUR_DEBUT)
    st.write(texte[:coupure])
    if coupure < len(texte):
        with st.expander("Lire la suite"):
            st.write(texte[coupure:])

    # Clé liée à l'article : le champ note se vide en passant à l'article suivant.
    note = st.text_input("Note (facultative)", value=annotation.get("note", ""), key=f"note_{id_article}")
    # En mode « trancher », il faut décider : « À revoir » n'est plus proposé
    # (sinon l'article resterait indéfiniment en tête de liste).
    choix = {e: l for e, l in ETIQUETTES.items() if mode == "annoter" or e != "a_revoir"}
    colonnes = st.columns(len(choix))
    for colonne, (etiquette, libelle) in zip(colonnes, choix.items()):
        if colonne.button(libelle, key=f"{etiquette}_{id_article}", use_container_width=True):
            enregistrer(id_article, etiquette, note)
            if mode == "annoter":
                st.session_state.historique.append(id_article)
                st.session_state.courant = None  # retour au premier non annoté
            st.rerun()


def main() -> None:
    st.set_page_config(page_title="Annotation : pertinence", layout="centered")
    st.title("Annotation : pertinence")
    st.caption(f"Guide d'annotation, version {version_guide()} (docs/guide_annotation.md)")

    # Mémoire de la session : articles annotés dans l'ordre (pour « Précédent »)
    # et article affiché quand on est revenu en arrière.
    st.session_state.setdefault("historique", [])
    st.session_state.setdefault("courant", None)

    articles = articles_ordonnes()
    afficher_compteurs(articles)
    mode = st.sidebar.radio("Mode", ["annoter", "trancher"],
                            format_func={"annoter": "Annoter", "trancher": "Trancher les À revoir"}.get)

    if mode == "trancher":
        a_revoir = [d["_id"] for d in articles if etiquette_de(d) == "a_revoir"]
        if not a_revoir:
            st.success("Aucun article « À revoir ».")
            return
        st.write(f"**{len(a_revoir)}** article(s) à trancher.")
        afficher_article(a_revoir[0], mode)
        return

    # Mode « Annoter »
    if st.session_state.historique and st.sidebar.button("← Article précédent"):
        st.session_state.courant = st.session_state.historique.pop()
        st.rerun()

    id_article = st.session_state.courant
    if id_article is None:
        restants = [d["_id"] for d in articles if etiquette_de(d) is None]
        if not restants:
            st.success("Tous les articles sont annotés.")
            return
        id_article = restants[0]
    afficher_article(id_article, mode)


main()
