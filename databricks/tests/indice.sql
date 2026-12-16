select code_insee_region
from {{ ref('mart_grid_stress_index') }}
group by code_insee_region
having count_if(indice is null or indice not between 0 and 100) > 0
    or count(*) <> count(distinct ts_hour)
union all
select code_insee_region from {{ ref('dim_region') }}
where code_insee_region not in (select code_insee_region from {{ ref('mart_grid_stress_index') }})
