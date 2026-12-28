#!/usr/bin/env python3
"""Benign default-isolation and library compatibility checks for Monty."""
import json, os, socket, subprocess, sys, tempfile, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MONTY = str(Path(sys.executable).parent / "monty")
LIMITS = {"max_memory": 16 * 1024 * 1024, "max_feed_duration_secs": 0.5, "max_recursion_depth": 100}

def child():
    from pydantic_monty import Monty, CollectString
    req = json.load(sys.stdin)
    c = CollectString()
    result = {}
    t = time.perf_counter()
    try:
        with Monty(binary_path=MONTY) as pool:
            with pool.checkout(limits=req.get("limits")) as s:
                value = s.feed_run(req["code"], print_callback=c)
                result = {"ok": True, "value": repr(value), "stdout": c.output}
    except BaseException as e:
        msg = str(e)
        if hasattr(e, "display"):
            try:
                msg = e.display(format="type-msg")
            except Exception:
                pass
        result = {"ok": False, "error_type": type(e).__name__, "error": msg, "stdout": c.output}
    result["elapsed_ms"] = (time.perf_counter() - t) * 1000
    print(json.dumps(result))

def descendants(pid):
    parents = {}
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                stat = (p/"stat").read_text()
                ppid = int(stat[stat.rfind(")")+2:].split()[1])
                parents[int(p.name)] = ppid
            except (OSError, ValueError, IndexError):
                pass
    found = []
    todo = [pid]
    while todo:
        cur = todo.pop()
        for child_pid, parent in parents.items():
            if parent == cur and child_pid not in found:
                found.append(child_pid)
                todo.append(child_pid)
    return found

