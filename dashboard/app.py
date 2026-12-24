"""
Dashboard d'AgriClimat Maroc : eau, climat et agriculture, avec une vue Souss-Massa.

Toutes les données viennent de MySQL (scripts/transferer_mysql.py). Les scores
de la page « Méthode et limites » sont lus dans les rapports de reports/, pour
ne jamais afficher un chiffre recopié à la main.

Usage :
    streamlit run dashboard/app.py
"""

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import pymysql
import streamlit as st

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.pipeline.mysql import connecter_mysql  # noqa: E402

st.set_page_config(page_title="AgriClimat Maroc", page_icon="💧", layout="wide")

BLEU, ORANGE = "#257de0", "#f47230"
ORIGINES = {"flux": "Flux quotidien", "archive": "Archive"}
COULEURS_ORIGINE = {"Flux quotidien": BLEU, "Archive": ORANGE}
TYPES = {
    "meteo_inondations": "Météo et inondations", "secheresse_ressources": "Sécheresse et ressources en eau",
    "infrastructures_eau": "Infrastructures de l'eau", "production_agricole": "Production agricole",
    "marches_prix": "Marchés et prix", "politiques_aides": "Politiques et aides", "autre": "Autre"}
INDICATEURS = {"taux_remplissage": "Taux de remplissage", "volume_eau": "Volume stocké"}
# Décisions écrites par les scripts d'évaluation, jamais à la main.
DECISION_FAITS = json.loads((RACINE / "config" / "faits_fiables.json").read_text(encoding="utf-8"))
AFFICHER_CHIFFRES = DECISION_FAITS["afficher_chiffres"]
SEUIL_INCERTAIN = json.loads((RACINE / "config" / "modele_types.json").read_text(encoding="utf-8"))["seuil_incertain"]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


# --- Lecture de MySQL ----------------------------------------------------------

@st.cache_data(ttl=600, show_spinner="Lecture de MySQL…")
def charger() -> dict[str, pd.DataFrame]:
    """Les quatre tables (quelques milliers de lignes), gardées 10 minutes en mémoire."""
    connexion = connecter_mysql()
    try:
        tables = {}
        with connexion.cursor(pymysql.cursors.DictCursor) as cur:
            for nom in ("articles", "entites", "faits", "themes"):
                cur.execute(f"SELECT * FROM {nom}")
                tables[nom] = pd.DataFrame(cur.fetchall(), columns=[c[0] for c in cur.description])
    finally:
        connexion.close()
    a = tables["articles"]
    a["date_publication"] = pd.to_datetime(a["date_publication"])
    a["Origine"] = a["origine"].map(ORIGINES)
    a["Type"] = a["type_evenement"].map(TYPES).fillna("Non classé")
    a["region_souss"] = a["region_souss"].astype(bool)
    # Type prédit avec une probabilité basse (jamais pour un article annoté).
    a["incertain"] = pd.to_numeric(a["type_proba"]) < (SEUIL_INCERTAIN or 0)
    a["Type affiché"] = a["Type"] + a["incertain"].map({True: " (incertain)", False: ""})
    # Seuls les faits fiables sortent de la base (guide des faits, partie 5).
    tables["faits"] = tables["faits"][tables["faits"]["fiable"].astype(bool)]
    return tables


try:
    TABLES = charger()
except (pymysql.MySQLError, RuntimeError) as erreur:
    st.error(f"MySQL ne répond pas : {erreur}")
    st.info("Démarrer la base avec `bash scripts/demarrer_mysql_docker.sh`, puis "
            "`python scripts/transferer_mysql.py`.")
    st.stop()


# --- Outils d'affichage ----------------------------------------------------------

def nombre(n) -> str:
    """1234.5 -> « 1 234,5 »."""
    texte = f"{n:,.2f}".rstrip("0").rstrip(".") if n % 1 else f"{n:,.0f}"
    return texte.replace(",", "\u202f").replace(".", ",")


def afficher(fig, hauteur: int = 340, cle: str | None = None) -> None:
    """Style commun : fond blanc, grille discrète, pas de titre d'axe inutile."""
    fig.update_layout(height=hauteur, margin=dict(l=0, r=10, t=10, b=0), bargap=0.25,
                      font_color="#191919", legend=dict(orientation="h", y=1.12, x=0, title=None))
    fig.update_xaxes(title=None, gridcolor="#efefef")
    fig.update_yaxes(title=None, gridcolor="#efefef")
    st.plotly_chart(fig, width="stretch", key=cle, config={"displayModeBar": False, "locale": "fr"})


