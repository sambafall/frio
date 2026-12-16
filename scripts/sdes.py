"""Prépare le référentiel annuel public du SDES (électricité régionale, MWh)."""
import csv
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

from frio.config import ROOT, load_regions

URL = "https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1/datafiles/0723aad7-3e74-4c1f-8e59-87e2a5a37070/csv"


def aggregate(lines, codes, years):
    totals = defaultdict(Decimal)
    hidden = defaultdict(int)
    operators = defaultdict(set)
    for row in csv.DictReader(lines, delimiter=";"):
        code, year = row["CODE_REGION_CODE"], int(row["ANNEE"])
        if code not in codes or year not in years or row["FILIERE"] != "E":
            continue
        operators[code, year].add(row["OPERATEUR"])
        value = row["CONSO"].strip()
        if value in ("secret", ""):
            hidden[code, year] += 1
        else:
            totals[code, year] += Decimal(value)
    if set(totals) != {(c, y) for c in codes for y in years}:
        raise ValueError("Référentiel incomplet")
    return [(c, y, totals[c, y], hidden[c, y], int({"Enedis", "RTE"} <= operators[c, y]))
            for c, y in sorted(totals)]


if __name__ == "__main__":
    if len(sys.argv) > 1:
        data = Path(sys.argv[1]).read_bytes()
    else:
        with urlopen(URL, timeout=90) as response:
            data = response.read()
    codes = {r["code"] for r in load_regions()}
    rows = aggregate(data.decode("utf-8-sig").splitlines(), codes, range(2019, 2025))
    with (ROOT / "databricks/seeds/sdes_region.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["code_insee_region", "annee", "sdes_mwh", "lignes_masquees", "operateurs_ok"])
        writer.writerows(rows)
