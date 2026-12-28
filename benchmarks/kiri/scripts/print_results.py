import json
from pathlib import Path
s=json.loads((Path(__file__).resolve().parents[1]/"results/summary.json").read_text())
w=s["warm"]; m=s["memory_mib"]
for label,key in [("API bridge","api_bridge"),("API none","api_none"),("CLI bridge","cli_bridge"),("CLI none","cli_none")]:
 print(f"{label:<12} {w[key]['median']:7.3f} ms   n={w[key]['n']}")
a=m["idle_after_sleep"]["kiri"]
print(f"Idle daemon  RSS {a['VmRSS_kb']:.3f} MiB   PSS {a['smaps_Pss_kb']:.3f} MiB")
