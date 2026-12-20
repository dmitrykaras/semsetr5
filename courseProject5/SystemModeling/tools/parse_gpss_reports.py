"""Разбор отчётов GPSS World (файлы report_*.txt) в JSON для записной и рисунков."""

import glob
import json
import math
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(BASE, "gpss_run")
RES = os.path.join(BASE, "results")


def parse(path):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        text = f.read()
    lines = text.splitlines()
    d = {"file": os.path.basename(path)}
    for i, ln in enumerate(lines):
        if "START TIME" in ln and "END TIME" in ln:
            nxt = lines[i + 1].split()
            if len(nxt) >= 5:
                d["end_time"] = float(nxt[1])
        m = re.match(r"\s*EDGE([123])\s+(\d+)\s+([\d.]+)\s+([\d.]+)", ln)
        if m:
            d.setdefault("edge", [None, None, None])[int(m.group(1)) - 1] = {
                "entries": int(m.group(2)), "util": float(m.group(3)),
                "ave_time": float(m.group(4))}
        m = re.match(r"\s*ORIGIN\s+(\d+)\s+([\d.]+)\s+([\d.]+)", ln)
        if m:
            d["origin"] = {"entries": int(m.group(1)), "util": float(m.group(2)),
                           "ave_time": float(m.group(3))}
        m = re.match(r"\s*(QE[123]|QO)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", ln)
        if m:
            d.setdefault("queue", {})[m.group(1)] = {
                "max": int(m.group(2)), "entry": int(m.group(4)),
                "entry0": int(m.group(5)), "ave_cont": float(m.group(6)),
                "ave_time": float(m.group(7)), "ave_time0": float(m.group(8))}
        m = re.match(r"\s*(RT|WQO)\s+([\d.]+)\s+([\d.]+)", ln)
        if m:
            d[m.group(1)] = {"mean": float(m.group(2)), "sd": float(m.group(3))}
    return d


def stats(vals):
    n = len(vals)
    mean = sum(vals) / n
    sd = math.sqrt(sum((v - mean) ** 2 for v in vals) / (n - 1))
    return {"mean": mean, "sd": sd, "ci": 1.96 * sd / math.sqrt(n), "n": n,
            "min": min(vals), "max": max(vals)}


def main():
    data = {}
    for name in ("base10", "p09_10", "p07_10"):
        files = sorted(glob.glob(os.path.join(RUN, "report_%s.1.*__-__REPORT.txt" % name)))
        runs = [parse(f) for f in files]
        runs.sort(key=lambda r: r["file"])
        data[name] = runs
    out = {}
    for name, runs in data.items():
        temps = [r["RT"]["mean"] for r in runs]
        out[name] = {
            "T": stats(temps),
            "util": stats([r["origin"]["util"] for r in runs]),
            "maxq": max(r["queue"]["QO"]["max"] for r in runs),
            "runs": runs,
        }
    with open(os.path.join(RES, "gpss_reports.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    for name in out:
        t = out[name]["T"]
        print(name, "T = %.3f +- %.3f  utilO = %.4f  maxQ = %d  n=%d" % (
            t["mean"], t["ci"], out[name]["util"]["mean"], out[name]["maxq"], t["n"]))


if __name__ == "__main__":
    main()
