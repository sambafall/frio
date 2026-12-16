"""Point d'entrée partagé des tâches Python et PySpark du bundle."""
import argparse
import inspect
import sys
from datetime import UTC, datetime
from pathlib import Path


def main():
    # Le lanceur serverless exécute le fichier compilé sans définir __file__.
    root = Path(inspect.getfile(main)).resolve().parents[1]
    sys.path.insert(0, str(root / "src"))
    from frio.ingestion.landing import EXTRACTORS, extract, landing_file

    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("extract", "bronze"))
    parser.add_argument("source", choices=EXTRACTORS)
    parser.add_argument("catalog")
    parser.add_argument("run_id")
    parser.add_argument("first_year", type=int)
    parser.add_argument("last_year", type=int)
    parser.add_argument("--execution-id", help="Identifiant Lakeflow distinct du lot de fichiers")
    args = parser.parse_args()
    if not 2010 <= args.first_year <= args.last_year < min(datetime.now(UTC).year, 2030):
        parser.error("Choisir des années UTC closes entre 2010 et 2029 (calendrier local jusqu'en 2030).")
    if args.step == "bronze":
        from pyspark.sql import SparkSession

        from frio.ingestion.bronze import load

        spark = SparkSession.builder.getOrCreate()
    for year in range(args.first_year, args.last_year + 1):
        path = landing_file(args.catalog, args.source, year, args.run_id)
        if args.step == "extract":
            extract(args.source, path, year)
        else:
            load(spark, args.catalog, args.source, year, path, args.execution_id or args.run_id)


if __name__ == "__main__":
    main()