def barres(serie: pd.Series, unite: str, cle: str) -> None:
    """Barres horizontales, de la plus grande à la plus petite, valeur au bout."""
    if serie.empty:
        st.info("Aucune donnée pour ce choix.")
        return
    fig = px.bar(x=serie.values, y=serie.index, orientation="h", text=serie.values,
                 color_discrete_sequence=[BLEU])
    fig.update_traces(hovertemplate="%{y} : %{x} " + unite + "<extra></extra>", textposition="outside",
                      cliponaxis=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showticklabels=False, showgrid=False)
    afficher(fig, 60 + 30 * len(serie), cle)


def evolution(articles: pd.DataFrame, cle: str) -> None:
    """Archive par mois et flux par jour : deux graphiques, car les rythmes diffèrent."""
    colonnes = st.columns(2)
    for colonne, origine, pas in ((colonnes[0], "flux", "D"), (colonnes[1], "archive", "M")):
        a = articles[articles["origine"] == origine]
        with colonne:
            st.markdown(f"**{ORIGINES[origine]}** : articles par {'jour' if pas == 'D' else 'mois'}")
            if a.empty:
                st.info("Aucun article pour ce choix.")
                continue
            periodes = a["date_publication"].dt.to_period(pas)
            compte = periodes.value_counts().sort_index()
            compte = compte.reindex(pd.period_range(compte.index[0], compte.index[-1], freq=pas), fill_value=0)
            noms = [f"{p.day} {MOIS[p.month - 1]} {p.year}" if pas == "D" else f"{MOIS[p.month - 1]} {p.year}"
                    for p in compte.index]
            fig = px.bar(x=compte.index.to_timestamp(), y=compte.values, custom_data=[noms],
                         color_discrete_sequence=[COULEURS_ORIGINE[ORIGINES[origine]]])
            fig.update_traces(hovertemplate="%{customdata[0]} : %{y} articles<extra></extra>")
            fig.update_xaxes(showgrid=False, tickformat="%d/%m" if pas == "D" else "%Y",
                             dtick=86400000 if pas == "D" and len(compte) <= 10 else None)
            afficher(fig, 260, f"{cle}_{origine}")


def tableau_articles(articles: pd.DataFrame, cle: str, hauteur: int = 380) -> None:
    vue = articles.sort_values("date_publication", ascending=False)
    st.dataframe(
        vue[["date_publication", "titre", "url", "Type affiché", "source", "Origine", "region_souss", "nb_reprises"]],
        hide_index=True, width="stretch", height=hauteur, key=cle,
        column_config={
            "date_publication": st.column_config.DateColumn("Date", format="DD/MM/YYYY"),
            "titre": st.column_config.TextColumn("Titre", width="large"),
            "source": "Source", "Type affiché": "Type", "region_souss": st.column_config.CheckboxColumn("Souss-Massa"),
            "nb_reprises": st.column_config.NumberColumn("Reprises", help="Autres médias ayant publié le même texte"),
            "url": st.column_config.LinkColumn("Lien", display_text="Ouvrir")})


def faits_de(articles: pd.DataFrame) -> pd.DataFrame:
    f = TABLES["faits"].merge(articles[["id", "titre", "url", "source", "date_publication", "Origine"]],
                              left_on="article_id", right_on="id")
    f["Indicateur"] = f["indicateur"].map(INDICATEURS)
    f["Valeur"] = [f"{nombre(v)} {u}" for v, u in zip(f["valeur"], f["unite"])]
    return f.sort_values("date_publication", ascending=False)


def tableau_faits(faits: pd.DataFrame, cle: str, hauteur: int = 420) -> None:
    st.dataframe(
        faits[["sujet", "Indicateur", "Valeur", "date_fait", "lieu", "date_publication", "url", "phrase_source"]],
        hide_index=True, width="stretch", height=hauteur, key=cle,
        column_config={
            "sujet": "Barrage", "lieu": st.column_config.TextColumn("Bassin", help="Bassin du barrage, d'après le dictionnaire"),
            "date_fait": st.column_config.TextColumn("Date du fait", help="Telle qu'écrite ; vide si l'article ne la donne pas"),
            "date_publication": st.column_config.DateColumn("Publication", format="DD/MM/YYYY"),
            "phrase_source": st.column_config.TextColumn("Phrase source", width="large"),
            "url": st.column_config.LinkColumn("Article", display_text="Ouvrir")})


