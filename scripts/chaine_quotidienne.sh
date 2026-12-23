#!/usr/bin/env bash
# Chaîne quotidienne, lancée par le timer systemd (installer_collecte_systemd.sh)
# ou à la main : bash scripts/chaine_quotidienne.sh
#
# 1. collecte puis prétraitement (le prétraitement ne tourne que si la collecte
#    a réussi) : leur statut est celui du script ;
# 2. étapes d'analyse. Chacune ne traite que les nouveaux articles et peut être
#    relancée. Si l'une échoue, une ligne « ÉCHEC » est écrite et les suivantes
#    tournent quand même : la collecte n'est jamais bloquée, et l'article manqué
#    sera repris le lendemain.
#
# La sortie de la dernière exécution est dans data/raw/cron.log.

cd "$(dirname "$0")/.." || exit 1
PY="${PYTHON:-.venv/bin/python}"
exec > data/raw/cron.log 2>&1

echo "=== Collecte et prétraitement ($(date '+%d/%m/%Y %H:%M'))"
"$PY" scripts/collecter.py && "$PY" scripts/pretraiter.py
statut=$?
[ $statut -eq 0 ] || echo "ÉCHEC : collecte ou prétraitement"

# Les modèles sont déjà sur le disque : pas d'accès à Hugging Face.
export HF_HUB_OFFLINE=1
etape() {
    echo "=== $1"
    shift
    "$PY" -W ignore "$@" || echo "ÉCHEC : $1 (collecte non touchée)"
}
etape "Pertinence (module 2)"        scripts/classer_flux.py --camembert-seul
etape "Type d'événement (module 3)"  scripts/classer_types.py
etape "Entités et faits (modules 4 et 5)" scripts/extraire_entites_faits.py
etape "Thèmes (module 6)"            scripts/attribuer_themes.py
etape "Transfert MySQL"              scripts/transferer_mysql.py

echo "=== Fin ($(date '+%H:%M'))"
exit $statut
