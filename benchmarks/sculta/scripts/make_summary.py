#!/usr/bin/env python3
import json, math, subprocess, os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import verify, sha
ROOT=Path(__file__).resolve().parents[1]

def meta(p):
 p=Path(p); n=p.stat().st_size
 return {"bytes":n,"MB":round(n/1e6,6),"MiB":round(n/1048576,6),"sha256":sha(p)}

b=json.loads((ROOT/"results/benchmark.json").read_text())
B=Path(os.environ.get("BLENDER_BIN","/tmp/sculta-blender/blender-5.3.0-linux-x64/blender"))
artifacts=json.loads((ROOT/"results/artifacts.json").read_text())
blender={}
if B.exists():
 blender={"version":"5.3.0","build_hash":"02f0899d78e3","license":"GPL-2.0-or-later (Blender copyright notice)",
 "source":"https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz",
 "archive_bytes":406944100,"archive_sha256":"dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05",
 "executable":meta(B),"distribution_apparent_bytes":int(subprocess.check_output(["du","-sb",str(B.parent)]).decode().split()[0])}

summary={
 "sculta":{"repository":"https://github.com/wrong-nebula/sculta","version":"0.5.1","tag":"v0.5.1",
 "commit":subprocess.check_output(["git","-C",str(ROOT/"repo"),"rev-parse","HEAD"]).decode().strip(),
 "license":"GPL-3.0-or-later","platform":"linux-x86_64-musl",
 "binaries":{p.name:meta(p) for p in sorted((ROOT/"binaries").iterdir())},
 "release_archive":meta(ROOT/"downloads/sculta-linux-x86_64-musl.tar.gz"),
 "cli_plus_mcp_bytes":sum((ROOT/"binaries"/n).stat().st_size for n in ["sculta","sculta-mcp"])},
 "blender":blender,
 "model":{"description":"Placa de 4 x 2 x 0,4 m con un agujero central de radio 0,5 m y cuatro agujeros de radio 0,25 m; cilindros de 32 segmentos.",
 "analytic_volume_m3":4*2*.4-.4*math.pi*(.5**2+4*.25**2)},
 "artifacts":artifacts,
 "started_at":b["started_at"],"finished_at":b["finished_at"],
 "methodology":b["methodology"],
 "measurements":{k:{x:v[x] for x in ["time_ms","rss_kib","internal_time_ms","deterministic_output"] if x in v} for k,v in b["cases"].items()},
 "mcp":b["mcp"],"blender_persistent":b.get("blender_persistent"),
 "blender_import_sculta_glb":b.get("blender_import_sculta_glb"),
 "comparison":b.get("comparison"),
 "load_average_start":b["load_average_start"],"load_average_end":b["load_average_end"],
 "upstream_claims":{"github_description_size":"1.2 MB","viral_size":"~1.2–5 MB","viral_speedup":"77–89×",
 "upstream_blender_size":"953 MB (macOS application bundle)","v0.5.1_readme_native_size":"~5.7–7.2 MB"},
 "raw_results":"results/benchmark.json"
}
(ROOT/"results/summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
print("summary written")