def phrases_sources(faits: pd.DataFrame, cle: str) -> None:
    """Sans les chiffres extraits : une ligne par phrase."""
    st.dataframe(faits.drop_duplicates(["article_id", "phrase_source"])[["date_publication", "phrase_source", "url"]],
                 hide_index=True, width="stretch", height=420, key=cle, column_config={
                     "date_publication": st.column_config.DateColumn("Publication", format="DD/MM/YYYY"),
                     "phrase_source": st.column_config.TextColumn("Phrase source", width="large"),
                     "url": st.column_config.LinkColumn("Article", display_text="Ouvrir")})


def filtre_origine() -> pd.DataFrame:
    """Choix gardé d'une page à l'autre (barre latérale)."""
    choix = st.sidebar.radio("Articles", ["Tous", "Flux quotidien", "Archive"], key="origine")
    st.sidebar.caption("Le flux est collecté chaque jour depuis décembre 2026. L'archive a été choisie "
                       "surtout par mots-clés : son évolution ne reflète pas toute l'actualité.")
    a = TABLES["articles"]
    return a if choix == "Tous" else a[a["Origine"] == choix]


# --- Pages -----------------------------------------------------------------------

def page_generale() -> None:
    st.title("AgriClimat Maroc")
    st.caption("L'eau, le climat et l'agriculture au Maroc, d'après la presse francophone.")
    cols = st.columns(4)
    cols[0].metric("Articles pertinents", nombre(len(ARTICLES)))
    cols[1].metric("dont flux quotidien", nombre((ARTICLES["origine"] == "flux").sum()))
    cols[2].metric("dont archive", nombre((ARTICLES["origine"] == "archive").sum()))
    cols[3].metric("Reprises (non comptées)", nombre(ARTICLES["nb_reprises"].sum()),
                   help="Même texte publié par un autre média : ce n'est pas un nouvel article.")
    st.subheader("Types d'événement")
    barres(ARTICLES["Type"].value_counts(), "articles", "types")
    if ARTICLES["incertain"].any():
        st.caption(f"{ARTICLES['incertain'].sum()} type(s) prédit(s) avec une probabilité basse, marqués « incertain » dans les listes.")
    st.subheader("Évolution dans le temps")
    evolution(ARTICLES, "general")
    st.subheader("Derniers articles")
    tableau_articles(ARTICLES.nlargest(20, "date_publication"), "derniers")


def page_souss() -> None:
    st.title("Souss-Massa")
    a = ARTICLES[ARTICLES["region_souss"]]
    st.caption("Articles dont au moins une phrase porte sur un lieu ou un barrage de la région (règle automatique).")
    if a.empty:
        st.info("Aucun article pour ce choix.")
        return
    f = faits_de(ARTICLES)
    f = f[f["lieu"] == "Souss-Massa"]  # barrages du bassin, dans tous les articles
    cols = st.columns(3)
    cols[0].metric("Articles", nombre(len(a)))
    cols[1].metric("Part des articles pertinents", f"{100 * len(a) / len(ARTICLES):.0f} %")
    cols[2].metric("Mesures sur les barrages de la région", nombre(len(f)))
    gauche, droite = st.columns(2)
    with gauche:
        st.subheader("Types d'événement")
        barres(a["Type"].value_counts(), "articles", "types_souss")
    with droite:
        st.subheader("Lieux et barrages de la région")
        e = TABLES["entites"]
        e = e[e["article_id"].isin(a["id"]) & (e["region"] == "Souss-Massa")]
        barres(e.groupby("nom")["article_id"].nunique().nlargest(10), "articles", "lieux_souss")
    st.subheader("Évolution dans le temps")
    evolution(a, "souss")
    st.subheader("Articles")
    tableau_articles(a, "articles_souss")
    st.subheader("Barrages de la région : remplissage et volume")
    if f.empty:
        st.info("Aucune mesure fiable pour ce choix.")
    elif AFFICHER_CHIFFRES:
        tableau_faits(f, "faits_souss", min(420, 40 + 35 * len(f)))
    else:
        phrases_sources(f, "faits_souss")


