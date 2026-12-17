"""
Lance la collecte des articles (module 0).

Exemples :
    python scripts/collecter.py                    # tous les flux actifs
    python scripts/collecter.py --source hespress  # flux dont le nom contient "hespress"
    python scripts/collecter.py --max 5            # 5 articles max par flux (test rapide)

Le script peut être relancé autant de fois qu'on veut : les articles déjà en
base sont reconnus par leur URL (normalisée) et ne sont ni re-téléchargés ni
dupliqués. On peut donc le planifier (ex. cron, une fois par jour).
"""

import argparse
import logging
import sys
from collections import Counter
from logging.handlers import RotatingFileHandler
from pathlib import Path

# Permet de lancer le script directement (python scripts/collecter.py) même
# sans `pip install -e .` : on ajoute la racine du projet au chemin d'import.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.collect.collecteur import collecter  # noqa: E402
from src.config import DOSSIER_RAW, charger_sources  # noqa: E402


def configurer_logs() -> None:
    """
    Journaux dans la console et dans data/raw/collecte.log.

    Rotation : RotatingFileHandler (bibliothèque standard) limite la taille du
    fichier. Quand collecte.log dépasse 1 Mo, il est renommé collecte.log.1
    (l'ancien .1 devient .2, etc.) et un nouveau fichier vide est commencé.
    On garde 5 anciens fichiers : au maximum ~6 Mo de journaux au total.
    Avantage par rapport à l'outil système logrotate : pas besoin de droits
    administrateur, et la règle voyage avec le code.
    """
    format_log = "%(asctime)s %(levelname)-7s %(name)s : %(message)s"
    fichier = RotatingFileHandler(
        DOSSIER_RAW / "collecte.log",
        maxBytes=1_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    logging.basicConfig(
        level=logging.INFO,
        format=format_log,
        handlers=[logging.StreamHandler(), fichier],
    )
    # Les bibliothèques externes sont trop bavardes en INFO.
    for bib in ("trafilatura", "urllib3", "htmldate", "charset_normalizer"):
        logging.getLogger(bib).setLevel(logging.ERROR)


def main() -> None:
    parser = argparse.ArgumentParser(description="Collecte des articles (RSS -> MongoDB)")
    parser.add_argument("--source", help="ne traiter que les flux dont le nom contient ce texte")
    parser.add_argument("--max", type=int, default=None, help="nombre max d'articles par flux")
    args = parser.parse_args()

    configurer_logs()
    bilan = collecter(charger_sources(), filtre_source=args.source, max_par_flux=args.max)

    # --- Bilan : affiché ET écrit dans collecte.log (historique des collectes) ---
    colonnes = ["insere", "insere_sans_texte", "deja_present", "erreur", "flux_en_erreur"]
    lignes = ["Bilan de la collecte",
              f"{'Source':28}" + "".join(f"{c:>19}" for c in colonnes)]
    total = Counter()
    for nom, compteur in bilan.items():
        total.update(compteur)
        lignes.append(f"{nom:28}" + "".join(f"{compteur[c]:>19}" for c in colonnes))
    lignes.append(f"{'TOTAL':28}" + "".join(f"{total[c]:>19}" for c in colonnes))
    logging.getLogger("collecte").info("\n" + "\n".join(lignes))


if __name__ == "__main__":
    main()
