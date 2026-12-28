#!/usr/bin/env python3
"""Muestra en la terminal los resultados guardados del benchmark."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def c(text, color):
    colors = {"gray": "38;2;147;153;178", "green": "38;2;166;227;161",
              "yellow": "38;2;249;226;175", "cyan": "38;2;137;220;235",
              "bold": "1"}
    return f"\033[{colors[color]}m{text}\033[0m"

def pad(text, width, right=False):
    return f"{text:>{width}}" if right else f"{text:<{width}}"

def load(name):
    return json.loads((ROOT / "results" / name).read_text())

def version(tool):
    return subprocess.check_output([tool, "--version"], text=True).splitlines()[0]

def header(first, width):
    cols = ["mediana", "media", "mín", "máx"]
    print(c("  " + pad(first, width) + "".join(pad(x, 13, True) for x in cols), "gray"))

def row(label, r, width, fastest):
    vals = [r["median_ms"], r["mean_ms"], r["min_ms"], r["max_ms"]]
    line = "  " + pad(label, width)
    out = c(line, "green") if fastest else line
    for i, v in enumerate(vals):
        s = pad(f"{v:.2f} ms", 13, True)
        out += c(s, "green" if fastest else ("yellow" if i == 0 else "cyan"))
    print(out)

def search():
    d = load("search.json")
    names = {
        "bgrep": version(str(ROOT / "tools/bin/bgrep")),
        "rg16": version(str(ROOT / "tools/bin/rg")).split(" (")[0],
    }
    print(c(f"results/search.json — {d['runs']} mediciones por herramienta, {d['warmup']} de calentamiento", "gray"))
    print(c(f"Patrón: '{d['pattern']}'", "gray"))
    for key in ["500mb_1t", "500mb_default", "dir_500mb_default"]:
        t = d["tests"][key]
        p = ROOT / "data" / t["target"]
        if p.is_dir():
            desc = f"500 MB en {len(list(p.iterdir()))} archivos (data/{t['target']}/), hilos predeterminados"
        elif t["threads"] == "1":
            desc = f"500 MB en un archivo (data/{t['target']}), -j 1"
        else:
            desc = f"500 MB en un archivo (data/{t['target']}), hilos predeterminados"
        res = t["results"]
        b, r = res["bgrep"]["median_ms"], res["rg16"]["median_ms"]
        winner = "bgrep" if b < r else "rg16"
        ratio = max(b, r) / min(b, r)
        print()
        print(c(desc, "bold"))
        header("herramienta", 35)
        for tool in ["bgrep", "rg16"]:
            row(names[tool], res[tool], 35, tool == winner)
        print("  " + c(f"-> {names[winner]} es {ratio:.2f}x más rápido", "green")
              + c("  |  paridad SHA-256: ", "gray")
              + c("OK" if t["parity_ok"] else "FAIL", "green" if t["parity_ok"] else "yellow"))
        if key == "500mb_default":
            print(c("     Con un solo archivo, ripgrep busca con un hilo; bgrep reparte el trabajo entre hilos.", "gray"))

def compile_():
    d = load("compile.json")
    lc = d["line_counts"]["blood"]
    print(c(f"results/compile.json — {d['modules']} módulos, {d['functions']} funciones, {d['runs']} mediciones", "gray"))
    print(c(f"Líneas de código: Blood {lc['blood_app']}, Rust {lc['rust_app']}", "gray"))

    def command(arm, action):
        args = list(d["commands"][arm][action])
        args[0] = Path(args[0]).name
        args = [str(Path(a).relative_to(ROOT)) if a.startswith(str(ROOT) + "/") else a for a in args]
        s = " ".join(args)
        if arm == "rust_incremental":
            s = "CARGO_INCREMENTAL=1 " + s
        return s

    sections = [
        ("cold_release", "build", "Compilación inicial --release (en frío)"),
        ("warm_check", "check", "Check tras editar 1 línea"),
        ("warm_release", "build", "Recompilación --release tras editar 1 línea"),
    ]
    for key, action, desc in sections:
        res = d["results"][key]
        arms = [a for a in ["blood", "rust", "rust_incremental"] if a in res]
        fastest = min(arms, key=lambda a: res[a]["median_ms"])
        b = res["blood"]["median_ms"]
        print()
        print(c(desc, "bold"))
        header("comando", 53)
        for a in arms:
            row(command(a, action), res[a], 53, a == fastest)
        if fastest == "blood":
            other = min(res[a]["median_ms"] for a in arms if a != "blood")
            msg = f"-> Blood es {other / b:.2f}x más rápido que Rust"
        else:
            msg = f"-> Rust es {b / res[fastest]['median_ms']:.2f}x más rápido que Blood"
        print("  " + c(msg, "green"))

    v = d["verification"]
    good = sum(1 for item in v if item["ok"])
    print()
    print(c("Verificación registrada durante el benchmark: ", "gray")
          + c(f"{good}/{len(v)} " + ("OK" if good == len(v) else "FAIL"), "green"))

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("search", "compile"):
        sys.exit("uso: python3 show_results.py search|compile")
    search() if sys.argv[1] == "search" else compile_()
