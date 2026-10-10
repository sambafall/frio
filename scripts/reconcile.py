"""Réconciliation + benchmark : même calcul en Spark et en PL/pgSQL.

Critère : même nombre de groupes, écart relatif max < 1e-6 sur gradient et r2.
"""
import os
import time

import pandas as pd
import psycopg2

from frio import config, transform
from frio.spark import get_spark

KEYS = ["code_insee_region", "annee", "type_jour", "heure_locale"]


def run_spark(threshold: float) -> tuple[pd.DataFrame, float]:
    spark = get_spark("frio-reconcile")
    hourly = spark.read.format("delta").load(config.lake_path("gold", "hourly"))
    t0 = time.perf_counter()
    df = transform.thermosensitivity(hourly, threshold).toPandas()
    return df, time.perf_counter() - t0


def run_pg(threshold: float) -> tuple[pd.DataFrame, float]:
    conn = psycopg2.connect(host=os.getenv("PG_HOST", "localhost"), dbname="frio",
                            user=os.getenv("PG_USER", "frio"), password=os.getenv("PG_PASSWORD", "frio"))
    t0 = time.perf_counter()
    with conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM frio.thermosensibilite(%s)", (threshold,))
        cols = [d[0] for d in cur.description]
        df = pd.DataFrame(cur.fetchall(), columns=cols)
    return df, time.perf_counter() - t0


if __name__ == "__main__":
    th = config.THRESHOLD_C
    s, ts = run_spark(th)
    p, tp = run_pg(th)
    m = s.merge(p, on=KEYS, suffixes=("_spark", "_pg"), how="outer", indicator=True)
    only = (m["_merge"] != "both").sum()
    both = m[m["_merge"] == "both"]
    rel = lambda a, b: ((both[a] - both[b]).abs() / both[b].abs().clip(lower=1e-12)).max()  # noqa: E731
    print(f"groupes: spark={len(s)} pg={len(p)} non appariés={only}")
    print(f"écart relatif max gradient={rel('gradient_mw_par_degre_spark', 'gradient_mw_par_degre_pg'):.2e}"
          f" r2={rel('r2_spark', 'r2_pg'):.2e}")
    print(f"temps: spark={ts:.2f}s pg={tp:.2f}s (volumétrie modeste : PG peut gagner, c'est attendu)")
