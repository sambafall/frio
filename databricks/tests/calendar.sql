select count(*) as n
from {{ ref('fct_consommation_horaire') }}
having count(*) = 0 or min(year(date_locale)) < 2010 or max(year(date_locale)) > 2030
