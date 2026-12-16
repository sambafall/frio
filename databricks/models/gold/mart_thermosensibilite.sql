select f.code_insee_region, d.annee, d.type_jour, f.heure_locale,
       regr_slope(conso_mw, temperature) as gradient_mw_par_degre,
       regr_r2(conso_mw, temperature) as r2,
       count(*) as n_obs
from {{ ref('fct_consommation_horaire') }} f
join {{ ref('dim_date') }} d on d.date_locale = f.date_locale
where temperature < {{ var('threshold_c') | float }} and conso_mw is not null
group by 1, 2, 3, 4
