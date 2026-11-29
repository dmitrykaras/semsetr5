"""Доступ к сводным результатам для текста отчёта."""
from __future__ import annotations

import os

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUMMARY = os.path.join(BASE, "analysis", "summary.csv")

_df = pd.read_csv(SUMMARY) if os.path.exists(SUMMARY) else pd.DataFrame()

LABELS = {
    "pg_joined": "PostgreSQL",
    "mongo_A_referenced": "MongoDB A",
    "mongo_B_embedded": "MongoDB B",
}


def row(variant: str, scale: int, scenario: str, durability: str = "strict") -> pd.Series | None:
    if _df.empty:
        return None
    sub = _df[(_df.variant == variant) & (_df.scale == scale) &
              (_df.scenario == scenario) & (_df.durability == durability)]
    return sub.iloc[0] if len(sub) else None


def med(variant: str, scale: int, scenario: str, col: str = "mean_median",
        durability: str = "strict") -> float:
    r = row(variant, scale, scenario, durability)
    if r is None:
        return float("nan")
    return float(r[col])


def ratio(a: float, b: float) -> float:
    return a / b if b else float("nan")


def fmt(x: float, digits: int = 1) -> str:
    if x != x:  # NaN
        return "—"
    if abs(x) >= 1000:
        s = f"{x:,.0f}".replace(",", " ")
    elif abs(x) >= 100:
        s = f"{x:,.{digits}f}"
    else:
        s = f"{x:,.{digits}f}"
    return s.replace(",", " ").replace(".", ",")


def has_data() -> bool:
    return not _df.empty
