{{ config(materialized='view') }}
select code_insee_region, date_locale,
       sum(eolien_mw) as eolien_observe_mwh, count(eolien_mw) as heures_eolien,
       sum(solaire_mw) as solaire_observe_mwh, count(solaire_mw) as heures_solaire
from {{ ref('fct_consommation_horaire') }}
group by code_insee_region, date_locale
