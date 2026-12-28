#!/usr/bin/env python3
"""Benchmark Monty and CPython on identical short Python programs."""
import json, os, platform, random, shutil, statistics, subprocess, sys, time
from pathlib import Path

t_import = time.perf_counter_ns()
from pydantic_monty import Monty, CollectString
IMPORT_MS = (time.perf_counter_ns() - t_import) / 1e6

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(sys.executable).parent
MONTY = str(BIN / "monty")
PYTHON = "/usr/bin/python3"
RUNS = int(os.environ.get("BENCH_RUNS", "30"))
WARMUP = 3

def stats(xs):
    s = sorted(xs)
    return {
        "n": len(xs),
        "median_ms": statistics.median(xs),
        "min_ms": s[0],
        "max_ms": s[-1],
        "mean_ms": statistics.mean(xs),
        "p95_ms": s[min(len(s)-1, int(round(0.95*(len(s)-1))))],
        "samples_ms": xs,
    }

def subprocess_run(exe, code, expected):
    p = subprocess.run([exe, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
    if p.returncode:
        raise RuntimeError(p.stderr.decode())
    got = p.stdout.decode()
    if got != expected:
        raise AssertionError((exe, got, expected))

def feed(session, code, expected):
    c = CollectString()
    session.feed_run(code, print_callback=c)
    if c.output != expected:
        raise AssertionError((c.output, expected))

def timed(fn):
    t = time.perf_counter_ns()
    fn()
    return (time.perf_counter_ns() - t) / 1e6

def main():
    load_before = os.getloadavg()
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    results = {}
    with Monty(binary_path=MONTY) as pool:
        for path in sorted((ROOT / "workloads").glob("*.py")):
            name = path.stem
            code = path.read_text()
            expected = subprocess.check_output([PYTHON, "-c", code]).decode()

            def fresh_session():
                with pool.checkout() as s:
                    feed(s, code, expected)

            def new_pool():
                with Monty(binary_path=MONTY) as p:
                    with p.checkout() as s:
                        feed(s, code, expected)

            with pool.checkout() as persistent:
                modes = {
                    "monty_warm_same_session": lambda: feed(persistent, code, expected),
                    "monty_warm_fresh_session": fresh_session,
                    "monty_new_pool": new_pool,
                    "monty_cli": lambda: subprocess_run(MONTY, code, expected),
                    "python3_subprocess": lambda: subprocess_run(PYTHON, code, expected),
                    "python3_venv_subprocess": lambda: subprocess_run(sys.executable, code, expected),
                }
                for _ in range(WARMUP):
                    for fn in modes.values():
                        fn()
                samples = {m: [] for m in modes}
                rng = random.Random(20261228)
                order = list(modes)
                for _ in range(RUNS):
                    rng.shuffle(order)
                    for m in order:
                        samples[m].append(timed(modes[m]))

            results[name] = {
                "lines": len(code.splitlines()),
                "expected_stdout": expected,
                "modes": {m: stats(v) for m, v in samples.items()},
            }
            print(name, {m: round(v["median_ms"], 4) for m, v in results[name]["modes"].items()}, flush=True)

        # Minimal 1 + 1 comparison, matching the official "new sandbox" definition.
        def minimal():
            with pool.checkout() as s:
                assert s.feed_run("1 + 1") == 2
        for _ in range(WARMUP):
            minimal()
        minimal_back_to_back = [timed(minimal) for _ in range(RUNS)]
        # A smaller idle test: each checkout follows one second of idle time.
        idle_n = int(os.environ.get("BENCH_IDLE_RUNS", "20"))
        idle = []
        for _ in range(idle_n):
            time.sleep(1)
            idle.append(timed(minimal))

    # Fresh host Python processes: include host interpreter startup and import.
    host_code = (
        "from pydantic_monty import Monty, CollectString\n"
        "import sys\n"
        "with Monty(binary_path=sys.argv[1]) as p:\n"
        "  with p.checkout() as s:\n"
        "    c=CollectString()\n"
        "    s.feed_run(sys.argv[2], print_callback=c)\n"
        "    sys.stdout.write(c.output)\n"
    )
    cold_host = {}
    for path in sorted((ROOT / "workloads").glob("*.py")):
        code = path.read_text()
        expected = results[path.stem]["expected_stdout"]
        def run_host():
            p = subprocess.run([sys.executable, "-c", host_code, MONTY, code],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
            if p.returncode or p.stdout.decode() != expected:
                raise RuntimeError((p.returncode, p.stdout, p.stderr))
        run_host()
        cold_host[path.stem] = stats([timed(run_host) for _ in range(RUNS)])
        results[path.stem]["modes"]["monty_fresh_python_host"] = cold_host[path.stem]
        print(path.stem, "fresh host", round(cold_host[path.stem]["median_ms"], 4), flush=True)

    data = {
        "started_at": started,
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "runs": RUNS,
        "warmup": WARMUP,
        "load_average_before": load_before,
        "load_average_after": os.getloadavg(),
        "initial_import_ms": IMPORT_MS,
        "workloads": results,
        "minimal_1_plus_1": {
            "warm_fresh_session_back_to_back": stats(minimal_back_to_back),
            "warm_fresh_session_after_1s_idle": stats(idle),
        },
        "containers": {
            c: shutil.which(c) for c in ["docker", "podman", "nerdctl", "ctr", "runc"]
        },
    }
    (ROOT / "results" / "timings.json").write_text(json.dumps(data, indent=2) + "\n")
    print("minimal", round(statistics.median(minimal_back_to_back),4),
          "idle", round(statistics.median(idle),4) if idle else None)

if __name__ == "__main__":
    main()
