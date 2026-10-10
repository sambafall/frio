"""Médaillon bronze / silver / gold sur Delta Lake."""
from __future__ import annotations

import re
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from frio import config, transform
from frio.quality import Validator, write_report


def _year(p: Path) -> int:
    return int(re.search(r"(\d{4})", p.stem).group(1))


def bronze(spark: SparkSession) -> None:
    """Brut + métadonnées d'ingestion. Rechargement par année (replaceWhere) = incrémental."""
    specs = {"eco2mix": (config.DATA_DIR / "raw" / "eco2mix", ";"),
             "meteo": (config.DATA_DIR / "raw" / "meteo", ",")}
    for name, (folder, sep) in specs.items():
        target = config.lake_path("bronze", name)
        for f in sorted(folder.glob("*.csv")):
            y = _year(f)
            df = (
                spark.read.option("header", True).option("delimiter", sep).csv(str(f))
                .withColumn("annee_source", F.lit(y))
                .withColumn("_source_file", F.lit(f.name))
                .withColumn("_ingested_at", F.current_timestamp())
            )
            (df.write.format("delta").mode("overwrite").partitionBy("annee_source")
               .option("replaceWhere", f"annee_source = {y}").save(target))
            print(f"[bronze] {name} {y}: {df.count()} lignes")


def silver(spark: SparkSession) -> None:
    eco = (
        spark.read.format("delta").load(config.lake_path("bronze", "eco2mix"))
        .select(
            F.col("code_insee_region"),
            F.to_timestamp("date_heure").alias("ts_utc"),
            F.col("consommation").cast("double"),
            F.col("eolien").cast("double"),
            F.col("solaire").cast("double"),
        )
        .filter(F.col("ts_utc").isNotNull() & F.col("code_insee_region").isNotNull())
        .dropDuplicates(["code_insee_region", "ts_utc"])
    )
    temp = (
        spark.read.format("delta").load(config.lake_path("bronze", "meteo"))
        .select("code_insee_region", F.to_timestamp("time").alias("ts_utc"),
                F.col("temperature").cast("double"))
        .dropDuplicates(["code_insee_region", "ts_utc"])
    )
    eco.write.format("delta").mode("overwrite").save(config.lake_path("silver", "eco2mix"))
    temp.write.format("delta").mode("overwrite").save(config.lake_path("silver", "temperature"))


def quality(spark: SparkSession) -> dict:
    reports = {}
    for ds, table in (("silver_eco2mix", "eco2mix"), ("silver_temperature", "temperature")):
        df = spark.read.format("delta").load(config.lake_path("silver", table))
        reports[ds] = Validator.from_yaml(config.CONFIG_DIR / "quality_rules.yaml", ds).run(df)
    out = write_report(reports, config.DATA_DIR / "quality" / "report.json")
    for ds, res in reports.items():
        for r in res:
            print(f"[quality] {ds:20s} {r.status:4s} {r.rule}")
    return out


def gold(spark: SparkSession) -> None:
    eco = spark.read.format("delta").load(config.lake_path("silver", "eco2mix"))
    temp = spark.read.format("delta").load(config.lake_path("silver", "temperature"))
    years = range(2010, 2031)
    hourly = transform.add_calendar(
        transform.join_temperature(transform.hourly_consumption(eco), temp),
        transform.french_holidays(spark, years),
    )
    hourly.write.format("delta").mode("overwrite").save(config.lake_path("gold", "hourly"))
    gradients = transform.thermosensitivity(hourly, config.THRESHOLD_C)
    gradients.write.format("delta").mode("overwrite").save(config.lake_path("gold", "thermosensibilite"))
    # Export léger pour le Streamlit (pas besoin de Spark côté app).
    out = config.DATA_DIR / "export"
    out.mkdir(parents=True, exist_ok=True)
    gradients.toPandas().to_parquet(out / "thermosensibilite.parquet", index=False)
