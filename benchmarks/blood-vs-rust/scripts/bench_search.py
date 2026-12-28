#!/usr/bin/env python3
import os, sys, json, random, time, subprocess, hashlib, statistics, shutil, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RES = ROOT / "results"
PATTERN = r"ERROR.*timeout=[0-9]{3,4}"
RUNS = 9
WARMUP = 2

TOOLS = {
    "bgrep": str(ROOT / "tools/bin/bgrep"),
    "rg16": str(ROOT / "tools/bin/rg"),
    "rg14": "/usr/bin/rg",
}

ENV = os.environ.copy()
for k in ["RIPGREP_CONFIG_PATH", "BGREP_CONFIG_PATH", "RIPGREP_THREADS", "BGREP_CACHE"]:
    ENV.pop(k, None)
ENV["LC_ALL"] = "C"
ENV["BGREP_NO_CACHE"] = "1"

def line(i, rnd):
    sec = i % 86400
    ts = f"2026-12-27T{sec//3600:02d}:{sec//60%60:02d}:{sec%60:02d}.{i%1000:03d}Z"
    ip = f"10.0.{rnd.randrange(256)}.{rnd.randrange(1,255)}"
    svc = rnd.choice(["api", "auth", "billing", "search", "worker", "gateway"])
    path = rnd.choice(["/api/v1/users", "/api/v1/orders", "/health", "/api/v1/search", "/login", "/static/app.js"])
    method = rnd.choice(["GET", "GET", "GET", "POST", "PUT"])
    ms = rnd.randrange(2, 900)
    kind = i % 100
    if kind == 7:
        return f"{ts} ERROR {svc} {ip} {method} {path} status=504 upstream=db-{rnd.randrange(8)} timeout={rnd.randrange(100,5000)} latency_ms={ms} req={i}\n"
    if kind == 19:
        return f"{ts} ERROR {svc} {ip} {method} {path} status=500 message=connection_reset latency_ms={ms} req={i}\n"
    if kind == 31:
        return f"{ts} WARN {svc} {ip} {method} {path} status=429 timeout={rnd.randrange(100,5000)} latency_ms={ms} req={i}\n"
    if kind == 43:
        return f"{ts} ERROR {svc} {ip} {method} {path} status=504 timeout=50 latency_ms={ms} req={i}\n"
    return f"{ts} INFO {svc} {ip} {method} {path} status=200 bytes={rnd.randrange(100,20000)} latency_ms={ms} req={i}\n"

def generate():
    DATA.mkdir(exist_ok=True)
    rnd = random.Random(20261227)
    block = "".join(line(i, rnd) for i in range(10000)).encode()
    meta = {}
    for name, size in [("log_50mb.log", 50_000_000), ("log_500mb.log", 500_000_000)]:
        p = DATA / name
        with p.open("wb") as f:
            written = 0
            while written + len(block) <= size:
                f.write(block)
                written += len(block)
            for ln in block.splitlines(keepends=True):
                if written + len(ln) > size:
                    break
                f.write(ln)
                written += len(ln)
    p = DATA / "small_1kb.log"
    with p.open("wb") as f:
        written = 0
        for i in [7, 1, 2, 3, 4, 5, 6, 8, 9, 10]:
            ln = line(i, rnd).encode()
            if written + len(ln) <= 1024:
                f.write(ln)
                written += len(ln)
    # Supplementary directory corpora, split on line boundaries.
    for name, dirname in [("log_50mb.log", "dir_50mb"), ("log_500mb.log", "dir_500mb")]:
        d = DATA / dirname
        if d.exists():
            shutil.rmtree(d)
        d.mkdir()
        with (DATA / name).open("rb") as src:
            idx = 0
            carry = b""
            while True:
                chunk = src.read(10_000_000)
                if not chunk:
                    if carry:
                        (d / f"part_{idx:03d}.log").write_bytes(carry)
                    break
                chunk = carry + chunk
                cut = chunk.rfind(b"\n") + 1
                (d / f"part_{idx:03d}.log").write_bytes(chunk[:cut])
                carry = chunk[cut:]
                idx += 1
    for name in ["small_1kb.log", "log_50mb.log", "log_500mb.log"]:
        p = DATA / name
        h = hashlib.sha256()
        n = 0
        with p.open("rb") as f:
            while True:
                c = f.read(8 * 1024 * 1024)
                if not c:
                    break
                h.update(c)
                n += c.count(b"\n")
        meta[name] = {"bytes": p.stat().st_size, "lines": n, "sha256": h.hexdigest()}
    return meta

