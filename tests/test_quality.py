import datetime as dt

from frio.quality import Validator

T0 = dt.datetime(2024, 1, 1)


def _eco(spark, offsets_min, values=None, region="84"):
    values = values or [1000.0] * len(offsets_min)
    rows = [(region, T0 + dt.timedelta(minutes=m), v) for m, v in zip(offsets_min, values)]
    return spark.createDataFrame(rows, "code_insee_region string, ts_utc timestamp, consommation double")


def _run(df, *rules):
    return {r.rule.split("(")[0]: r for r in Validator.from_config(list(rules)).run(df)}


def test_clean_series_passes(spark):
    df = _eco(spark, range(0, 300, 30))
    res = _run(
        df,
        {"type": "time_continuity", "timestamp": "ts_utc", "partition": ["code_insee_region"],
         "step_seconds": 1800, "max_missing_ratio": 0.01},
        {"type": "duplicates", "keys": ["code_insee_region", "ts_utc"]},
    )
    assert all(r.status == "PASS" for r in res.values())


def test_gap_is_detected_and_counted(spark):
    df = _eco(spark, [0, 30, 60, 150, 180])  # manque 90 et 120
    r = _run(df, {"type": "time_continuity", "timestamp": "ts_utc", "partition": ["code_insee_region"],
                  "step_seconds": 1800, "max_missing_ratio": 0.01})["time_continuity"]
    assert r.status == "FAIL" and r.details["missing_slots"] == 2


def test_duplicates_nulls_range_schema(spark):
    df = _eco(spark, [0, 0, 30, 60], values=[1000.0, 1000.0, None, -50.0])
    res = _run(
        df,
        {"type": "duplicates", "keys": ["code_insee_region", "ts_utc"]},
        {"type": "null_rate", "columns": ["consommation"], "max_rate": 0.1},
        {"type": "range", "column": "consommation", "min": 0, "max": 20000},
        {"type": "schema", "expected_columns": ["code_insee_region", "ts_utc", "eolien"]},
    )
    assert res["duplicates"].metric == 1
    assert res["null_rate"].status == "FAIL"
    assert res["range"].details["out_of_range"] == 1
    assert res["schema"].details["missing"] == ["eolien"]


def test_warn_severity(spark):
    df = _eco(spark, [0, 30], values=[None, 1.0])
    r = Validator.from_config([{"type": "null_rate", "columns": ["consommation"],
                                "max_rate": 0.1, "severity": "warn"}]).run(df)[0]
    assert r.status == "WARN"
