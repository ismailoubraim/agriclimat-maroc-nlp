"""
Transfert MongoDB -> MySQL (étape 5) : articles pertinents, entités, faits, thèmes.

Le texte complet reste dans MongoDB ; MySQL reçoit le titre, un extrait de
300 caractères et l'URL.

Relançable sans doublon : l'article est mis à jour s'il existe déjà (clé = _id
MongoDB), ses entités, faits et thème sont remplacés, et un article qui n'est
plus pertinent est retiré. Tout se fait dans une seule transaction : en cas
d'erreur, MySQL garde l'état précédent.

Usage :
    python scripts/transferer_mysql.py
"""

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from src.collect.db import get_collection  # noqa: E402
from src.ner.noms import BARRAGES, LIEUX  # noqa: E402
from src.pipeline.mysql import connecter_mysql  # noqa: E402
from src.pipeline.selection import FILTRE_PERTINENTS, type_article  # noqa: E402

LONGUEUR_EXTRAIT = 300


def creer_tables(cur) -> None:
    """Exécute sql/schema.sql (CREATE TABLE IF NOT EXISTS)."""
    lignes = (RACINE / "sql" / "schema.sql").read_text(encoding="utf-8").splitlines()
    sql = "\n".join(ligne.split("--")[0] for ligne in lignes)  # sans les commentaires
    cur.execute("SET sql_notes = 0")  # pas d'avertissement « table déjà créée »
    for instruction in filter(str.strip, sql.split(";")):
        cur.execute(instruction)


def ajouter_colonnes(cur) -> None:
    """Colonnes ajoutées après la première version du schéma (CREATE TABLE ne modifie pas une table)."""
    for table, colonne, definition in (
            ("articles", "type_proba", "DOUBLE NULL AFTER type_origine"),
            ("faits", "fiable", "BOOLEAN NOT NULL DEFAULT FALSE")):
        cur.execute("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = DATABASE() "
                    "AND table_name = %s AND column_name = %s", (table, colonne))
        if not cur.fetchone()[0]:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {colonne} {definition}")


def couper(texte: str, n: int) -> str:
    """Coupe au dernier mot entier avant n caractères."""
    texte = " ".join(texte.split())
    return texte if len(texte) <= n else texte[:n].rsplit(" ", 1)[0] + "…"


def inserer(cur, table: str, colonnes: str, lignes: list[tuple], suite: str = "") -> None:
    if lignes:
        marques = ", ".join(["%s"] * len(colonnes.split(",")))
        cur.executemany(f"INSERT INTO {table} ({colonnes}) VALUES ({marques}) {suite}", lignes)


def main() -> None:
    docs = list(get_collection().find(FILTRE_PERTINENTS))
    if not docs:
        sys.exit("Aucun article pertinent trouvé : transfert annulé.")
    articles, entites, faits, themes = [], [], [], []
    for d in docs:
        i = str(d["_id"])
        articles.append((
            i, d["titre_propre"][:500], couper(d["texte_propre"], LONGUEUR_EXTRAIT), d["url"], d["source"],
            "flux" if d["type_source"] == "rss" else "archive", d["date_publication"], type_article(d),
            "annotation" if d.get("type_evenement") else "modele" if d.get("prediction_type") else None,
            None if d.get("type_evenement") else (d.get("prediction_type") or {}).get("proba"),
            bool(d.get("region_souss")), len(d.get("reprises") or [])))
        for typ, noms in (d.get("entites") or {}).items():
            for e in noms:
                lieu = LIEUX.get(e["nom"], {}) if typ == "LIEU" else {}
                region = BARRAGES.get(e["nom"]) if typ == "BARRAGE" else lieu.get("region")
                entites.append((i, typ, e["nom"][:150], e["citations"], region, lieu.get("lat"), lieu.get("lon")))
        # Un fait fiable remplace le même chiffre trouvé par les règles générales.
        fiables = d.get("faits_fiables") or []
        vus = {(f["sujet"], f["indicateur"], f["valeur"]) for f in fiables}
        autres = [f for f in d.get("faits") or [] if (f["sujet"], f["indicateur"], f["valeur"]) not in vus]
        for n, f in enumerate(fiables + autres, 1):
            faits.append((i, n, f["sujet"][:150], f["indicateur"], f["valeur"], f["unite"], f["date"][:60],
                          f["lieu"][:150], f["phrase_source"], n <= len(fiables)))
        if d.get("theme"):
            themes.append((i, d["theme"]["numero"], d["theme"]["nom"], d["theme"]["score"]))

    connexion = connecter_mysql()
    try:
        with connexion.cursor() as cur:
            creer_tables(cur)
            ajouter_colonnes(cur)
            connexion.begin()
            colonnes = ("titre, extrait, url, source, origine, date_publication, type_evenement, "
                        "type_origine, type_proba, region_souss, nb_reprises")
            maj = ", ".join(f"{c} = VALUES({c})" for c in colonnes.split(", "))
            marques = ", ".join(["%s"] * len(docs))
            ids = [a[0] for a in articles]
            # ON DELETE CASCADE retire aussi les entités, faits et thèmes.
            cur.execute(f"DELETE FROM articles WHERE id NOT IN ({marques})", ids)
            retires = cur.rowcount
            inserer(cur, "articles", "id, " + colonnes, articles, f"ON DUPLICATE KEY UPDATE {maj}")
            for table in ("entites", "faits", "themes"):
                cur.execute(f"DELETE FROM {table}")
            inserer(cur, "entites", "article_id, type, nom, citations, region, latitude, longitude", entites)
            inserer(cur, "faits", "article_id, numero, sujet, indicateur, valeur, unite, date_fait, lieu, "
                                  "phrase_source, fiable", faits)
            inserer(cur, "themes", "article_id, numero, nom, score", themes)
        connexion.commit()
    except Exception:
        connexion.rollback()
        raise
    finally:
        connexion.close()
    print(f"MySQL à jour : {len(articles)} articles ({retires} retirés), {len(entites)} entités, "
          f"{len(faits)} faits dont {sum(f[-1] for f in faits)} fiables, {len(themes)} thèmes")


if __name__ == "__main__":
    main()
