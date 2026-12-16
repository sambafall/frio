"""Extraction de l'éco2mix régional (ODRÉ, API Opendatasoft) et de la météo (Open-Meteo)."""
from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from frio import config

ODRE_BASE = "https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets"
METEO_URL = "https://archive-api.open-meteo.com/v1/archive"


def api_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(total=4, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504),
                  allowed_methods={"GET"})
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


class Extractor:
    """Base : un fichier brut par année, idempotent. L'année en cours est toujours rafraîchie."""

    def __init__(self, out_dir: Path, session: requests.Session | None = None):
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.http = session or api_session()

    def _needs_refresh(self, path: Path, year: int) -> bool:
        return (not path.exists()) or year >= dt.date.today().year

    def extract_year(self, year: int) -> Path:  # pragma: no cover
        raise NotImplementedError


class OdreExtractor(Extractor):
    def __init__(self, dataset: str = config.ODRE_DATASET, out_dir: Path | None = None, **kw):
        super().__init__(out_dir or config.DATA_DIR / "raw" / "eco2mix", **kw)
        self.dataset = dataset

    def extract_year(self, year: int) -> Path:
        path = self.out_dir / f"eco2mix_{year}.csv"
        if not self._needs_refresh(path, year):
            return path
        # L'endpoint /exports n'a pas la limite offset+limit <= 10 000 de /records.
        url = f"{ODRE_BASE}/{self.dataset}/exports/csv"
        params = {
            "where": f"date_heure >= date'{year}-01-01' AND date_heure < date'{year + 1}-01-01'",
            "delimiter": ";",
            "timezone": "UTC",
        }
        with self.http.get(url, params=params, stream=True, timeout=300) as r:
            r.raise_for_status()
            tmp = path.with_suffix(".tmp")
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(chunk_size=1 << 20):
                    f.write(chunk)
            tmp.replace(path)
        return path


class MeteoExtractor(Extractor):
    def __init__(self, regions: list[dict] | None = None, out_dir: Path | None = None, **kw):
        super().__init__(out_dir or config.DATA_DIR / "raw" / "meteo", **kw)
        self.regions = regions or config.load_regions()

    def extract_year(self, year: int) -> Path:
        path = self.out_dir / f"meteo_{year}.csv"
        if not self._needs_refresh(path, year):
            return path
        end = min(dt.date(year, 12, 31), dt.date.today() - dt.timedelta(days=5))
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["code_insee_region", "time", "temperature"])
            for reg in self.regions:
                params = {
                    "latitude": reg["lat"], "longitude": reg["lon"],
                    "start_date": f"{year}-01-01", "end_date": end.isoformat(),
                    "hourly": "temperature_2m", "timezone": "UTC",
                }
                r = self.http.get(METEO_URL, params=params, timeout=120)
                r.raise_for_status()
                h = r.json()["hourly"]
                for t, v in zip(h["time"], h["temperature_2m"], strict=True):
                    w.writerow([reg["code"], t, "" if v is None else v])
        tmp.replace(path)
        return path


def ingest(start: int, end: int) -> None:
    odre, meteo = OdreExtractor(), MeteoExtractor()
    for y in range(start, end + 1):
        print(f"[ingest] {y}: {odre.extract_year(y).name}, {meteo.extract_year(y).name}")
