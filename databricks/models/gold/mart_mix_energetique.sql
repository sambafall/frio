-- Un MW moyen pendant une heure complète donne un MWh.
select code_insee_region, year(ts_hour) as annee,
       sum(eolien_mw) as eolien_mwh, count(eolien_mw) as heures_eolien,
       sum(solaire_mw) as solaire_mwh, count(solaire_mw) as heures_solaire,
       sum(thermique_mw) as thermique_mwh, count(thermique_mw) as heures_thermique,
       sum(nucleaire_mw) as nucleaire_mwh, count(nucleaire_mw) as heures_nucleaire,
       sum(hydraulique_mw) as hydraulique_mwh, count(hydraulique_mw) as heures_hydraulique,
       sum(bioenergies_mw) as bioenergies_mwh, count(bioenergies_mw) as heures_bioenergies,
       sum(pompage_mw) as pompage_mwh, count(pompage_mw) as heures_pompage,
       sum(ech_physiques_mw) as ech_physiques_mwh, count(ech_physiques_mw) as heures_ech_physiques,
       count(*) as heures_presentes
from {{ ref('fct_consommation_horaire') }}
group by 1, 2