def command(tool, target, single):
    cmd = [TOOLS[tool], "--no-config", "--color=never", "--no-filename", "--no-line-number"]
    if single:
        cmd += ["-j", "1"]
    cmd += [PATTERN, str(DATA / target)]
    return cmd

def run(cmd):
    t0 = time.perf_counter()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV, cwd=ROOT)
    chunks = []
    while True:
        c = p.stdout.read(1024 * 1024)
        if not c:
            break
        chunks.append(c)
    err = p.stderr.read()
    rc = p.wait()
    elapsed = (time.perf_counter() - t0) * 1000
    p.stdout.close()
    p.stderr.close()
    if rc != 0:
        raise RuntimeError(f"Command failed ({rc}): {cmd}" + err.decode(errors="replace"))
    return elapsed, b"".join(chunks)

def digest(data):
    lines = data.splitlines(keepends=True)
    lines.sort()
    return {"lines": data.count(b"\n"), "sha256_sorted": hashlib.sha256(b"".join(lines)).hexdigest()}

def stats(xs):
    return {"median_ms": statistics.median(xs), "min_ms": min(xs), "max_ms": max(xs),
            "mean_ms": statistics.mean(xs), "runs_ms": xs}

def main():
    RES.mkdir(exist_ok=True)
    print("Generating logs...", flush=True)
    meta = generate()
    tests = [
        ("startup", "small_1kb.log", False),
        ("50mb_1t", "log_50mb.log", True),
        ("50mb_default", "log_50mb.log", False),
        ("500mb_1t", "log_500mb.log", True),
        ("500mb_default", "log_500mb.log", False),
        ("dir_50mb_1t", "dir_50mb", True),
        ("dir_50mb_default", "dir_50mb", False),
        ("dir_500mb_1t", "dir_500mb", True),
        ("dir_500mb_default", "dir_500mb", False),
    ]
    result = {"pattern": PATTERN, "runs": RUNS, "warmup": WARMUP, "data": meta,
              "load_start": os.getloadavg(), "tests": {}}
    for tid, target, single in tests:
        p = DATA / target
        files = sorted(p.iterdir()) if p.is_dir() else [p]
        for f in files:
            with f.open("rb") as fh:
                while fh.read(8 * 1024 * 1024):
                    pass
        parity = {}
        for tool in TOOLS:
            _, data = run(command(tool, target, single))
            parity[tool] = digest(data)
        equal = len({(v["lines"], v["sha256_sorted"]) for v in parity.values()}) == 1
        if not equal:
            raise RuntimeError(f"Parity failure in {tid}: {parity}")
        for _ in range(WARMUP):
            for tool in TOOLS:
                run(command(tool, target, single))
        samples = {t: [] for t in TOOLS}
        names = list(TOOLS)
        for i in range(RUNS):
            order = names[i % len(names):] + names[:i % len(names)]
            if i % 2:
                order = list(reversed(order))
            for tool in order:
                ms, data = run(command(tool, target, single))
                samples[tool].append(ms)
                if data.count(b"\n") != parity[tool]["lines"]:
                    raise RuntimeError(f"Output count changed in {tid}/{tool}")
        for tool in TOOLS:
            _, data = run(command(tool, target, single))
            if digest(data) != parity[tool]:
                raise RuntimeError(f"Final parity failure in {tid}/{tool}")
        entry = {
            "target": target, "threads": "1" if single else "default",
            "commands": {t: command(t, target, single) for t in TOOLS},
            "parity_ok": True, "parity": parity,
            "results": {t: stats(samples[t]) for t in TOOLS},
        }
        result["tests"][tid] = entry
        (RES / "search.json").write_text(json.dumps(result, indent=2))
        print(tid, "matches=", parity["bgrep"]["lines"],
              {t: round(entry["results"][t]["median_ms"], 2) for t in TOOLS}, "parity=OK", flush=True)
    result["load_end"] = os.getloadavg()
    (RES / "search.json").write_text(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
