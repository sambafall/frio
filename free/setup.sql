-- Objets personnels du projet dans le catalogue géré de Free Edition.
-- Aucun groupe de compte, droit supplémentaire ou emplacement externe.
CREATE SCHEMA IF NOT EXISTS workspace.frio;
CREATE SCHEMA IF NOT EXISTS workspace.frio_raw;
CREATE SCHEMA IF NOT EXISTS workspace.frio_bronze;
CREATE SCHEMA IF NOT EXISTS workspace.frio_silver;
CREATE SCHEMA IF NOT EXISTS workspace.frio_gold;
CREATE SCHEMA IF NOT EXISTS workspace.frio_monitoring;
CREATE VOLUME IF NOT EXISTS workspace.frio_raw.landing;
CREATE TABLE IF NOT EXISTS workspace.frio_monitoring.ingestion_logs (
    run_id STRING, source STRING, annee INT, fichier STRING, sha256 STRING,
    statut STRING, lignes BIGINT, motif STRING, logged_at TIMESTAMP
) USING DELTA COMMENT 'Journal technique de chaque tentative de chargement Bronze';
CREATE VIEW IF NOT EXISTS workspace.frio_monitoring.quarantine AS
SELECT run_id, source, annee, fichier, sha256, motif, logged_at
FROM workspace.frio_monitoring.ingestion_logs WHERE statut = 'REJECTED';
CREATE TABLE IF NOT EXISTS workspace.frio_monitoring.quality_results (
    invocation_id STRING, test_id STRING, statut STRING, erreurs BIGINT, logged_at TIMESTAMP
) USING DELTA COMMENT 'Résultats des tests dbt par invocation';
