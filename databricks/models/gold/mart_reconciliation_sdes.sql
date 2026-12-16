with energie as (
    select code_insee_region, year(ts_hour) as annee,
           count_if(mesures_conso = 2) as heures_valides,
           sum(case when mesures_conso = 2 then conso_mw end) as odre_mwh
    from {{ ref('fct_consommation_horaire') }}
    group by 1, 2
), rapprochement as (
    select e.*, s.sdes_mwh, s.lignes_masquees,
           24 * datediff(make_date(e.annee + 1, 1, 1), make_date(e.annee, 1, 1)) as heures_attendues,
           case when s.operateurs_ok = 1 and s.lignes_masquees = 0 and s.sdes_mwh > 0
                then true else false end as reference_utilisable
    from energie e
    left join {{ ref('sdes_region') }} s using (code_insee_region, annee)
)
-- Tolérance explicite d'une heure par année. Aucune imputation.
select *, heures_attendues - heures_valides as heures_manquantes,
       case when reference_utilisable and heures_attendues - heures_valides between 0 and 1
               then 100.0 * (odre_mwh / sdes_mwh - 1) end as ecart_pct
from rapprochement
