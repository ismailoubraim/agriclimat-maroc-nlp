-- Pour utiliser un MySQL déjà installé (à lancer une fois, en administrateur) :
--   sudo mysql < sql/creer_utilisateur.sql
-- Remplacer d'abord MOT_DE_PASSE, puis le reporter dans .env (MYSQL_PASSWORD).
CREATE DATABASE IF NOT EXISTS nlp_souss CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'nlp_souss'@'localhost' IDENTIFIED BY 'MOT_DE_PASSE';
GRANT ALL PRIVILEGES ON nlp_souss.* TO 'nlp_souss'@'localhost';
