from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from frio.ingestion import bronze
from frio.ingestion.landing import landing_file
from frio.ingestion.odre import MeteoExtractor


def test_landing_is_per_run_and_cannot_escape_volume():
    assert landing_file("workspace", "eco2mix", 2024, "2024").as_posix() == (
        "/Volumes/workspace/frio_raw/landing/eco2mix/2024/eco2mix_2024.csv"
    )
    assert landing_file("frio_test", "meteo", 2024, "71").as_posix() == (
        "/Volumes/frio_test/frio_raw/landing/meteo/71/meteo_2024.csv"
    )
    with pytest.raises(ValueError):
        landing_file("frio_test", "meteo", 2024, "../1")


def test_weather_api_response_is_never_silently_truncated(tmp_path):
    session = Mock()
    session.get.return_value.json.return_value = {
        "hourly": {"time": ["2024-01-01T00:00"], "temperature_2m": []}
    }
    api = MeteoExtractor(regions=[{"code": "84", "lat": 45, "lon": 4}], out_dir=tmp_path, session=session)
    with pytest.raises(ValueError):
        api.extract_year(2024)
    assert not (tmp_path / "meteo_2024.csv").exists()


@pytest.mark.parametrize("data", ["", "time,temperature\n", "time,temperature,code_insee_region,time\n"])
def test_invalid_snapshot_is_quarantined_before_overwrite(tmp_path, data):
    path = tmp_path / "meteo.csv"
    path.write_text(data, encoding="utf-8")
    engine = Mock()
    engine.catalog.tableExists.return_value = False
    with patch.object(bronze, "_log") as log, pytest.raises(bronze.InvalidSnapshot):
        bronze.load(engine, "frio_test", "meteo", 2024, path, "7")
    assert log.call_args.args[7] == "REJECTED"
    engine.read.schema.assert_not_called()


def test_replay_skips_current_digest_only(tmp_path):
    path = tmp_path / "meteo.csv"
    path.write_text("test", encoding="utf-8")
    engine = Mock()
    query = engine.table.return_value.where.return_value.select.return_value.distinct.return_value
    query.limit.return_value.collect.return_value = [(bronze.fingerprint(path),)]
    with patch.object(bronze, "_log") as log, patch.object(bronze, "F"):
        bronze.load(engine, "frio_test", "meteo", 2024, path, "8")
        assert log.call_args.args[7] == "UNCHANGED"
        path.write_text("correction", encoding="utf-8")
        with pytest.raises(bronze.InvalidSnapshot):
            bronze.load(engine, "frio_test", "meteo", 2024, path, "9")
        assert log.call_args.args[7] == "REJECTED"


def test_replacement_is_scoped_to_one_year():
    engine, df = Mock(), Mock()
    engine.catalog.tableExists.return_value = False
    df.withColumn.return_value = df
    writer = df.write
    writer.format.return_value = writer.mode.return_value = writer.option.return_value = writer
    with (patch.object(bronze, "fingerprint", return_value="hash"),
          patch.object(bronze, "read_snapshot", return_value=df),
          patch.object(bronze, "check_coverage", return_value=105408),
          patch.object(bronze, "F"), patch.object(bronze, "_log")):
        bronze.load(engine, "frio_test", "meteo", 2024, Path("input.csv"), "10")
    writer.option.assert_any_call("replaceWhere", "annee_source = 2024")
    writer.saveAsTable.assert_called_once_with("frio_test.frio_bronze.meteo")


def test_retry_after_delta_failure_then_replay(tmp_path):
    engine, df = Mock(), Mock()
    engine.table.return_value.columns = ["_schema_version"]
    path = tmp_path / "eco.csv"
    path.write_text("test", encoding="utf-8")
    digest = bronze.fingerprint(path)
    query = engine.table.return_value.where.return_value.select.return_value.distinct.return_value
    query.limit.return_value.collect.side_effect = [[(digest, None)], [(digest, None)], [(digest, 2)]]
    df.withColumn.return_value = df
    writer = df.write
    writer.format.return_value = writer.mode.return_value = writer.option.return_value = writer
    writer.saveAsTable.side_effect = [RuntimeError("delta"), None]
    with (patch.object(bronze, "read_snapshot", return_value=df),
          patch.object(bronze, "check_coverage", return_value=210816),
          patch.object(bronze, "F"), patch.object(bronze, "_log") as log):
        with pytest.raises(RuntimeError, match="delta"):
            bronze.load(engine, "frio_test", "eco2mix", 2024, path, "1")
        bronze.load(engine, "frio_test", "eco2mix", 2024, path, "2")
        bronze.load(engine, "frio_test", "eco2mix", 2024, path, "3")
    assert [call.args[7] for call in log.call_args_list] == ["FAILED", "LOADED", "UNCHANGED"]
    assert writer.saveAsTable.call_count == 2


def test_incomplete_year_cannot_erase_bronze(spark, tmp_path, monkeypatch):
    path = tmp_path / "meteo.csv"
    path.write_text("code_insee_region,time,temperature\n84,2024-01-01T00:00,1\n", encoding="utf-8-sig")
    df = bronze.read_snapshot(spark, "meteo", path)
    monkeypatch.setattr(bronze, "load_regions", lambda: [{"code": "84"}])
    with pytest.raises(bronze.InvalidSnapshot, match="incomplet"):
        bronze.check_coverage(df, "meteo", 2024)
