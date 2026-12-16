-- Databricks notebook source
-- MAGIC %md
-- MAGIC # Frio · Du froid à la demande électrique
-- MAGIC Les requêtes lisent les tables Gold. Comparons les régions à heure et type de jour constants.
-- MAGIC Une pente négative traduit une hausse de consommation quand la température baisse sous 15 °C.

-- COMMAND ----------

SELECT libelle_region AS region, round(-gradient_mw_par_degre,1) AS sensibilite FROM workspace.frio_gold.mart_thermosensibilite JOIN workspace.frio_gold.dim_region USING(code_insee_region) WHERE annee=2024 AND heure_locale=18 AND type_jour='ouvre' AND n_obs>=30 ORDER BY sensibilite DESC;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## Quand la charge résiduelle atteint-elle un maximum ?
-- MAGIC Le percentile compare chaque région à son propre historique. Il ne mesure aucune limite physique.
-- MAGIC Les échanges restent visibles séparément.

-- COMMAND ----------

SELECT libelle_region, ts_hour, residuelle_mw, ech_physiques_mw, indice
FROM workspace.frio_gold.mart_grid_stress_index JOIN workspace.frio_gold.dim_region USING(code_insee_region)
WHERE indice = 100 ORDER BY residuelle_mw DESC;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## Quelles données peut-on comparer ?
-- MAGIC Un écart absent signale une référence partielle ou plus d’une heure manquante.
-- MAGIC Les consommations livrées et la demande observée ont des périmètres différents.

-- COMMAND ----------

SELECT libelle_region, annee, heures_manquantes, lignes_masquees, reference_utilisable,
       round(odre_mwh / 1e6, 2) AS odre_twh, round(sdes_mwh / 1e6, 2) AS sdes_publie_twh,
       round(ecart_pct, 2) AS ecart_pct
FROM workspace.frio_gold.mart_reconciliation_sdes JOIN workspace.frio_gold.dim_region USING(code_insee_region)
ORDER BY annee DESC, libelle_region;
