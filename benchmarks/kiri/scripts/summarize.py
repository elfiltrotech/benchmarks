import json, statistics, hashlib, subprocess
from pathlib import Path
B=Path(__file__).resolve().parents[1]
r=json.loads((B/"results/benchmark-raw.json").read_text())
d=json.loads((B/"results/diagnostics.json").read_text()) if (B/"results/diagnostics.json").exists() else {}

def st(a):
 return {"n":len(a),"median":round(statistics.median(a),3),"mean":round(statistics.mean(a),3),"min":round(min(a),3),"max":round(max(a),3),"stdev":round(statistics.stdev(a),3) if len(a)>1 else 0}

def git(*args):
 return subprocess.check_output(["git","-C",str(B/"src/kiri"),*args],text=True).strip()

def sha(p):
 return hashlib.sha256((B/p).read_bytes()).hexdigest()

cold={}
for kind in ["api","cli"]:
 rows=[x for x in r["cold"] if x["kind"]==kind]
 cold[kind]={
  "daemon_ready_ms":st([x["daemon_ready_ms"] for x in rows]),
  "first_container_ms":st([x["first_container"].get("total_ms",x["first_container"].get("ms")) for x in rows]),
  "daemon_plus_first_container_ms":st([x["total_ms"] for x in rows])}
warm={}
for k,v in r["warm"].items():
 key="start_ms" if k=="api_precreated_start" else ("ms" if k.startswith("cli") else "total_ms")
 warm[k]=st([x[key] for x in v])
 if k.startswith("api_") and k!="api_precreated_start":
  warm[k]["phases_median_ms"]={p:round(statistics.median(x[p] for x in v),3) for p in ["create_ms","start_ms","wait_ms","delete_ms"]}
if d:
 for k in ["host_network","bridge_repeat"]:
  warm["diagnostic_"+k]=st([x["total_ms"] for x in d[k][1:]])

mem={}
for label,v in r["memory"].items():
 if "summary" not in v: continue
 mem[label]={name:{k:round(x["median"]/1024,3) for k,x in vals.items()} for name,vals in v["summary"].items()}
if d.get("idle_after_sleep"):
 s=d["idle_after_sleep"]
 mem["idle_after_sleep"]={}
 for name in sorted(set(p["Name"] for sample in s for p in sample)):
  mem["idle_after_sleep"][name]={k:round(statistics.median(sum(p.get(k,0) for p in sample if p["Name"]==name) for sample in s)/1024,3) for k in ["VmRSS_kb","smaps_Pss_kb"]}

up=json.loads((B/"src/kiri/bench/results.json").read_text())
S={
 "project":{"repository":"https://github.com/libracoder/kiri","version":"0.3.4","tag":"v0.3.4","commit":git("rev-parse","HEAD"),"main_commit_initially_inspected":"7b1099cef4a1f73d55e0671c62ed2ec5eaa99091","language":"Rust","license":"Apache-2.0","artifact":"kiri-lite_0.3.4_amd64.deb","artifact_sha256":sha("artifacts/kiri-lite_0.3.4_amd64.deb"),"artifact_checksum_verified":True},
 "linux_compatible":True,
 "architecture":{"linux":"Native host kernel; kiri-init uses clone3, namespaces, cgroups v2, overlayfs, pivot_root and seccomp. No VM, KVM, runc or dockerd required. Root required.","macos":"One Linux VM using Apple Virtualization.framework by default in 0.3.4.","windows":"WSL 2."},
 "image":r.get("image"),
 "definitions":r["definitions"],
 "cold":cold,"warm":warm,
 "memory_mib":mem,
 "memory_note":"1 MiB = 1024 KiB. idle_after_workload_70s straddled the 60-second idle transition; use idle_after_sleep for the stable post-sleep state.",
 "functional":{k:v for k,v in r["functional"].items() if k!="build_cli_help"},
 "diagnostics":{k:v for k,v in d.items() if k not in ["host_network","bridge_repeat","transcript","idle_after_sleep"]},
 "upstream_macos":{"source":"src/kiri/bench/results.json","updated":up["updated"],"machine":up["machine"],"lifecycle":up["lifecycle"]["rows"],"api_ratio_docker_desktop_to_kiri":round(213.4/2.55,2),"cli_ratio_docker_desktop_to_kiri":round(243.3/14.15,2)},
 "upstream_linux":{"source":"src/kiri/bench/ubuntu-2026-10-26.md","environment":"Ubuntu 24.04 under WSL 2","kiri_cli_ms":188,"docker_engine_cli_ms":697},
 "local_comparison":"Docker Desktop was not available; no local Docker comparison was performed. Only the Docker CLI 29.10.2 was used to drive Kiri.",
 "cleanup":{"remaining_processes_after_benchmark":r.get("remaining_processes"),"remaining_processes_after_diagnostics":d.get("remaining_processes")},
 "interruption":r.get("interruption")
}
(B/"results/summary.json").write_text(json.dumps(S,indent=2,ensure_ascii=False)+"\n")
print(json.dumps({k:S[k] for k in ["cold","warm","memory_mib","cleanup"]},indent=2))
