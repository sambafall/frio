with hours as (
    select code_insee_region, date_trunc('hour', ts_utc) as ts_hour,
           avg(consommation) as conso_mw,
           count(consommation) as mesures_conso,
           case when count(thermique) = 2 then avg(thermique) end as thermique_mw,
           case when count(nucleaire) = 2 then avg(nucleaire) end as nucleaire_mw,
           case when count(hydraulique) = 2 then avg(hydraulique) end as hydraulique_mw,
           case when count(bioenergies) = 2 then avg(bioenergies) end as bioenergies_mw,
           case when count(pompage) = 2 then avg(pompage) end as pompage_mw,
           case when count(ech_physiques) = 2 then avg(ech_physiques) end as ech_physiques_mw,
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
       h.eolien_mw, h.solaire_mw, t.temperature,
       h.thermique_mw, h.nucleaire_mw, h.hydraulique_mw, h.bioenergies_mw, h.pompage_mw, h.ech_physiques_mw
from local_hours h
left join {{ ref('silver_temperature') }} t
  on h.code_insee_region = t.code_insee_region and h.ts_hour = t.ts_utc