def page_faits() -> None:
    st.title("Remplissage des barrages")
    f = faits_de(ARTICLES)
    if f.empty:
        st.info("Aucun fait fiable pour ce choix.")
        return
    if not AFFICHER_CHIFFRES:
        st.warning("La précision de l'extraction est insuffisante pour afficher les chiffres : "
                   "voici seulement les phrases des articles.", icon="⚠️")
        phrases_sources(f, "phrases")
        return
    st.caption(f"Taux de remplissage et volumes d'eau stockés dans un barrage nommé. Sur le test, "
               f"{100 * DECISION_FAITS['precision_test']:.0f} % des faits affichés étaient justes, et "
               f"{100 * DECISION_FAITS['rappel_test']:.0f} % des faits présents étaient trouvés. "
               "La phrase source permet de vérifier.")
    indicateur = st.radio("Mesure", ["taux_remplissage", "volume_eau"], format_func=INDICATEURS.get, horizontal=True)
    t = f[f["indicateur"] == indicateur]
    if t.empty:
        st.info("Aucun fait de ce type pour ce choix.")
        return
    effectifs = t["sujet"].value_counts()
    # Par défaut, le barrage qui a le plus de mesures.
    choix = st.selectbox("Barrage", effectifs.index, format_func=lambda n: f"{n} ({effectifs[n]} mesures)")
    t = t[t["sujet"] == choix].copy()
    t["phrase"] = t["phrase_source"].str.wrap(80).str.replace("\n", "<br>")
    t["jour"] = t["date_publication"].dt.strftime("%d/%m/%Y")
    taux = indicateur == "taux_remplissage"
    t["y"] = t["valeur"] if taux else t["valeur"] / 1e6
    fig = px.scatter(t, x="date_publication", y="y", custom_data=["jour", "phrase", "Valeur"],
                     color_discrete_sequence=[BLEU])
    fig.update_traces(marker=dict(size=10, line=dict(width=2, color="white")),
                      hovertemplate="%{customdata[2]}, article du %{customdata[0]}<br>%{customdata[1]}<extra></extra>")
    fig.update_yaxes(range=[0, 105] if taux else [0, 1.08 * t["y"].max()], ticksuffix=" %" if taux else " Mm³")
    fig.update_xaxes(tickformat="%d/%m/%Y", nticks=8)
    afficher(fig, 300, "mesures")
    st.caption("En abscisse : la date de publication de l'article, pas toujours celle de la mesure.")

    st.subheader("Tous les faits fiables")
    mot = st.text_input("Barrage, bassin ou mot de la phrase", placeholder="Al Massira, Souss-Massa…")
    if mot:
        f = f[(f["sujet"] + " " + f["lieu"] + " " + f["phrase_source"]).str.contains(mot, case=False, regex=False)]
    st.caption(f"{nombre(len(f))} faits")
    tableau_faits(f, "faits")


