-- Base MySQL du projet : résultats structurés lus par le dashboard.
-- Pas de texte complet : titre, court extrait et URL suffisent.
-- Exécuté par scripts/transferer_mysql.py (sans danger si les tables existent).

CREATE TABLE IF NOT EXISTS articles (
    id               CHAR(24)     NOT NULL PRIMARY KEY,   -- _id MongoDB
    titre            VARCHAR(500) NOT NULL,
    extrait          VARCHAR(400) NOT NULL,
    url              VARCHAR(768) NOT NULL UNIQUE,
    source           VARCHAR(60)  NOT NULL,
    origine          ENUM('flux', 'archive') NOT NULL,    -- collecte quotidienne ou archive
    date_publication DATETIME     NOT NULL,
    type_evenement   VARCHAR(40)  NULL,
    type_origine     ENUM('annotation', 'modele') NULL,   -- d'où vient la catégorie
    type_proba       DOUBLE       NULL,                   -- probabilité du modèle ; vide si annoté
    region_souss     BOOLEAN      NOT NULL DEFAULT FALSE,
    nb_reprises      INT          NOT NULL DEFAULT 0,     -- autres médias, non comptés comme articles
    INDEX (date_publication), INDEX (type_evenement), INDEX (source)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS entites (
    article_id CHAR(24)     NOT NULL,
    type       ENUM('LIEU', 'BARRAGE', 'ORGANISME', 'CULTURE') NOT NULL,
    nom        VARCHAR(150) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
    citations  INT          NOT NULL,
    region     VARCHAR(60)  NULL,
    latitude   DOUBLE       NULL,
    longitude  DOUBLE       NULL,
    PRIMARY KEY (article_id, type, nom),
    FOREIGN KEY (article_id) REFERENCES articles (id) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS faits (
    article_id    CHAR(24)     NOT NULL,
    numero        INT          NOT NULL,                  -- rang du fait dans l'article
    sujet         VARCHAR(150) NOT NULL,
    indicateur    VARCHAR(30)  NOT NULL,
    valeur        DOUBLE       NOT NULL,
    unite         VARCHAR(20)  NOT NULL,
    date_fait     VARCHAR(60)  NOT NULL DEFAULT '',       -- telle qu'écrite ; vide si absente
    lieu          VARCHAR(150) NOT NULL DEFAULT '',
    phrase_source TEXT         NOT NULL,
    fiable        BOOLEAN      NOT NULL DEFAULT FALSE,    -- seuls ces faits sont affichés
    PRIMARY KEY (article_id, numero),
    INDEX (indicateur),
    FOREIGN KEY (article_id) REFERENCES articles (id) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS themes (
    article_id CHAR(24)     NOT NULL PRIMARY KEY,
    numero     INT          NOT NULL,
    nom        VARCHAR(100) NOT NULL,
    score      DOUBLE       NOT NULL,
    FOREIGN KEY (article_id) REFERENCES articles (id) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
