with observations as (
    select * from {{ ref('silver_temperature') }}
)
select code_insee_region as issue
from observations
group by code_insee_region
having code_insee_region is null or count(ts_utc) <> count(*)
    or count(distinct ts_utc) <> count(*)
    or count_if(unix_timestamp(ts_utc) % 3600 <> 0) > 0
    or count(*) < 0.99 * (1 + timestampdiff(second, min(ts_utc), max(ts_utc)) / 3600)
union all
select 'global' from observations
having count(*) = 0 or count(temperature) < 0.99 * count(*)
    or count_if(temperature not between -35 and 45) > 0