def page_themes() -> None:
    st.title("Thèmes et entités")
    st.subheader("Thèmes")
    t = TABLES["themes"].merge(ARTICLES, left_on="article_id", right_on="id")
    if t.empty:
        st.info("Aucun thème pour ce choix.")
    else:
        barres(t["nom"].value_counts(), "articles", "themes")
        st.markdown("**Évolution** : articles par thème et par mois")
        annees = sorted(t["date_publication"].dt.year.unique(), reverse=True)
        annee = st.selectbox("Année", annees)
        g = t[t["date_publication"].dt.year == annee]
        grille = pd.crosstab(g["nom"], g["date_publication"].dt.month).reindex(columns=range(1, 13), fill_value=0)
        grille.columns = MOIS
        # Une seule teinte, du clair (peu) au foncé (beaucoup) ; zéro reste blanc.
        fig = px.imshow(grille, aspect="auto",
                        color_continuous_scale=["#ffffff", "#cce3fd", "#6aabf1", "#1b64be"])
        fig.update_traces(hovertemplate="%{y}, %{x} : %{z} articles<extra></extra>", xgap=2, ygap=2,
                          text=grille.astype(str).replace("0", "").values, texttemplate="%{text}")
        fig.update_coloraxes(showscale=False)
        afficher(fig, 80 + 34 * len(grille), "evolution_themes")
        st.caption("Jusqu'en novembre 2026, tous les articles viennent de l'archive, choisie surtout par mots-clés : "
                   "ces variations ne mesurent pas l'actualité réelle.")

    st.subheader("Entités les plus citées")
    e = TABLES["entites"]
    e = e[e["article_id"].isin(ARTICLES["id"])]
    onglets = st.tabs(["Lieux", "Barrages", "Organismes", "Cultures et élevage"])
    for onglet, typ in zip(onglets, ("LIEU", "BARRAGE", "ORGANISME", "CULTURE")):
        with onglet:
            barres(e[e["type"] == typ].groupby("nom")["article_id"].nunique().nlargest(15), "articles", typ)

    st.subheader("Carte des lieux et régions cités")
    lieux = (e[(e["type"] == "LIEU") & e["latitude"].notna() & (e["region"] != "Étranger")]
             .groupby(["nom", "region", "latitude", "longitude"], dropna=False)["article_id"].nunique()
             .reset_index(name="articles"))
    if lieux.empty:
        st.info("Aucun lieu pour ce choix.")
        return
    fig = px.scatter_map(lieux, lat="latitude", lon="longitude", size="articles", size_max=28, zoom=4.6,
                         center={"lat": 31.2, "lon": -7.2}, custom_data=["nom", "articles"],
                         color_discrete_sequence=[BLEU], map_style="carto-positron")
    fig.update_traces(hovertemplate="%{customdata[0]} : %{customdata[1]} articles<extra></extra>")
    afficher(fig, 560, "carte")
    st.caption("Taille du point : nombre d'articles. Seuls les lieux du dictionnaire ont des coordonnées ; "
               "une région est placée en son centre. Le fond de carte demande une connexion internet.")


def page_recherche() -> None:
    st.title("Recherche d'articles")
    a = ARTICLES
    c1, c2, c3 = st.columns([2, 1, 1])
    mot = c1.text_input("Mot du titre ou de l'extrait")
    debut, fin = a["date_publication"].min().date(), a["date_publication"].max().date()
    du = c2.date_input("Du", debut, min_value=debut, max_value=fin, format="DD/MM/YYYY")
    au = c3.date_input("Au", fin, min_value=debut, max_value=fin, format="DD/MM/YYYY")
    c1, c2, c3 = st.columns(3)
    sources = c1.multiselect("Source", sorted(a["source"].unique()), placeholder="Toutes")
    types = c2.multiselect("Type d'événement", list(TYPES.values()), placeholder="Tous")
    e = TABLES["entites"]
    e = e[(e["type"] == "LIEU") & e["region"].notna() & (e["region"] != "Étranger")]
    regions = c3.multiselect("Région", sorted(e["region"].unique()), placeholder="Toutes",
                             help="Souss-Massa : règle évaluée du module 4. Autres régions : au moins un lieu cité.")
    a = a[a["date_publication"].dt.date.between(du, au)]
    if mot:
        a = a[(a["titre"] + " " + a["extrait"]).str.contains(mot, case=False, regex=False)]
    if sources:
        a = a[a["source"].isin(sources)]
    if types:
        a = a[a["Type"].isin(types)]
    if regions:
        autres = [r for r in regions if r != "Souss-Massa"]
        garde = a["id"].isin(e[e["region"].isin(autres)]["article_id"])
        a = a[garde | (a["region_souss"] & ("Souss-Massa" in regions))]
    st.caption(f"{nombre(len(a))} articles")
    if a.empty:
        st.info("Aucun article ne correspond.")
        return
    tableau_articles(a, "recherche", 420)
    with st.expander("Lire les extraits (20 plus récents)"):
        for _, x in a.nlargest(20, "date_publication").iterrows():
            st.markdown(f"**[{x['titre'].replace('[', '(').replace(']', ')')}]({x['url']})**  \n"
                        f"{x['source']}, {x['date_publication']:%d/%m/%Y}")
            st.text(x["extrait"])


