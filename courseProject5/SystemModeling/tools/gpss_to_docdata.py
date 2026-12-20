"""Преобразование отчётов GPSS World в JSON для записки.

GPSS-прогоны лежат в gpss_run/report_*.txt.
  reports  -> results/gpss_sens.json (серии по 10 прогонов);
  c1_report -> results/gpss_base.json (базовый прогон).
"""

import glob
import json
import math
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(BASE, "gpss_run")
RES = os.path.join(BASE, "results")

sys.path.insert(0, os.path.join(BASE, "tools"))
from parse_gpss_reports import parse  # noqa: E402


def parse_hist(text, name, width, classes):
    lines = text.splitlines()
    start = None
    for i, ln in enumerate(lines):
        if re.match(r"\s*%s\s+[\d.]+\s+[\d.]+\s" % name, ln):
            start = i + 1
            break
    hist = [0] * classes
    if start is None:
        return hist
    for ln in lines[start:]:
        m = re.match(r"\s*(?:_|[\d.]+)\s*-\s*([\d.]+)\s+(\d+)\s+([\d.]+)", ln)
        if not m:
            break
        upper = float(m.group(1))
        freq = int(m.group(2))
        idx = int(round(upper / width)) - 1
        idx = max(0, min(classes - 1, idx))
        hist[idx] += freq
    return hist


def read_text(path):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def build_base(path):
    text = read_text(path)
    d = parse(path)
    rt_hist = parse_hist(text, "RT", 5.0, 30)
    wqo_hist = parse_hist(text, "WQO", 2.0, 30)
    e = d["edge"]
    q = d["queue"]
    return {
        "mean_ms": d["RT"]["mean"],
        "sd_ms": d["RT"]["sd"],
        "end_time_ms": d.get("end_time", 0.0),
        "entries": 100000,
        "origin_entries": d["origin"]["entries"],
        "origin_util": d["origin"]["util"],
        "origin_ave_time": d["origin"]["ave_time"],
        "origin_queue": {
            "max": q["QO"]["max"], "entries": q["QO"]["entry"],
            "entry0": q["QO"]["entry0"], "ave_cont": q["QO"]["ave_cont"],
            "ave_time": q["QO"]["ave_time"],
        },
        "edge": [
            {"entries": x["entries"], "util": x["util"], "ave_time": x["ave_time"],
             "q_max": q["QE%d" % (i + 1)]["max"], "q_ave_cont": q["QE%d" % (i + 1)]["ave_cont"],
             "q_ave_time": q["QE%d" % (i + 1)]["ave_time"],
             "q_entry0": q["QE%d" % (i + 1)]["entry0"]}
            for i, x in enumerate(e)
        ],
        "rt_hist": rt_hist,
        "wqo_hist": wqo_hist,
        "mean_wait_origin": d["WQO"]["mean"],
        "sd_wait_origin": d["WQO"]["sd"],
    }


def main():
    with open(os.path.join(RES, "gpss_reports.json"), encoding="utf-8") as f:
        rep = json.load(f)

    sens = {}
    for key, name in (("0.7", "p07_10"), ("0.8", "base10"), ("0.9", "p09_10")):
        t = rep[name]["T"]
        sens[key] = {
            "mean": t["mean"], "sd": t["sd"], "ci": t["ci"], "n": t["n"],
            "util": rep[name]["util"]["mean"], "maxq": rep[name]["maxq"],
            "runs": [round(r["RT"]["mean"], 3) for r in rep[name]["runs"]],
        }
        print(key, "T=%.3f ci=%.3f util=%.4f" % (t["mean"], t["ci"], sens[key]["util"]))
    with open(os.path.join(RES, "gpss_sens.json"), "w", encoding="utf-8") as f:
        json.dump(sens, f, ensure_ascii=False, indent=1)

    c1 = os.path.join(RUN, "c1_report.txt")
    if os.path.exists(c1):
        base = build_base(c1)
        with open(os.path.join(RES, "gpss_base.json"), "w", encoding="utf-8") as f:
            json.dump(base, f, ensure_ascii=False, indent=1)
        print("base:", round(base["mean_ms"], 3), "util",
              round(base["origin_util"], 4), "QOmax", base["origin_queue"]["max"],
              "histRT0-2", base["rt_hist"][:2])


if __name__ == "__main__":
    main()
