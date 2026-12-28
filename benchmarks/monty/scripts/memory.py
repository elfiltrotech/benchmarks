#!/usr/bin/env python3
"""Peak RSS via GNU /usr/bin/time -v, plus /proc snapshots of host and workers."""
import json, os, re, statistics, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MONTY = str(Path(sys.executable).parent / "monty")
PYTHON = "/usr/bin/python3"
RAW = ROOT / "results" / "time-v"

def proc_mem(pid):
    d = {}
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith(("VmRSS:", "VmHWM:", "Name:")):
                k, v = line.split(":", 1)
                d[k] = v.strip() if k == "Name" else int(v.split()[0])
        for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
            if line.startswith(("Pss:", "Rss:")):
                k, v = line.split(":", 1)
                d["smaps_" + k] = int(v.split()[0])
    except FileNotFoundError:
        pass
    return d

def children():
    out = []
    me = os.getpid()
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                st = (p/"stat").read_text()
                if int(st[st.rfind(")")+2:].split()[1]) == me:
                    out.append(int(p.name))
            except OSError:
                pass
    return out

def host(mode, workload):
    from pydantic_monty import Monty, CollectString
    code = (ROOT/"workloads"/f"{workload}.py").read_text()
    snapshots = []
    def snap(label):
        h = proc_mem(os.getpid())
        ws = [proc_mem(p) for p in children()]
        snapshots.append({
            "stage": label,
            "host": h,
            "workers": ws,
            "combined_rss_kib": h.get("VmRSS",0) + sum(w.get("VmRSS",0) for w in ws),
            "combined_pss_kib": h.get("smaps_Pss",0) + sum(w.get("smaps_Pss",0) for w in ws),
        })
    snap("after_import")
    with Monty(binary_path=MONTY) as pool:
        with pool.checkout() as s:
            for _ in range(1 if mode == "single" else 30):
                c = CollectString()
                s.feed_run(code, print_callback=c)
            snap("after_execution")
    print(json.dumps({"stdout": c.output, "snapshots": snapshots}))

def measure(label, args, expected):
    RAW.mkdir(parents=True, exist_ok=True)
    report = RAW / f"{label}.txt"
    env = dict(os.environ, LC_ALL="C")
    p = subprocess.run(["/usr/bin/time", "-v", "-o", str(report), *args],
                       text=True, capture_output=True, env=env, timeout=20)
    if p.returncode:
        raise RuntimeError((label, p.returncode, p.stdout, p.stderr))
    txt = report.read_text()
    m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", txt)
    if not m:
        raise RuntimeError(txt)
    result = {"gnu_time_max_rss_kib": int(m.group(1)), "raw_file": str(report.relative_to(ROOT))}
    if "scripts/memory.py" in args:
        h = json.loads(p.stdout)
        got = h["stdout"]
        result["snapshots"] = h["snapshots"]
    else:
        got = p.stdout
    if got != expected:
        raise AssertionError((label, got, expected))
    return result

def main():
    reps = 5
    data = {"repetitions": reps, "workloads": {}}
    for path in sorted((ROOT/"workloads").glob("*.py")):
        name = path.stem
        code = path.read_text()
        expected = subprocess.check_output([PYTHON, "-c", code], text=True)
        modes = {
            "monty_cli": [MONTY, "-c", code],
            "python3_subprocess": [PYTHON, "-c", code],
            "monty_bindings_single": [sys.executable, "scripts/memory.py", "--host", "single", name],
            "monty_bindings_30_runs": [sys.executable, "scripts/memory.py", "--host", "repeat", name],
        }
        entry = {}
        for mode, args in modes.items():
            runs = [measure(f"{name}-{mode}-{i+1}", args, expected) for i in range(reps)]
            vals = [r["gnu_time_max_rss_kib"] for r in runs]
            entry[mode] = {
                "median_max_rss_kib": statistics.median(vals),
                "min_max_rss_kib": min(vals),
                "max_max_rss_kib": max(vals),
                "runs": runs,
            }
            if "snapshots" in runs[0]:
                snaps = [r["snapshots"][-1] for r in runs]
                entry[mode]["median_combined_rss_kib"] = statistics.median(x["combined_rss_kib"] for x in snaps)
                entry[mode]["median_combined_pss_kib"] = statistics.median(x["combined_pss_kib"] for x in snaps)
                entry[mode]["median_host_rss_kib"] = statistics.median(x["host"]["VmRSS"] for x in snaps)
                entry[mode]["median_workers_rss_kib"] = statistics.median(sum(w.get("VmRSS",0) for w in x["workers"]) for x in snaps)
            print(name, mode, entry[mode]["median_max_rss_kib"],
                  entry[mode].get("median_combined_rss_kib",""), flush=True)
        data["workloads"][name] = entry
    (ROOT/"results"/"memory.json").write_text(json.dumps(data, indent=2)+"\n")

if __name__ == "__main__":
    if len(sys.argv)>1 and sys.argv[1] == "--host":
        host(sys.argv[2], sys.argv[3])
    else:
        main()
