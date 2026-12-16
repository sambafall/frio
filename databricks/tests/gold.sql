select code_insee_region
from {{ ref('mart_thermosensibilite') }}
group by code_insee_region, annee, type_jour, heure_locale
having count(*) <> 1 or min(n_obs) < 1
union all
select 'empty' from (select count(*) n from {{ ref('mart_thermosensibilite') }}) where n = 0
