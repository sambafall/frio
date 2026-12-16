-- Chargements et éventuelles reprises du millésime de démonstration.
SELECT source, annee, statut, lignes, motif, logged_at
FROM workspace.frio_monitoring.ingestion_logs
WHERE annee = 2024
ORDER BY logged_at DESC LIMIT 10;

-- Résultat de la dernière invocation de tests dbt.
WITH latest AS (
  SELECT invocation_id FROM workspace.frio_monitoring.quality_results
  ORDER BY logged_at DESC LIMIT 1
)
SELECT statut, count(*) AS tests
FROM workspace.frio_monitoring.quality_results JOIN latest USING (invocation_id)
GROUP BY statut;

-- La clé horaire est en UTC. Une année civile de Paris a des bornes différentes.
SELECT count(DISTINCT code_insee_region) AS regions, count(*) AS heures_regionales,
       count_if(temperature IS NULL) AS heures_sans_meteo
FROM workspace.frio_gold.fct_consommation_horaire
WHERE year(ts_hour) = 2024;

-- Lecture métier pour un même créneau, par degré de baisse sous 15 °C.
SELECT r.libelle_region, round(-m.gradient_mw_par_degre, 1) AS mw_par_degre_de_baisse,
       round(m.r2, 3) AS r2, m.n_obs
FROM workspace.frio_gold.mart_thermosensibilite m
JOIN workspace.frio_gold.dim_region r USING (code_insee_region)
WHERE m.annee = 2024 AND m.type_jour = 'ouvre' AND m.heure_locale = 18
  AND m.n_obs >= 30 AND m.gradient_mw_par_degre IS NOT NULL
ORDER BY mw_par_degre_de_baisse DESC;
