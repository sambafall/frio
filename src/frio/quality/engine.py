from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import yaml
from pyspark.sql import DataFrame

from frio.quality.rules import REGISTRY, Rule, RuleResult


class Validator:
    def __init__(self, rules: list[Rule]):
        self.rules = rules

    @classmethod
    def from_config(cls, rule_dicts: list[dict]) -> "Validator":
        rules = []
        for d in rule_dicts:
            d = dict(d)
            rules.append(REGISTRY[d.pop("type")](**d))
        return cls(rules)

    @classmethod
    def from_yaml(cls, path: str | Path, dataset: str) -> "Validator":
        with open(path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        return cls.from_config(cfg["datasets"][dataset]["rules"])

    def run(self, df: DataFrame) -> list[RuleResult]:
        return [r.check(df) for r in self.rules]


def write_report(reports: dict[str, list[RuleResult]], out: Path) -> dict:
    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "datasets": {k: [r.to_dict() for r in v] for k, v in reports.items()},
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload
