#!/usr/bin/env python3
import hashlib, importlib.metadata as md, json, os, platform, shutil, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(sys.executable).parent

def cmd(args):
    try:
        p = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
        return p.stdout.strip()
    except Exception as e:
        return f"{type(e).__name__}: {e}"

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

packages = {}
for name in ["pydantic-monty", "pydantic-monty-client", "pydantic-monty-runtime", "typing-extensions"]:
    d = md.distribution(name)
    files = []
    seen = set()
    for f in d.files or []:
        p = Path(d.locate_file(f))
        if p.is_file() and "__pycache__" not in p.parts:
            rp = str(p.resolve())
            if rp not in seen:
                seen.add(rp)
                files.append({"path": str(f), "bytes": p.stat().st_size})
    meta = d.metadata
    entry = {
        "version": d.version,
        "license": meta.get("License-Expression") or meta.get("License"),
        "license_classifiers": [c for c in meta.get_all("Classifier") or [] if "License" in c],
        "installed_bytes_excluding_pycache": sum(f["bytes"] for f in files),
        "largest_files": sorted(files, key=lambda x: -x["bytes"])[:5],
    }
    try:
        with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{d.version}/json", timeout=20) as r:
            py = json.load(r)
        wheels = []
        for u in py["urls"]:
            fn = u["filename"]
            if fn.endswith(".whl") and ("x86_64" in fn or fn.endswith("-any.whl")) and ("manylinux" in fn or fn.endswith("-any.whl")):
                if "cp313" in fn or "abi3" in fn or "py3-none" in fn or "py311" in fn:
                    wheels.append({"filename": fn, "bytes": u["size"], "sha256": u["digests"]["sha256"]})
        entry["pypi_compatible_wheel_candidates"] = wheels
    except Exception as e:
        entry["pypi_error"] = str(e)
    packages[name] = entry

binary = BIN / "monty"
data = {
    "date": cmd(["date", "--iso-8601=seconds"]),
    "os": platform.freedesktop_os_release().get("PRETTY_NAME"),
    "kernel": platform.platform(),
    "cpu": next((l.split(":",1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")), ""),
    "cpu_count": os.cpu_count(),
    "memory_total": next(l for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemTotal")),
    "python": cmd(["/usr/bin/python3", "--version"]),
    "monty_version": cmd([str(binary), "--version"]),
    "monty_binary_bytes": binary.stat().st_size,
    "monty_binary_sha256": sha(binary),
    "monty_binary_file": cmd(["file", str(binary)]),
    "monty_binary_ldd": cmd(["ldd", str(binary)]),
    "release_tag": "v1.7.0",
    "release_commit": "46a2daa8a6273216bd3969d23576bfcfa998b460",
    "installation": "Prebuilt PyPI wheels installed with uv; not compiled from source.",
    "packages": packages,
    "containers": {c: shutil.which(c) for c in ["docker","podman","nerdctl","ctr","runc"]},
    "docker_socket_exists": Path("/var/run/docker.sock").exists(),
    "chrome": cmd(["google-chrome","--version"]),
    "gnu_time": cmd(["/usr/bin/time","--version"]).splitlines()[0],
    "uv": cmd(["uv","--version"]),
}
(ROOT/"results"/"installation.json").write_text(json.dumps(data, indent=2)+"\n")
lines = [f"{k}: {v}" for k,v in data.items() if k != "packages"]
for n,p in packages.items():
    lines += ["", f"[{n}]", json.dumps(p, indent=2)]
(ROOT/"results"/"environment.txt").write_text("\n".join(lines)+"\n")
print("\n".join(lines))
