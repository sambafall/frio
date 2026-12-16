{{ config(materialized='view') }}
select code_insee_region, date_locale, max(conso_mw) as pointe_mw,
       sum(case when mesures_conso = 2 then conso_mw end) as consommation_observee_mwh,
       count_if(mesures_conso = 2) as heures_completes
from {{ ref('fct_consommation_horaire') }}
group by code_insee_region, date_locale
