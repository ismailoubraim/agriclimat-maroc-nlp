"""
Connexion à MySQL (résultats structurés lus par le dashboard).
Identifiants lus dans .env (MYSQL_*), jamais écrits dans le code.
"""

import os

import pymysql

import src.config  # noqa: F401  (charge le fichier .env)


def connecter_mysql() -> pymysql.connections.Connection:
    manque = [v for v in ("MYSQL_USER", "MYSQL_PASSWORD") if not os.getenv(v)]
    if manque:
        raise RuntimeError(f"Variables absentes de .env : {', '.join(manque)} (voir .env.example)")
    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"), port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"],
        database=os.getenv("MYSQL_DATABASE", "nlp_souss"), charset="utf8mb4", connect_timeout=5)
