{{ config(severity='warn') }}
select count(*) as n from {{ ref('silver_eco2mix') }}
having count(eolien) < 0.90 * count(*) or count(solaire) < 0.90 * count(*)
