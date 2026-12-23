#!/usr/bin/env bash
# Installe la chaîne quotidienne (scripts/chaine_quotidienne.sh : collecte,
# prétraitement, analyse, transfert MySQL) sous forme de timer systemd
# UTILISATEUR, à la place de la tâche cron (D29, D35 et D42 du journal).
#
# Pourquoi : cron ne rattrape pas une exécution manquée quand l'ordinateur
# est éteint. Avec Persistent=true, systemd lance la collecte manquée dès le
# démarrage de la session suivante.
#
# - une collecte par jour, à 19 h (heure où l'ordinateur est le plus souvent
#   allumé) ; si elle est manquée, elle est faite au prochain démarrage ;
# - timer « utilisateur » : pas besoin de sudo, mais il ne tourne que
#   lorsque la session est ouverte (sauf si « loginctl enable-linger » est
#   activé) ;
# - la sortie de la dernière exécution est dans data/raw/cron.log (même
#   fichier qu'avant), le détail dans data/raw/collecte.log.
#
# Usage (depuis la racine du projet) :
#   bash scripts/installer_collecte_systemd.sh
# Vérifier :
#   systemctl --user list-timers collecte-nlp-souss.timer
#   journalctl --user -u collecte-nlp-souss.service
# Lancer une collecte à la main :
#   systemctl --user start collecte-nlp-souss.service

set -euo pipefail

PROJET="$(cd "$(dirname "$0")/.." && pwd)"
DOSSIER_UNITES="$HOME/.config/systemd/user"
mkdir -p "$DOSSIER_UNITES"

# Service : ce qui est exécuté (une seule fois, puis il s'arrête).
cat > "$DOSSIER_UNITES/collecte-nlp-souss.service" <<EOF
[Unit]
Description=Projet NLP Souss : collecte RSS, analyse et transfert MySQL
# Attendre que le réseau soit disponible.
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
WorkingDirectory=$PROJET
# Toutes les étapes (collecte, prétraitement, modules 2 à 6, MySQL) sont dans
# ce script : un échec de l'analyse ne bloque pas la collecte (D35, D42).
ExecStart=/bin/bash scripts/chaine_quotidienne.sh
EOF

# Timer : quand lancer le service.
cat > "$DOSSIER_UNITES/collecte-nlp-souss.timer" <<EOF
[Unit]
Description=Collecte quotidienne du projet NLP Souss

[Timer]
OnCalendar=*-*-* 19:00:00
# Rattrape la collecte manquée si l'ordinateur était éteint à 19 h.
Persistent=true

[Install]
WantedBy=timers.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now collecte-nlp-souss.timer

# Retire l'ancienne tâche cron du projet (les autres tâches sont gardées).
# (« || true » : grep renvoie une erreur s'il ne garde aucune ligne, ce qui
# arrêterait le script à cause de « set -o pipefail ».)
ANCIEN_CRON="$(crontab -l 2>/dev/null || true)"
if grep -q "projet-nlp-souss" <<< "$ANCIEN_CRON"; then
    grep -v -e "projet-nlp-souss" -e "^# Projet NLP Souss" <<< "$ANCIEN_CRON" | crontab - || true
    echo "Ancienne tâche cron du projet retirée."
fi

systemctl --user list-timers collecte-nlp-souss.timer --no-pager