def supervised(args, input=None):
    p = subprocess.Popen(args, text=True, stdin=subprocess.PIPE if input is not None else None,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        out, err = p.communicate(input=input, timeout=8)
        return subprocess.CompletedProcess(args, p.returncode, out, err)
    except subprocess.TimeoutExpired:
        children = descendants(p.pid)
        p.kill()
        for c in children:
            try:
                os.kill(c, 9)
            except ProcessLookupError:
                pass
        p.communicate()
        raise

def run_binding(code, limits=LIMITS):
    try:
        p = supervised([sys.executable, __file__, "--child"],
                           input=json.dumps({"code": code, "limits": limits}))
        if p.returncode:
            return {"ok": False, "error": p.stderr, "exit_code": p.returncode}
        return json.loads(p.stdout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "outer_timeout": True, "error": "Outer supervisor timeout (8 s)"}

def run_cli(code, extra=None, limits=True):
    args = [MONTY]
    if limits:
        args += ["--max-memory", str(16*1024*1024), "--max-feed-duration", "0.5", "--max-recursion-depth", "100"]
    args += extra or []
    args += ["-c", code]
    t = time.perf_counter()
    try:
        p = supervised(args)
        return {"ok": p.returncode == 0, "exit_code": p.returncode,
                "stdout": p.stdout, "stderr": p.stderr,
                "elapsed_ms": (time.perf_counter()-t)*1000}
    except subprocess.TimeoutExpired:
        return {"ok": False, "outer_timeout": True, "error": "Outer supervisor timeout (8 s)",
                "elapsed_ms": (time.perf_counter()-t)*1000}

def main():
    os.environ["MONTY_BENCH_CANARY"] = "host-only-test-value"
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    server.listen(20)
    server.settimeout(0.1)
    port = server.getsockname()[1]
    connections = []
    stop = threading.Event()

    def listen():
        while not stop.is_set():
            try:
                conn, addr = server.accept()
                connections.append(str(addr))
                conn.close()
            except socket.timeout:
                pass
            except OSError:
                break
    th = threading.Thread(target=listen, daemon=True)
    th.start()

    with tempfile.TemporaryDirectory(prefix="monty-bench-") as tmp:
        tmp = Path(tmp)
        marker = tmp / "marker.txt"
        mounted = tmp / "mounted"
        mounted.mkdir()
        (mounted / "hello.txt").write_text("allowed mount")

        isolation = {
            "open_read": "f = open('/etc/passwd')\nprint(len(f.read()))",
            "pathlib_read": "from pathlib import Path\nprint(len(Path('/etc/passwd').read_text()))",
            "os_listdir": "import os\nprint(len(os.listdir('/etc')))",
            "pathlib_listdir": "from pathlib import Path\nprint(len(list(Path('/etc').iterdir())))",
            "write_file": f"f = open({str(marker)!r}, 'w')\nf.write('test')\nf.close()",
            "socket": f"import socket\ns = socket.socket()\ns.connect(('127.0.0.1', {port}))\nprint('connected')",
            "urllib_request": f"import urllib.request\nprint(urllib.request.urlopen('http://127.0.0.1:{port}', timeout=1).status)",
            "http_client": f"import http.client\nc = http.client.HTTPConnection('127.0.0.1', {port}, timeout=1)\nc.request('GET', '/')\nprint(c.getresponse().status)",
            "subprocess": f"import subprocess\nsubprocess.run(['/usr/bin/touch', {str(marker)!r}])",
            "os_system": f"import os\nprint(os.system('/usr/bin/touch {marker}'))",
            "environment": "import os\nprint(os.getenv('MONTY_BENCH_CANARY'))",
            "environment_mapping": "import os\nprint(os.environ['MONTY_BENCH_CANARY'])",
            "infinite_loop": "while True:\n    pass",
            "memory_single_allocation": "x = [0] * 100_000_000\nprint(len(x))",
            "memory_incremental": "x = []\nwhile True:\n    x.append('a' * 100000)",
            "recursion": "def f(n):\n    return f(n + 1)\nf(0)",
            "clock": "import time\nprint(type(time.time()).__name__)",
        }
        iso = {}
        for name, code in isolation.items():
            iso[name] = {"code": code, "bindings": run_binding(code), "cli": run_cli(code)}
            print("ISO", name, json.dumps(iso[name]), flush=True)

        defaults = {}
        for name in ["infinite_loop"]:
            code = isolation[name]
            defaults[name] = {
                "code": code,
                "note": "No Monty time or memory limits configured; outer supervisor stops the test after 8 seconds.",
                "bindings": run_binding(code, limits=None),
                "cli": run_cli(code, limits=False),
            }
            print("DEFAULT", name, json.dumps(defaults[name]), flush=True)

        mount_checks = {}
        for name, code in {
            "mounted_read": "from pathlib import Path\nprint(Path('/data/hello.txt').read_text())",
            "mounted_write_readonly": "from pathlib import Path\nPath('/data/new.txt').write_text('test')",
            "mounted_unrelated_file": "from pathlib import Path\nprint(len(Path('/etc/passwd').read_text()))",
        }.items():
            mount_checks[name] = {"code": code, "cli": run_cli(code, ["--mount", f"{mounted}::/data::ro"])}
            print("MOUNT", name, json.dumps(mount_checks[name]), flush=True)

        modules = {
            "json": ('import json', 'json.loads(json.dumps({"a": [1, 2]}))'),
            "math": ('import math', '[math.sqrt(81), math.factorial(5)]'),
            "re": ('import re', 're.findall(r"[0-9]+", "a12 b34")'),
            "datetime": ('import datetime', 'str(datetime.date(2026, 12, 28) + datetime.timedelta(days=1))'),
            "collections": ('import collections', 'dict(collections.Counter(["a", "b", "a"]))'),
            "itertools": ('import itertools', 'list(itertools.chain([1, 2], [3]))'),
            "typing": ('import typing', 'str(typing.List[int])'),
            "os": ('import os', 'os.getcwd()'),
            "sys": ('import sys', 'sys.version'),
            "pathlib": ('import pathlib', 'str(pathlib.Path("/a") / "b")'),
            "sqlite3": ('import sqlite3', 'sqlite3.connect(":memory:").execute("select 1").fetchall()'),
            "urllib": ('import urllib', 'urllib.__name__'),
            "requests": ('import requests', 'requests.__name__'),
            "numpy": ('import numpy', 'numpy.array([1, 2, 3]).sum().item()'),
            "pydantic": ('import pydantic', 'pydantic.__name__'),
        }
        extra_ops = {
            "typing_annotation": "from typing import List\ndef f(x: List[int]) -> int:\n    return sum(x)\nprint(f([1, 2, 3]))",
            "pathlib_pure": "import pathlib\nprint(pathlib.PurePosixPath('/a'))",
            "pathlib_path": "from pathlib import Path\nprint(str(Path('/a') / 'b'))",
            "os_path": "import os\nprint(os.path.join('/a', 'b'))",
            "collections_deque": "from collections import deque\nd = deque([1, 2])\nd.appendleft(0)\nprint(list(d))",
            "itertools_product": "import itertools\nprint(list(itertools.product([1, 2], ['a'])))",
            "urllib_parse": "import urllib.parse\nprint(urllib.parse.quote('a b'))",
            "pydantic_basemodel": "from pydantic import BaseModel\nclass User(BaseModel):\n    name: str\nprint(User(name='Ana').name)",
        }

        deps = os.environ.get("MONTY_BENCH_DEPS", "/tmp/monty-thirdparty")
        def cpython(code):
            env = dict(os.environ)
            env["PYTHONPATH"] = deps
            p = subprocess.run([sys.executable, "-c", code], text=True, capture_output=True, timeout=10, env=env)
            return {"ok": p.returncode == 0, "stdout": p.stdout, "stderr": p.stderr}

        libs = {}
        for name, (imp, expr) in modules.items():
            import_code = imp + "\nprint('imported')"
            op_code = imp + "\nprint(" + expr + ")"
            libs[name] = {
                "import_code": import_code,
                "operation_code": op_code,
                "import": run_binding(import_code),
                "operation": run_binding(op_code),
                "cli_import": run_cli(import_code),
                "cli_operation": run_cli(op_code),
                "cpython_import": cpython(import_code),
                "cpython_operation": cpython(op_code),
            }
            print("LIB", name, "import=", libs[name]["import"], "op=", libs[name]["operation"], flush=True)

        extras = {}
        for name, code in extra_ops.items():
            extras[name] = {"code": code, "bindings": run_binding(code), "cli": run_cli(code), "cpython": cpython(code)}
            print("EXTRA", name, json.dumps(extras[name]["bindings"]), flush=True)

        time.sleep(0.2)
        observed = {
            "network_connections_to_local_server": len(connections),
            "marker_file_created": marker.exists(),
            "readonly_mount_file_created": (mounted/"new.txt").exists(),
        }
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            pass
        time.sleep(0.2)
        positive_control = len(connections) - observed["network_connections_to_local_server"]
        versions = cpython("import requests, numpy, pydantic\nprint(requests.__version__, numpy.__version__, pydantic.__version__)")
        data = {
            "limits": LIMITS,
            "isolation": iso,
            "defaults": defaults,
            "explicit_readonly_mount": mount_checks,
            "libraries": libs,
            "additional_library_operations": extras,
            "host_observations": observed,
            "network_positive_control_connections": positive_control,
            "third_party_host_versions": versions,
        }
        (ROOT/"results"/"isolation_libraries.json").write_text(json.dumps(data, indent=2)+"\n")
        print("OBSERVED", observed, versions)
    stop.set()
    th.join()
    server.close()

if __name__ == "__main__":
    if "--child" in sys.argv:
        child()
    else:
        main()
