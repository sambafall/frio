import datetime as dt

import pytest

from frio import transform

TRUE_SLOPE = -1500.0  # MW par °C : la consommation monte quand la température baisse


def test_thermosensitivity_recovers_known_slope(spark):
    rows = []
    for day in range(40):
        t = (day * 7) % 17 - 2.0  # températures froides variées : -2 .. 14 °C
        rows.append(("84", 2023, "ouvre", 8, 40000 + TRUE_SLOPE * (t - 15), t))
    # points chauds : ne doivent pas influencer le gradient côté froid
    rows += [("84", 2023, "ouvre", 8, 30000.0, 25.0 + i) for i in range(10)]
    df = spark.createDataFrame(
        rows, "code_insee_region string, annee int, type_jour string, heure_locale int,"
              " conso_mw double, temperature double"
    )
    res = transform.thermosensitivity(df, threshold=15).collect()
    assert len(res) == 1
    assert res[0]["gradient_mw_par_degre"] == pytest.approx(TRUE_SLOPE, rel=1e-6)
    assert res[0]["r2"] == pytest.approx(1.0)
    assert res[0]["n_obs"] == 40


def test_hourly_keeps_only_complete_hours(spark):
    ts = lambda h, m: dt.datetime(2024, 1, 10, h, m)  # noqa: E731
    df = spark.createDataFrame(
        [("84", ts(8, 0), 100.0), ("84", ts(8, 30), 200.0), ("84", ts(9, 0), 300.0)],
        "code_insee_region string, ts_utc timestamp, consommation double",
    )
    out = transform.hourly_consumption(df).collect()
    assert len(out) == 1 and out[0]["conso_mw"] == 150.0


def test_calendar_local_hour_and_day_type(spark):
    # 2024-07-14 (férié, dimanche) 10:00 UTC = 12:00 Paris (été) ; 2024-01-10 (mercredi) 08:00 UTC = 09:00
    df = spark.createDataFrame(
    [("84", dt.datetime(2024, 7, 14, 10, 0, tzinfo=dt.timezone.utc)),
     ("84", dt.datetime(2024, 1, 10, 8, 0, tzinfo=dt.timezone.utc))],
    "code_insee_region string, ts_hour timestamp",
    )
    out = transform.add_calendar(df, transform.french_holidays(spark, range(2024, 2025)))
    rows = {r["date_locale"]: r for r in out.collect()}
    print("session tz:", spark.conf.get("spark.sql.session.timeZone"))
    print(df.collect())
    assert rows[dt.date(2024, 7, 14)]["heure_locale"] == 12
    assert rows[dt.date(2024, 7, 14)]["type_jour"] == "weekend_ferie"
    assert rows[dt.date(2024, 1, 10)]["heure_locale"] == 9
    assert rows[dt.date(2024, 1, 10)]["type_jour"] == "ouvre"
