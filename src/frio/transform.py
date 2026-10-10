"""Transformations pures (DataFrame -> DataFrame), sans I/O : testables sans Delta."""
from __future__ import annotations

import holidays
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F


def hourly_consumption(eco: DataFrame) -> DataFrame:
    """Pas 30 min -> horaire. Seules les heures complètes (2 pas) sont conservées."""
    return (
        eco.withColumn("ts_hour", F.date_trunc("hour", "ts_utc"))
        .groupBy("code_insee_region", "ts_hour")
        .agg(F.avg("consommation").alias("conso_mw"), F.count("*").alias("n_slots"))
        .filter(F.col("n_slots") == 2)
        .drop("n_slots")
    )


def french_holidays(spark: SparkSession, years: range) -> DataFrame:
    days = sorted(holidays.France(years=years).keys())
    return spark.createDataFrame([(d,) for d in days], "date_locale date")


def add_calendar(df: DataFrame, holidays_df: DataFrame) -> DataFrame:
    """Heure locale (Europe/Paris), année et type de jour (ouvré / week-end ou férié)."""
    local = F.from_utc_timestamp("ts_hour", "Europe/Paris")
    out = (
        df.withColumn("date_locale", F.to_date(local))
        .withColumn("heure_locale", F.hour(local))
        .withColumn("annee", F.year(local))
        .withColumn("dow", F.dayofweek(local))  # 1 = dimanche, 7 = samedi
        .join(F.broadcast(holidays_df.withColumn("is_ferie", F.lit(True))), "date_locale", "left")
    )
    non_ouvre = F.col("dow").isin(1, 7) | F.coalesce(F.col("is_ferie"), F.lit(False))
    return out.withColumn("type_jour", F.when(non_ouvre, "weekend_ferie").otherwise("ouvre")).drop(
        "dow", "is_ferie"
    )


def join_temperature(hourly: DataFrame, temp: DataFrame) -> DataFrame:
    t = temp.select("code_insee_region", F.col("ts_utc").alias("ts_hour"), "temperature")
    return hourly.join(t, ["code_insee_region", "ts_hour"], "inner").filter(
        F.col("temperature").isNotNull() & F.col("conso_mw").isNotNull()
    )


def thermosensitivity(hourly: DataFrame, threshold: float = 15.0) -> DataFrame:
    """Gradient (MW/°C) = pente de la régression conso ~ température, côté froid uniquement.

    Calculé par région x année x type de jour x heure locale pour neutraliser le cycle journalier.
    """
    return (
        hourly.filter(F.col("temperature") < threshold)
        .groupBy("code_insee_region", "annee", "type_jour", "heure_locale")
        .agg(
            F.expr("regr_slope(conso_mw, temperature)").alias("gradient_mw_par_degre"),
            F.expr("regr_r2(conso_mw, temperature)").alias("r2"),
            F.count("*").alias("n_obs"),
        )
    )
