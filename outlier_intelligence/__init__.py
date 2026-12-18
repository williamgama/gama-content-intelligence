"""Outlier Intelligence (GCI-011 frente A) — biblioteca/CLI stdlib original."""
from .core import (DEFAULT_TOLERANCES_DAYS, SCHEMA_VERSION, analyze_snapshots,
                   dedupe_snapshots, normalize_snapshot, percentile,
                   percentile_rank)
from .cli import load_snapshots

__all__ = [
    "SCHEMA_VERSION", "DEFAULT_TOLERANCES_DAYS", "analyze_snapshots",
    "dedupe_snapshots", "normalize_snapshot", "percentile", "percentile_rank",
    "load_snapshots",
]
