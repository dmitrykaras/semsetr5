"""Разбор CSV бенчмарка: медианы по повторам, проверка идентичности данных, сводные таблицы.

Запуск:  python analyze.py
Вход:    bench-suite.csv, bench-1m.csv (в корне проекта)
Выход:   analysis/summary.csv, analysis/summary.md, analysis/checks.txt
"""
from __future__ import annotations

import os
import sys

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["bench-suite.csv", "bench-1m.csv"]

VARIANTS = ["pg_joined", "mongo_A_referenced", "mongo_B_embedded"]
LABELS = {
    "pg_joined": "PostgreSQL",
    "mongo_A_referenced": "MongoDB A",
    "mongo_B_embedded": "MongoDB B",
}
SCENARIOS = [
    "bulk_load", "size_mb", "order_full", "tickets_by_train",
    "orders_of_card", "aggregation_revenue", "update_ticket", "create_order",
]


def load() -> pd.DataFrame:
    frames = []
    for name in FILES:
        path = os.path.join(BASE, name)
        if not os.path.exists(path):
            print(f"[skip] нет файла {name}")
            continue
        df = pd.read_csv(path)
        df["source"] = name
        frames.append(df)
    if not frames:
        sys.exit("Нет входных CSV")
    data = pd.concat(frames, ignore_index=True)
    for col in ("run", "durability", "variant", "db", "scenario"):
        data[col] = data[col].astype(str).str.strip()
    return data


def summary(df: pd.DataFrame) -> pd.DataFrame:
    keys = ["db", "variant", "durability", "scale", "scenario"]
    rows = []
    for key, g in df.groupby(keys, sort=False):
        rec = dict(zip(keys, key))
        rec["n"] = len(g)
        for col, prefix in (("mean_ms", "mean"), ("p50_ms", "p50"), ("p95_ms", "p95"),
                            ("value", "value")):
            s = g[col].dropna()
            if len(s):
                rec[f"{prefix}_median"] = float(s.median())
                rec[f"{prefix}_min"] = float(s.min())
                rec[f"{prefix}_max"] = float(s.max())
            else:
                rec[f"{prefix}_median"] = float("nan")
                rec[f"{prefix}_min"] = float("nan")
                rec[f"{prefix}_max"] = float("nan")
        rows.append(rec)
    out = pd.DataFrame(rows)
    order = {v: i for i, v in enumerate(VARIANTS)}
    out["_o"] = out["variant"].map(order).fillna(9)
    out["_s"] = out["scale"].astype(int)
    out = out.sort_values(["_s", "scenario", "durability", "_o"]).drop(columns=["_o", "_s"])
    return out.reset_index(drop=True)


def fmt(x: float, digits: int = 2) -> str:
    if pd.isna(x):
        return "—"
    s = f"{x:,.{digits}f}".replace(",", " ").replace(".", ",")
    return s


