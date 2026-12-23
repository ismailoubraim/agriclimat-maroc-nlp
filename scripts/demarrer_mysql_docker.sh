#!/usr/bin/env bash
# Lance un MySQL propre au projet dans Docker, sur le port MYSQL_PORT de .env
# (3307), joignable seulement depuis cet ordinateur. Il ne touche pas au MySQL
# installé sur la machine. Sans effet s'il tourne déjà.
#
# Pour utiliser plutôt le MySQL de la machine : sql/creer_utilisateur.sql,
# puis adapter MYSQL_* dans .env.
#
# Usage : bash scripts/demarrer_mysql_docker.sh
# Arrêter : docker stop mysql-nlp-souss
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a

if docker container inspect mysql-nlp-souss > /dev/null 2>&1; then
    docker start mysql-nlp-souss
else
    # Les mots de passe passent par l'environnement, jamais dans la commande.
    # --restart unless-stopped : relancé au démarrage de l'ordinateur.
    export MYSQL_USER MYSQL_PASSWORD MYSQL_DATABASE MYSQL_RANDOM_ROOT_PASSWORD=yes
    docker run -d --name mysql-nlp-souss --restart unless-stopped \
        -p "127.0.0.1:${MYSQL_PORT}:3306" -v mysql-nlp-souss:/var/lib/mysql \
        -e MYSQL_USER -e MYSQL_PASSWORD -e MYSQL_DATABASE -e MYSQL_RANDOM_ROOT_PASSWORD \
        mysql:8.4 --innodb-buffer-pool-size=64M --performance-schema=OFF
fi
