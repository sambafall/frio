with typed as (
    select code_insee_region, libelle_region, try_cast(`date_heure` as timestamp) as ts_utc,
           try_cast(consommation as double) as consommation,
           try_cast(eolien as double) as eolien,
           try_cast(solaire as double) as solaire,
           _ingested_at, _source_file
    from {{ source('bronze', 'eco2mix') }}
), ranked as (
    select *, row_number() over (
        partition by code_insee_region, ts_utc
        order by _ingested_at desc, _source_file desc, consommation desc, eolien desc, solaire desc,
                 libelle_region
    ) as rn
    from typed
)
select code_insee_region, libelle_region, ts_utc, consommation, eolien, solaire
from ranked where rn = 1