def md_tables(s: pd.DataFrame) -> str:
    lines: list[str] = []
    lines.append("# Сводка (медиана по повторам)\n")

    # --- размер БД ---
    lines.append("## Размер БД, МБ (strict)\n")
    sz = s[(s.scenario == "size_mb") & (s.durability == "strict")]
    lines.append("| Заказов | PostgreSQL | MongoDB A | MongoDB B |")
    lines.append("|---:|---:|---:|---:|")
    for scale in sorted(sz.scale.unique()):
        row = [f"{scale:,}".replace(",", " ")]
        for v in VARIANTS:
            x = sz[(sz.scale == scale) & (sz.variant == v)]
            row.append(fmt(x.value_median.iloc[0]) if len(x) else "—")
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")

    # --- загрузка ---
    lines.append("## Загрузка, заказов/с (strict)\n")
    bl = s[(s.scenario == "bulk_load") & (s.durability == "strict")]
    lines.append("| Заказов | PostgreSQL | MongoDB A | MongoDB B |")
    lines.append("|---:|---:|---:|---:|")
    for scale in sorted(bl.scale.unique()):
        row = [f"{scale:,}".replace(",", " ")]
        for v in VARIANTS:
            x = bl[(bl.scale == scale) & (bl.variant == v)]
            row.append(fmt(x.value_median.iloc[0], 0) if len(x) else "—")
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")

    # --- сценарии: медиана mean_ms и разброс ---
    for sc in ["order_full", "tickets_by_train", "orders_of_card",
               "aggregation_revenue", "update_ticket", "create_order"]:
        lines.append(f"## {sc}: медиана mean, мс [min–max по повторам]\n")
        d = s[(s.scenario == sc) & (s.durability == "strict")]
        lines.append("| Заказов | PostgreSQL | MongoDB A | MongoDB B |")
        lines.append("|---:|---|---|---|")
        for scale in sorted(d.scale.unique()):
            row = [f"{scale:,}".replace(",", " ")]
            for v in VARIANTS:
                x = d[(d.scale == scale) & (d.variant == v)]
                if len(x):
                    x = x.iloc[0]
                    row.append(f"{fmt(x.mean_median)} [{fmt(x.mean_min)}–{fmt(x.mean_max)}]")
                else:
                    row.append("—")
            lines.append("| " + " | ".join(row) + " |")
        lines.append("")

    # --- strict vs relaxed ---
    lines.append("## strict vs relaxed (медиана mean, мс)\n")
    lines.append("| Сценарий | Заказов | PostgreSQL strict | PostgreSQL relaxed | Mongo A strict | Mongo A relaxed | Mongo B strict | Mongo B relaxed |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for sc in ["bulk_load", "order_full", "aggregation_revenue", "update_ticket", "create_order"]:
        for scale in sorted(s.scale.unique()):
            cells = [sc, f"{scale:,}".replace(",", " ")]
            for v in VARIANTS:
                for dur in ("strict", "relaxed"):
                    x = s[(s.scenario == sc) & (s.scale == scale) & (s.variant == v)
                          & (s.durability == dur)]
                    if len(x):
                        x = x.iloc[0]
                        val = x.value_median if sc == "bulk_load" else x.mean_median
                        cells.append(fmt(val, 0 if sc == "bulk_load" else 2))
                    else:
                        cells.append("—")
            lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    return "\n".join(lines)


def checks(df: pd.DataFrame) -> str:
    """Контрольные суммы: данные во всех вариантах должны совпадать."""
    out = ["Проверка идентичности данных (значение value по сценариям)", ""]
    for scale in sorted(df.scale.unique()):
        out.append(f"--- {scale:,} заказов ---".replace(",", " "))
        for sc in ["order_full", "aggregation_revenue", "tickets_by_train", "orders_of_card"]:
            sub = df[(df.scale == scale) & (df.scenario == sc)]
            vals = {}
            for v in VARIANTS:
                s = sub[sub.variant == v].value.dropna()
                vals[v] = sorted({round(float(x), 6) for x in s})
            out.append(f"  {sc:22s} " + "  ".join(f"{LABELS[v]}={vals[v]}" for v in VARIANTS))
        out.append("")
    return "\n".join(out)


def main() -> None:
    df = load()
    s = summary(df)
    os.makedirs(os.path.join(BASE, "analysis"), exist_ok=True)
    s.to_csv(os.path.join(BASE, "analysis", "summary.csv"), index=False, encoding="utf-8")
    with open(os.path.join(BASE, "analysis", "summary.md"), "w", encoding="utf-8") as f:
        f.write(md_tables(s))
    with open(os.path.join(BASE, "analysis", "checks.txt"), "w", encoding="utf-8") as f:
        f.write(checks(df) + "\n\n")
        f.write(f"Строк в исходных CSV: {len(df)}\n")
        f.write("Прогоны: " + ", ".join(sorted(df.run.unique())) + "\n")
    print(checks(df))
    print(f"\nГотово: {len(s)} групп, {len(df)} строк")


if __name__ == "__main__":
    main()
