-- Conserver les heures sans météo dans le fait, mais bloquer un millésime mal apparié.
select code_insee_region, year(ts_hour)
from {{ ref('fct_consommation_horaire') }}
group by 1, 2
having count(temperature) < 0.99 * count(*)
