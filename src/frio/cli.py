import argparse

from frio import config
from frio.ingestion.odre import ingest
from frio.pipeline import layers
from frio.spark import get_spark


def main() -> None:
    p = argparse.ArgumentParser(prog="frio")
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("ingest")
    i.add_argument("--start", type=int, default=2019)
    i.add_argument("--end", type=int, default=2024)
    for c in ("bronze", "silver", "quality", "gold"):
        sub.add_parser(c)
    a = p.parse_args()
    if a.cmd == "ingest":
        ingest(a.start, a.end)
        return
    spark = get_spark(f"frio-{a.cmd}")
    getattr(layers, a.cmd)(spark)
    print(f"[{a.cmd}] terminé (stockage: {config.STORAGE})")


if __name__ == "__main__":
    main()
