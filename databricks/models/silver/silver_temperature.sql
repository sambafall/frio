with typed as (
    select code_insee_region, try_cast(`time` as timestamp) as ts_utc,
           try_cast(temperature as double) as temperature,
           _ingested_at, _source_file
    from {{ source('bronze', 'meteo') }}
), ranked as (
    select *, row_number() over (
        partition by code_insee_region, ts_utc
        order by _ingested_at desc, _source_file desc, temperature desc
    ) as rn
    from typed
)
select code_insee_region, ts_utc, temperature
from ranked where rn = 1
