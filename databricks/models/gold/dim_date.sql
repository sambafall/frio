with dates as (
    select explode(sequence(date '2010-01-01', date '2030-12-31', interval 1 day)) as date_locale
)
select d.date_locale, year(d.date_locale) as annee, month(d.date_locale) as mois,
       f.date_locale is not null as jour_ferie,
       case when dayofweek(d.date_locale) in (1, 7) or f.date_locale is not null
            then 'weekend_ferie' else 'ouvre' end as type_jour
from dates d
left join {{ ref('jours_feries') }} f on d.date_locale = f.date_locale
