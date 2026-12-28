#!/usr/bin/env python3
"""Print the saved benchmark summary as a plain-text table."""
import json
from pathlib import Path

d = json.loads((Path(__file__).resolve().parents[1] / "results" / "summary.json").read_text())
print(f"{'command':<13}{'raw':>7}{'rtk':>7}{'reduction':>12}{'raw ms':>11}{'rtk ms':>11}{'delta ms':>11}")
for c in d["commands"].values():
    a, b = c["raw"], c["rtk"]
    name = a["command"].split(" -p")[0]
    print(f"{name:<13}{a['canonical']['o200k_base']:>7}{b['canonical']['o200k_base']:>7}"
          f"{-c['reduction_percent']['o200k_base']:>11.2f}%"
          f"{a['median_ms']:>11.2f}{b['median_ms']:>11.2f}{c['median_latency_overhead_ms']:>+11.2f}")
t = d["totals"]["o200k_base"]
print(f"{'TOTAL':<13}{t['raw']:>7}{t['rtk']:>7}{-t['reduction_percent']:>11.2f}%")
