#!/usr/bin/env python3
import subprocess, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
commands=[
 "binaries/sculta --version",
 "stat -c '%n  %s bytes' binaries/sculta binaries/sculta-mcp",
 """/usr/bin/time -f 'RAM pico: %M KiB' binaries/sculta eval --strict -o artifacts/flange.stl artifacts/flange.sculta""",
 """python3 -c 'import json; d=json.load(open("results/summary.json")); [print("%-22s %8.2f ms  %7.2f MiB" % (k, d["measurements"][k]["time_ms"]["median"], d["measurements"][k]["rss_kib"]["median"]/1024)) for k in ("sculta_glb","blender_glb_manifold","sculta_flange72_glb")]'""",
 "sha256sum artifacts/flange.stl",
]
# Use a short reusable script so the terminal command remains readable.
commands[3]="python3 scripts/show_results.py"
records=[]
for c in commands:
 p=subprocess.run(["bash","-c",c],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 if p.returncode: raise RuntimeError(c+"\n"+p.stdout)
 records.append({"command":c,"output":p.stdout,"exit_code":p.returncode})
(ROOT/"results/terminal-transcript.json").write_text(json.dumps(records,indent=2,ensure_ascii=False))
txt="".join("box:/workspace/backlog-bench/sculta$ "+r["command"]+"\n"+r["output"] for r in records)
(ROOT/"results/terminal-transcript.txt").write_text(txt)
print(txt)
