with typed as (
    select code_insee_region, libelle_region, try_cast(`date_heure` as timestamp) as ts_utc,
           try_cast(consommation as double) as consommation,
           try_cast(eolien as double) as eolien,
           try_cast(solaire as double) as solaire,
           try_cast(thermique as double) as thermique,
           try_cast(nucleaire as double) as nucleaire,
           try_cast(hydraulique as double) as hydraulique,
           try_cast(bioenergies as double) as bioenergies,
           try_cast(pompage as double) as pompage,
           try_cast(ech_physiques as double) as ech_physiques,
           _ingested_at, _source_file
    from {{ source('bronze', 'eco2mix') }}
), ranked as (
    select *, row_number() over (
        partition by code_insee_region, ts_utc
        order by _ingested_at desc, _source_file desc, consommation desc, eolien desc, solaire desc,
                 thermique desc, nucleaire desc, hydraulique desc, bioenergies desc, pompage desc, ech_physiques desc, libelle_region
    ) as rn
    from typed
)
select code_insee_region, libelle_region, ts_utc, consommation, eolien, solaire,
       thermique, nucleaire, hydraulique, bioenergies, pompage, ech_physiques
from ranked where rn = 1
