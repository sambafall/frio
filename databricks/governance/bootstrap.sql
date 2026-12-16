-- Administrateur Unity Catalog. Remplacer toutes les occurrences de frio_dev pour test/prod.
CREATE CATALOG IF NOT EXISTS frio_dev;
USE CATALOG frio_dev;
CREATE SCHEMA IF NOT EXISTS frio_raw;
CREATE VOLUME IF NOT EXISTS frio_raw.landing;
CREATE SCHEMA IF NOT EXISTS frio;
CREATE SCHEMA IF NOT EXISTS frio_bronze;
CREATE SCHEMA IF NOT EXISTS frio_silver;
CREATE SCHEMA IF NOT EXISTS frio_gold;
CREATE SCHEMA IF NOT EXISTS frio_monitoring;

-- Classification descriptive. Les autorisations sont définies séparément ci-dessous.
ALTER SCHEMA frio_raw SET TAGS ('domaine' = 'energie', 'couche' = 'depot');
ALTER SCHEMA frio_bronze SET TAGS ('domaine' = 'energie', 'couche' = 'bronze');
ALTER SCHEMA frio_silver SET TAGS ('domaine' = 'energie', 'couche' = 'silver');
ALTER SCHEMA frio_gold SET TAGS ('domaine' = 'energie', 'couche' = 'gold', 'usage' = 'analyse');
ALTER SCHEMA frio_monitoring SET TAGS ('usage' = 'exploitation');

CREATE TABLE IF NOT EXISTS frio_monitoring.ingestion_logs (
    run_id STRING, source STRING, annee INT, fichier STRING, sha256 STRING,
    statut STRING, lignes BIGINT, motif STRING, logged_at TIMESTAMP
) USING DELTA COMMENT 'Journal technique de chaque tentative de chargement Bronze';
CREATE OR REPLACE VIEW frio_monitoring.quarantine AS
SELECT run_id, source, annee, fichier, sha256, motif, logged_at
FROM frio_monitoring.ingestion_logs WHERE statut = 'REJECTED';
CREATE TABLE IF NOT EXISTS frio_monitoring.quality_results (
    invocation_id STRING, test_id STRING, statut STRING, erreurs BIGINT, logged_at TIMESTAMP
) USING DELTA COMMENT 'Résultats des tests dbt par invocation';

-- Ces groupes doivent exister au niveau du compte, séparément par environnement.
GRANT USE CATALOG ON CATALOG frio_dev TO `frio_dev_ingest`;
GRANT USE CATALOG ON CATALOG frio_dev TO `frio_dev_spark`;
GRANT USE CATALOG ON CATALOG frio_dev TO `frio_dev_dbt`;
GRANT USE CATALOG ON CATALOG frio_dev TO `frio_dev_analysts`;
GRANT USE CATALOG ON CATALOG frio_dev TO `frio_dev_ops`;

GRANT USE SCHEMA ON SCHEMA frio_raw TO `frio_dev_ingest`;
GRANT READ VOLUME, WRITE VOLUME ON VOLUME frio_raw.landing TO `frio_dev_ingest`;

GRANT USE SCHEMA ON SCHEMA frio_raw TO `frio_dev_spark`;
GRANT READ VOLUME ON VOLUME frio_raw.landing TO `frio_dev_spark`;
GRANT USE SCHEMA, CREATE TABLE, SELECT, MODIFY ON SCHEMA frio_bronze TO `frio_dev_spark`;
GRANT USE SCHEMA ON SCHEMA frio_monitoring TO `frio_dev_spark`;
GRANT SELECT, MODIFY ON TABLE frio_monitoring.ingestion_logs TO `frio_dev_spark`;

GRANT USE SCHEMA ON SCHEMA frio TO `frio_dev_dbt`;
GRANT USE SCHEMA, SELECT ON SCHEMA frio_bronze TO `frio_dev_dbt`;
GRANT USE SCHEMA, CREATE TABLE, SELECT, MODIFY ON SCHEMA frio_silver TO `frio_dev_dbt`;
GRANT USE SCHEMA, CREATE TABLE, SELECT, MODIFY ON SCHEMA frio_gold TO `frio_dev_dbt`;
GRANT USE SCHEMA ON SCHEMA frio_monitoring TO `frio_dev_dbt`;
GRANT SELECT, MODIFY ON TABLE frio_monitoring.quality_results TO `frio_dev_dbt`;

GRANT USE SCHEMA, SELECT ON SCHEMA frio_gold TO `frio_dev_analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA frio_monitoring TO `frio_dev_ops`;
