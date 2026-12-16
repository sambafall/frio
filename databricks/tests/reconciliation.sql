select code_insee_region
from {{ ref('mart_reconciliation_sdes') }}
group by code_insee_region, annee
having count(*) <> 1 or max(heures_valides - heures_attendues) > 0
    or count_if((ecart_pct is not null) <> (reference_utilisable and heures_manquantes between 0 and 1)) > 0
    or count_if(annee between 2019 and 2024 and sdes_mwh is null) > 0
