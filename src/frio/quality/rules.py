from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F


@dataclass
class RuleResult:
    rule: str
    status: str  # PASS | WARN | FAIL
    metric: float
    threshold: float
    details: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


class Rule(ABC):
    type_name: str

    def __init__(self, severity: str = "fail", **params):
        self.severity = severity
        self.params = params

    @property
    def name(self) -> str:
        return f"{self.type_name}({', '.join(f'{k}={v}' for k, v in self.params.items())})"

    def _result(self, metric: float, threshold: float, **details) -> RuleResult:
        ok = metric <= threshold
        status = "PASS" if ok else ("WARN" if self.severity == "warn" else "FAIL")
        return RuleResult(self.name, status, float(metric), float(threshold), details)

    @abstractmethod
    def check(self, df: DataFrame) -> RuleResult: ...


class SchemaRule(Rule):
    """Schema drift : colonnes attendues absentes."""

    type_name = "schema"

    def check(self, df):
        missing = sorted(set(self.params["expected_columns"]) - set(df.columns))
        return self._result(len(missing), 0, missing=missing)


class DuplicateRule(Rule):
    type_name = "duplicates"

    def check(self, df):
        keys = self.params["keys"]
        total = df.count()
        dups = total - df.dropDuplicates(keys).count()
        return self._result(dups, 0, rows=total)


class NullRateRule(Rule):
    type_name = "null_rate"

    def check(self, df):
        total = max(df.count(), 1)
        rates = {c: df.filter(F.col(c).isNull()).count() / total for c in self.params["columns"]}
        return self._result(max(rates.values()), self.params["max_rate"], rates=rates)


class RangeRule(Rule):
    """Valeurs aberrantes : proportion de lignes hors de [min, max]."""

    type_name = "range"

    def check(self, df):
        c = F.col(self.params["column"])
        total = max(df.count(), 1)
        out = df.filter((c < self.params["min"]) | (c > self.params["max"])).count()
        return self._result(out, 0, out_of_range=out, rows=total)


class TimeContinuityRule(Rule):
    """Trous dans la série temporelle (pas attendu = step_seconds), par partition."""

    type_name = "time_continuity"

    def check(self, df):
        ts, step = self.params["timestamp"], self.params["step_seconds"]
        part = self.params.get("partition", [])
        w = Window.partitionBy(*part).orderBy(ts) if part else Window.orderBy(ts)
        epoch = F.col(ts).cast("long")
        d = df.select(*part, ts).withColumn("delta", epoch - F.lag(epoch).over(w))
        missing = d.filter(F.col("delta") > step).agg(F.sum(F.col("delta") / step - 1)).first()[0]
        missing = float(missing or 0)
        total = df.count()
        ratio = missing / (total + missing) if (total + missing) else 0.0
        return self._result(ratio, self.params["max_missing_ratio"], missing_slots=missing, rows=total)


REGISTRY = {r.type_name: r for r in (SchemaRule, DuplicateRule, NullRateRule, RangeRule, TimeContinuityRule)}
