"""Charge gold/hourly (Delta) dans PostgreSQL pour le miroir PL/pgSQL."""
import os

from frio import config
from frio.spark import get_spark

URL = os.getenv("PG_URL", "jdbc:postgresql://localhost:5432/frio")
PROPS = {"user": os.getenv("PG_USER", "frio"), "password": os.getenv("PG_PASSWORD", "frio"),
         "driver": "org.postgresql.Driver"}

if __name__ == "__main__":
    spark = get_spark("frio-load-pg", postgres=True)
    df = spark.read.format("delta").load(config.lake_path("gold", "hourly"))
    cols = ["code_insee_region", "ts_hour", "conso_mw", "temperature",
            "date_locale", "heure_locale", "annee", "type_jour"]
    (df.select(*cols).write.mode("overwrite").option("truncate", True)
       .jdbc(URL, "frio.hourly", properties=PROPS))
    print("hourly chargé dans PostgreSQL")