def tableau_rapport(fichier: str, entete: str, garder: str | None = None) -> None:
    """Affiche le DERNIER tableau du rapport dont l'en-tête commence par `entete`."""
    chemin = RACINE / "reports" / fichier
    lignes = chemin.read_text(encoding="utf-8").splitlines() if chemin.exists() else []
    debuts = [i for i, ligne in enumerate(lignes) if ligne.startswith(entete)]
    if not debuts:
        st.info(f"Tableau absent de reports/{fichier}.")
        return
    i = j = debuts[-1]
    while j < len(lignes) and lignes[j].startswith("|"):
        j += 1
    corps = [ligne for ligne in lignes[i + 2:j] if garder is None or garder in ligne]
    st.markdown("\n".join(lignes[i:i + 2] + corps))
    st.caption(f"Source : reports/{fichier}")


def page_methode() -> None:
    st.title("Méthode et limites")
    st.markdown("""
**Chaîne de traitement** : collecte RSS et archive → nettoyage et doublons → pertinence → type d'événement →
entités → faits chiffrés → thèmes → MySQL → ce dashboard.

**À savoir avant d'utiliser ces chiffres**
- Les annotations de référence ont été faites surtout par un modèle de langue (Claude Code), relues en partie par
  un humain : un échantillon pour la pertinence, 30 types (29 validés), 20 entités et 20 faits fiables (tous validés).
  Ces échantillons sont petits et ne mesurent ni les entités ni les faits oubliés.
- Les jeux de test sont petits : un écart de quelques points entre deux modèles n'est pas une preuve.
- CamemBERT donne des résultats différents selon la graine aléatoire (voir les ± ci-dessous).
- Pour les entités et les faits, le même annotateur a écrit les règles et annoté le test : ces scores sont
  probablement optimistes.
- Peu d'articles portent sur Souss-Massa : la page régionale donne des exemples, pas des tendances.
- L'archive a été choisie surtout par mots-clés : elle ne représente pas toute l'actualité.
- Une reprise du même texte par un autre média n'est pas comptée comme un nouvel article.
""")
    st.header("Pertinence (module 2)")
    st.markdown("Modèle retenu : CamemBERT v2. Jeu : les deux tests « flux réel » réunis (370 articles, 30 pertinents).")
    tableau_rapport("comparaison_modeles.md", "| jeu | modèle | précision", "| test_naturel_reunis |")
    st.header("Type d'événement (module 3)")
    st.markdown("Modèle retenu pour les articles non annotés : CamemBERT (règle fixée avant la comparaison).")
    tableau_rapport("comparaison_types.md", "| modèle | F1 macro validation")
    st.markdown("F1 par catégorie sur le test :")
    tableau_rapport("comparaison_types.md", "| catégorie | articles")
    if SEUIL_INCERTAIN:
        st.markdown(f"Un type prédit avec une probabilité sous {SEUIL_INCERTAIN:.2f} est marqué « incertain » :".replace(".", ","))
        tableau_rapport("comparaison_types.md", "| jeu | articles sous le seuil")
    st.header("Entités (module 4), 40 articles de test")
    tableau_rapport("resultats_entites.md", "| modèle | type")
    st.header("Faits fiables (module 5)")
    st.markdown("Taux ou volume d'un barrage nommé, les seuls affichés. Un fait est juste si barrage, valeur, date et "
                "bassin sont justes. Limite : la plupart des faits du test viennent de quatre articles au même format, "
                "et l'annotateur a lu le test avant d'écrire les règles.")
    tableau_rapport("resultats_faits_fiables.md", "| jeu | articles | faits annotés")
    st.markdown("**Première version** (tous les indicateurs, 40 autres articles), gardée en base mais plus affichée :")
    tableau_rapport("resultats_faits.md", "| mesure | précision")
    st.header("Thèmes (module 6)")
    tableau_rapport("comparaison_themes.md", "| méthode |")


PAGES = [
    st.Page(page_generale, title="Vue générale", icon="📊", default=True),
    st.Page(page_souss, title="Souss-Massa", icon="📍", url_path="souss"),
    st.Page(page_faits, title="Barrages", icon="💧", url_path="faits"),
    st.Page(page_themes, title="Thèmes et entités", icon="🗂️", url_path="themes"),
    st.Page(page_recherche, title="Recherche", icon="🔎", url_path="recherche"),
    st.Page(page_methode, title="Méthode et limites", icon="📋", url_path="methode"),
]
page = st.navigation(PAGES)
ARTICLES = filtre_origine()
page.run()
