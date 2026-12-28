#!/usr/bin/env python3
import os, sys, json, time, subprocess, statistics, shutil, re
from pathlib import Path
from gen_code import generate

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
PROJECTS = ROOT / "projects"
CACHES = ROOT / "compiler-cache"
FUNCS = 250
RUNS = 5

BASE = os.environ.copy()
for k in list(BASE):
    if k.startswith("BLOOD_") or k in ("CARGO_INCREMENTAL", "CARGO_TARGET_DIR", "RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "CARGO_BUILD_TARGET"):
        BASE.pop(k, None)
BASE["PATH"] = ":".join([str(ROOT / "tools/bin"), str(Path.home()/".blood/bin"), str(Path.home()/".cargo/bin"), BASE.get("PATH", "")])
BASE["LC_ALL"] = "C.UTF-8"

ARMS = ["blood", "rust", "rust_incremental"]

def paths(arm):
    return PROJECTS / arm / ("blood_app" if arm == "blood" else "rust_app")

def env_for(arm):
    e = BASE.copy()
    if arm == "blood":
        e["BLOOD_CACHE_DIR"] = str(CACHES / "blood")
    else:
        e["CARGO_TARGET_DIR"] = str(CACHES / arm)
        if arm == "rust_incremental":
            e["CARGO_INCREMENTAL"] = "1"
    return e

def cmd_for(arm, action):
    if arm == "blood":
        if action == "check":
            return [str(Path.home()/".blood/bin/blood"), "check"]
        return [str(Path.home()/".blood/bin/blood"), "build", "--release", "-o", str(CACHES / "blood-app")]
    cargo = str(Path.home()/".cargo/bin/cargo")
    if action == "check":
        return [cargo, "check", "--offline"]
    return [cargo, "build", "--release", "--offline"]

def clean(arm):
    p = CACHES / arm
    if p.exists():
        # Blood may leave read-only cache directories.
        for root, dirs, files in os.walk(p):
            try:
                os.chmod(root, 0o700)
            except OSError:
                pass
        shutil.rmtree(p)
    CACHES.mkdir(exist_ok=True)
    if arm == "blood":
        out = CACHES / "blood-app"
        if out.exists():
            out.unlink()
        local = paths(arm) / ".blood"
        if local.exists():
            shutil.rmtree(local)

def edit_file(arm):
    return paths(arm) / "src" / ("m5.blood" if arm == "blood" else "m5.rs")

def set_edit(arm, value):
    p = edit_file(arm)
    lines = p.read_text().splitlines(keepends=True)
    found = 0
    for i, ln in enumerate(lines):
        if "EDIT_MARKER" in ln:
            lines[i] = re.sub(r"= \d+u64", f"= {value}u64", ln)
            found += 1
    assert found == 1
    p.write_text("".join(lines))

LOG = None
def execute(arm, action, label):
    cmd = cmd_for(arm, action)
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=paths(arm), env=env_for(arm), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    ms = (time.perf_counter() - t0) * 1000
    LOG.write(json.dumps({"arm": arm, "action": action, "label": label, "ms": ms,
                          "returncode": p.returncode, "stdout": p.stdout, "stderr": p.stderr}) + "\n")
    LOG.flush()
    if p.returncode:
        raise RuntimeError(f"{arm} {action} failed:\n{p.stdout}\n{p.stderr}")
    return ms

def binary(arm):
    return CACHES / "blood-app" if arm == "blood" else CACHES / arm / "release/app"

def output(arm):
    return subprocess.check_output([str(binary(arm)), "42"], text=True).strip()

def stats(xs):
    return {"median_ms": statistics.median(xs), "min_ms": min(xs), "max_ms": max(xs),
            "mean_ms": statistics.mean(xs), "runs_ms": xs}

def main():
    global LOG
    RES.mkdir(exist_ok=True)
    LOG = (RES / "compile-commands.jsonl").open("w")
    if CACHES.exists():
        for arm in ARMS:
            clean(arm)
    counts = {}
    for arm in ARMS:
        counts[arm] = generate(PROJECTS / arm, FUNCS)
    samples = {
        "cold_check": {a: [] for a in ["blood", "rust"]},
        "warm_check": {a: [] for a in ["blood", "rust"]},
        "cold_release": {a: [] for a in ARMS},
        "warm_release": {a: [] for a in ARMS},
    }
    verification = []
    result = {"functions": 10 * FUNCS, "modules": 10, "line_counts": counts,
              "runs": RUNS, "load_start": os.getloadavg(),
              "commands": {a: {act: cmd_for(a, act) for act in ["check", "build"]} for a in ARMS},
              "verification": verification}

    def save():
        result["results"] = {t: {a: stats(v) for a, v in arms.items() if v} for t, arms in samples.items()}
        (RES / "compile.json").write_text(json.dumps(result, indent=2))

    for i in range(RUNS):
        for phase in ["check", "build"]:
            arms = ["blood", "rust"] if phase == "check" else list(ARMS)
            shift = i % len(arms)
            arms = arms[shift:] + arms[:shift]
            if i % 2:
                arms = list(reversed(arms))
            cold_outputs, warm_outputs = {}, {}
            for arm in arms:
                set_edit(arm, 10001)
                clean(arm)
                cold = execute(arm, phase, f"cold-{i+1}")
                samples["cold_check" if phase == "check" else "cold_release"][arm].append(cold)
                if phase == "build":
                    cold_outputs[arm] = output(arm)
                set_edit(arm, 20002 + i)
                warm = execute(arm, phase, f"warm-{i+1}")
                samples["warm_check" if phase == "check" else "warm_release"][arm].append(warm)
                if phase == "build":
                    warm_outputs[arm] = output(arm)
                print(f"run {i+1}/{RUNS} {phase} {arm}: cold={cold:.1f} ms warm={warm:.1f} ms", flush=True)
                save()
            if phase == "build":
                ok = (len(set(cold_outputs.values())) == 1 and len(set(warm_outputs.values())) == 1
                      and cold_outputs["blood"] != warm_outputs["blood"])
                verification.append({"run": i+1, "cold_outputs": cold_outputs, "edited_outputs": warm_outputs, "ok": ok})
                save()
                if not ok:
                    raise RuntimeError(f"Compiled output mismatch: {verification[-1]}")
            else:
                # Verify that the edited source is accepted and produces the expected program.
                # This verification build is outside the timed measurements.
                outs = {}
                for arm in arms:
                    execute(arm, "build", f"verify-check-{i+1}")
                    outs[arm] = output(arm)
                ok = len(set(outs.values())) == 1
                verification.append({"run": i+1, "check_edited_outputs": outs, "ok": ok})
                save()
                if not ok:
                    raise RuntimeError(f"Check output mismatch: {verification[-1]}")
    result["load_end"] = os.getloadavg()
    for arm in ARMS:
        set_edit(arm, 10001)
    save()
    LOG.close()

if __name__ == "__main__":
    main()
