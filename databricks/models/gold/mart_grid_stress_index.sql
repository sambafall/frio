with charge as (
    select code_insee_region, ts_hour, conso_mw - eolien_mw - solaire_mw as residuelle_mw,
           ech_physiques_mw
    from {{ ref('fct_consommation_horaire') }}
    where mesures_conso = 2 and eolien_mw is not null and solaire_mw is not null
)
select *, 100.0 * percent_rank() over (
    partition by code_insee_region order by residuelle_mw
) as indice
from charge
