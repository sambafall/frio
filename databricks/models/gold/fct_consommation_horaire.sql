with hours as (
    select code_insee_region, date_trunc('hour', ts_utc) as ts_hour,
           avg(consommation) as conso_mw,
           count(consommation) as mesures_conso,
           case when count(eolien) = 2 then avg(eolien) end as eolien_mw,
           case when count(solaire) = 2 then avg(solaire) end as solaire_mw
    from {{ ref('silver_eco2mix') }}
    group by 1, 2
    having count(*) = 2
), local_hours as (
    select *, from_utc_timestamp(ts_hour, 'Europe/Paris') as local_ts from hours
)
select h.code_insee_region, h.ts_hour, date(h.local_ts) as date_locale,
       hour(h.local_ts) as heure_locale, h.conso_mw, h.mesures_conso,
       h.eolien_mw, h.solaire_mw, t.temperature
from local_hours h
left join {{ ref('silver_temperature') }} t
  on h.code_insee_region = t.code_insee_region and h.ts_hour = t.ts_utc
