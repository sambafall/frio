"""Seul producteur des tables Bronze du catalogue Unity."""
from __future__ import annotations

import calendar
import csv
import hashlib
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType

from frio.config import load_regions

FIELDS = {
    "eco2mix": ("code_insee_region", "libelle_region", "date_heure", "consommation", "eolien", "solaire",
                "thermique", "nucleaire", "hydraulique", "bioenergies", "pompage", "ech_physiques"),
    "meteo": ("code_insee_region", "time", "temperature"),
}


class InvalidSnapshot(ValueError):
    """Le fichier entier est mis en quarantaine, sans modifier la dernière année valide."""


def fingerprint(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_snapshot(spark: SparkSession, source: str, path: Path) -> DataFrame:
    delimiter = ";" if source == "eco2mix" else ","
    with path.open(encoding="utf-8-sig", newline="") as stream:
        header = next(csv.reader(stream, delimiter=delimiter), [])
    missing = set(FIELDS[source]) - set(header)
    if missing or not all(header) or len(set(c.lower() for c in header)) != len(header):
        raise InvalidSnapshot(f"En-tête absent, ambigu ou incomplet. Champs manquants : {sorted(missing)}")
    schema = StructType([StructField(name, StringType()) for name in header])
    return (spark.read.schema(schema).option("header", True).option("sep", delimiter)
            .option("mode", "FAILFAST").option("enforceSchema", False)
            .csv(str(path)).select(*FIELDS[source]))


def check_coverage(df: DataFrame, source: str, year: int) -> int:
    """Contrôle de livraison par région sur un millésime UTC clos, avant tout écrasement."""
    stamp = "date_heure" if source == "eco2mix" else "time"
    expected = (365 + calendar.isleap(year)) * (48 if source == "eco2mix" else 24)
    regions = {r["code"] for r in load_regions()}
    counts = df.groupBy("code_insee_region").agg(
        F.count("*").alias("n"),
        F.count(F.when(F.col(stamp).startswith(f"{year}-"), 1)).alias("in_year"),
    ).collect()
    if not regions.issubset({r.code_insee_region for r in counts}):
        raise InvalidSnapshot("Livraison vide ou région manquante")
    for row in counts:
        if row.in_year != row.n or row.n < expected * 0.99:
            raise InvalidSnapshot(f"Millésime incorrect ou incomplet en région {row.code_insee_region}")
    return sum(r.n for r in counts)


def _log(spark, schema, run_id, source, year, path, digest, status, rows, reason=""):
    record = [(run_id, source, year, str(path), digest, status, rows, reason)]
    log = spark.createDataFrame(record, "run_id string, source string, annee int, fichier string, "
                                "sha256 string, statut string, lignes bigint, motif string")
    log.withColumn("logged_at", F.current_timestamp()).write.mode("append").saveAsTable(
        f"{schema}.ingestion_logs"
    )


def load(spark: SparkSession, catalog: str, source: str, year: int, path: Path, run_id: str) -> None:
    table = f"{catalog}.frio_bronze.{source}"
    monitor = f"{catalog}.frio_monitoring"
    digest, rows = "", 0
    try:
        digest = fingerprint(path)
        # Comparer à l'état courant de la table, pas à l'historique des empreintes.
        if spark.catalog.tableExists(table) and (
            source != "eco2mix" or "_schema_version" in spark.table(table).columns
        ):
            expected = {"_sha256": digest}
            if source == "eco2mix":
                expected["_schema_version"] = 2
            previous = (spark.table(table).where(F.col("annee_source") == year)
                        .select(*expected).distinct().limit(2).collect())
            if len(previous) == 1 and tuple(previous[0]) == tuple(expected.values()):
                _log(spark, monitor, run_id, source, year, path, digest, "UNCHANGED", 0)
                return
        df = read_snapshot(spark, source, path)
        rows = check_coverage(df, source, year)
        bronze = (df.withColumn("annee_source", F.lit(year))
                  .withColumn("_source_file", F.lit(str(path)))
                  .withColumn("_sha256", F.lit(digest))
                  .withColumn("_run_id", F.lit(run_id))
                  .withColumn("_ingested_at", F.current_timestamp()))
        if source == "eco2mix":
            bronze = bronze.withColumn("_schema_version", F.lit(2))
        (bronze.write.format("delta").mode("overwrite").option("mergeSchema", "true")
         .option("replaceWhere", f"annee_source = {year}").saveAsTable(table))
    except Exception as exc:
        # Les rejets restent dans le volume. Ne pas recopier le contenu des erreurs Spark en clair.
        malformed = isinstance(exc, (InvalidSnapshot, UnicodeError, csv.Error)) or any(
            code in str(exc) for code in ("MALFORMED_RECORD_IN_PARSING", "MALFORMED_CSV_RECORD")
        )
        reason = str(exc) if isinstance(exc, InvalidSnapshot) else type(exc).__name__
        status = "REJECTED" if malformed else "FAILED"
        _log(spark, monitor, run_id, source, year, path, digest, status, rows, reason)
        raise
    _log(spark, monitor, run_id, source, year, path, digest, "LOADED", rows)
