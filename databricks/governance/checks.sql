-- Groupe ops. Adapter le catalogue à la cible.
USE CATALOG frio_dev;

SELECT run_id, source, annee, statut, lignes, sha256, logged_at
FROM frio_monitoring.ingestion_logs
ORDER BY logged_at DESC LIMIT 100;

SELECT run_id, source, annee, fichier, motif, logged_at
FROM frio_monitoring.quarantine
ORDER BY logged_at DESC LIMIT 50;

SELECT invocation_id, max(logged_at) AS execution, statut, count(*) AS tests
FROM frio_monitoring.quality_results
GROUP BY invocation_id, statut
ORDER BY execution DESC LIMIT 50;

-- Groupe analystes. Vérifier le nombre de régions et les bornes UTC par année.
SELECT year(ts_hour) AS annee_utc, count(DISTINCT code_insee_region) AS regions,
       min(ts_hour) AS debut, max(ts_hour) AS fin, count(*) AS heures_regionales,
       count_if(temperature IS NULL) AS heures_sans_meteo
FROM frio_gold.fct_consommation_horaire
GROUP BY 1 ORDER BY 1;

SELECT code_insee_region, annee, heure_locale, type_jour, gradient_mw_par_degre, r2, n_obs
FROM frio_gold.mart_thermosensibilite
WHERE n_obs >= 30 AND gradient_mw_par_degre IS NOT NULL
ORDER BY annee DESC, code_insee_region, heure_locale, type_jour LIMIT 100;
