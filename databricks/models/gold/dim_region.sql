select code_insee_region, max_by(libelle_region, ts_utc) as libelle_region
from {{ ref('silver_eco2mix') }}
group by code_insee_region
