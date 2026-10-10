import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("FRIO_DATA_DIR", ROOT / "data"))
CONFIG_DIR = ROOT / "config"
STORAGE = os.getenv("FRIO_STORAGE", "local")  # local | s3 (MinIO)
S3_BUCKET = os.getenv("FRIO_S3_BUCKET", "frio")

ODRE_DATASET = os.getenv("FRIO_ODRE_DATASET", "eco2mix-regional-cons-def")
THRESHOLD_C = float(os.getenv("FRIO_THRESHOLD_C", "15"))


def lake_path(layer: str, name: str) -> str:
    """Chemin d'une table du lac : local ou s3a:// selon FRIO_STORAGE."""
    if STORAGE == "s3":
        return f"s3a://{S3_BUCKET}/{layer}/{name}"
    return str(DATA_DIR / layer / name)


def load_regions() -> list[dict]:
    with open(CONFIG_DIR / "regions.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)["regions"]
