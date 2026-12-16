select code_insee_region, ts_hour
from {{ ref('fct_consommation_horaire') }}
group by 1, 2
having count(*) <> 1
