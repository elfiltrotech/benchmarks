#!/usr/bin/env python3
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
s=json.loads((ROOT/"results/summary.json").read_text())
print("Monty",s["version"],"| mediana de",s["timing"]["runs"],"ejecuciones | ms")
print(f"{'MODO':<34}{'FIBONACCI':>11}{'JSON':>11}{'TEXTO':>11}")
rows=[
 ("monty_warm_same_session","Monty caliente / misma sesion"),
 ("monty_warm_fresh_session","Monty caliente / sesion nueva"),
 ("monty_cli","Monty CLI / proceso nuevo"),
 ("python3_subprocess","Python 3.13.5 / proceso nuevo"),
]
for k,label in rows:
 vals=[s["timing"]["workloads"][w]["modes"][k]["median_ms"] for w in ["fibonacci","json_lists","strings"]]
 print(f"{label:<34}"+"".join(f"{v:>11.3f}" for v in vals))
