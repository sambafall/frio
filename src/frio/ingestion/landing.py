"""Extraits annuels immuables par exécution du job parent Lakeflow."""
from __future__ import annotations

import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from frio.ingestion.odre import MeteoExtractor, OdreExtractor

EXTRACTORS = {"eco2mix": OdreExtractor, "meteo": MeteoExtractor}


def landing_file(catalog: str, source: str, year: int, run_id: str) -> Path:
    if catalog not in {"frio_dev", "frio_test", "frio_prod", "workspace"} or source not in EXTRACTORS:
        raise ValueError("Catalogue ou source inconnu")
    if not run_id.isdecimal() or not 2010 <= year < 2030:
        raise ValueError("Identifiant ou millésime invalide")
    return Path("/Volumes") / catalog / "frio_raw" / "landing" / source / run_id / f"{source}_{year}.csv"


def extract(source: str, path: Path, year: int) -> None:
    # Le renommage atomique des extracteurs est effectué sur le disque local du driver.
    with TemporaryDirectory() as tmp:
        result = EXTRACTORS[source](out_dir=Path(tmp)).extract_year(year)
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(result, path)
        print(f"Extraction {source} {year} : {path} ({result.stat().st_size} octets)")
