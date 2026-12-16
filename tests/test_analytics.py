"""Exécute le SQL des modèles sur Spark local sans accès à un warehouse."""
from pathlib import Path

import pytest
from jinja2 import Environment, StrictUndefined

ROOT = Path(__file__).resolve().parents[1] / "databricks"


def render(path):
    template = Environment(undefined=StrictUndefined).from_string(path.read_text(encoding="utf-8"))
    return template.render(ref=lambda name: name, source=lambda schema, name: name,
                           config=lambda **kwargs: "", var=lambda key: 15)


def test_dbt_models_on_spark(spark):
    # Le 31 mars 2024 à 01 h UTC, ODRÉ fournit deux fois le même créneau.
    spark.sql("""select '84' code_insee_region, 'Auvergne' libelle_region,
                 date_heure, consommation, '10' eolien, '0' solaire,
                 '2' thermique, null nucleaire, '1' hydraulique, '3' bioenergies,
                 '-4' pompage, '25' ech_physiques,
                 timestamp '2025-01-01' _ingested_at, 'eco.csv' _source_file
                 from values ('2024-03-31T01:00:00Z','200'), ('2024-03-31T01:00:00Z','200'),
                 ('2024-03-31T01:30:00Z','220'), ('2024-04-07T01:00:00Z','300'),
                 ('2024-04-07T01:30:00Z','320'), ('2024-04-14T01:00:00Z','800'),
                 ('2024-04-14T01:30:00Z','800') t(date_heure, consommation)
              """).createOrReplaceTempView("eco2mix")
    spark.sql("""select '84' code_insee_region, time, temperature,
                 timestamp '2025-01-01' _ingested_at, 'meteo.csv' _source_file
                 from values ('2024-03-31T01:00','10'), ('2024-04-07T01:00','5'),
                 ('2024-04-14T01:00','15') t(time, temperature)
              """).createOrReplaceTempView("meteo")
    spark.sql("select date '2024-01-01' date_locale").createOrReplaceTempView("jours_feries")
    spark.sql("""select '84' code_insee_region, 2024 annee, 1200 sdes_mwh,
                 0 lignes_masquees, 1 operateurs_ok""").createOrReplaceTempView("sdes_region")
    paths = {p.stem: p for p in (ROOT / "models").glob("*/*.sql")}
    for name in sorted(paths, key=lambda n: (not n.startswith("silver"), n.startswith("mart"))):
        spark.sql(render(paths[name])).createOrReplaceTempView(name)

    for path in (ROOT / "tests").glob("*.sql"):
        # Résolution des colonnes et vérification de la syntaxe, sans lancer les seuils sur trois heures.
        spark.sql(render(path)).schema
    row, = spark.table("mart_thermosensibilite").collect()
    assert (row.heure_locale, row.type_jour, row.n_obs) == (3, "weekend_ferie", 2)
    assert row.gradient_mw_par_degre == pytest.approx(-20)
    assert row.r2 == pytest.approx(1.0)
    scores = spark.table("mart_grid_stress_index").orderBy("ts_hour").collect()
    assert [s.indice for s in scores] == [0, 50, 100]
    assert scores[0].residuelle_mw == 200
    mix, = spark.table("mart_mix_energetique").collect()
    assert mix.nucleaire_mwh is None and mix.pompage_mwh == -12
    annual, = spark.table("mart_reconciliation_sdes").collect()
    assert annual.heures_attendues == 8784 and annual.ecart_pct is None
