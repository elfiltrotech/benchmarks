#!/usr/bin/env python3
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
S=json.loads((ROOT/"results/search.json").read_text())
C=json.loads((ROOT/"results/compile.json").read_text())

def cell(r):
 return f'{r["median_ms"]:.2f} ({r["min_ms"]:.2f}–{r["max_ms"]:.2f})'

def win(a,b,na="bgrep",nb="ripgrep 16"):
 if a < b:
  return f"{na} {b/a:.2f}×"
 return f"{nb} {a/b:.2f}×"

L=[]
L.append("## Búsqueda (ms): mediana (mínimo–máximo)\n")
L.append("| Prueba | bgrep 0.1.9 | ripgrep 16.0.0 | ripgrep 14.1.1 | Ganador bgrep vs rg 16 | Coincidencias | Paridad |")
L.append("|---|---:|---:|---:|---|---:|---|")
for k,t in S["tests"].items():
 r=t["results"]
 L.append(f'| {k} | {cell(r["bgrep"])} | {cell(r["rg16"])} | {cell(r["rg14"])} | {win(r["bgrep"]["median_ms"],r["rg16"]["median_ms"])} | {t["parity"]["bgrep"]["lines"]} | {"OK" if t["parity_ok"] else "FAIL"} |')
L.append("\n## Compilación (ms): mediana (mínimo–máximo)\n")
L.append("| Prueba | Blood | Rust predeterminado | Rust CARGO_INCREMENTAL=1 |")
L.append("|---|---:|---:|---:|")
for k,t in C["results"].items():
 L.append(f'| {k} | {cell(t["blood"])} | {cell(t["rust"])} | {cell(t["rust_incremental"]) if "rust_incremental" in t else "—"} |')
L.append("\n## SHA-256 de salidas ordenadas\n")
for k,t in S["tests"].items():
 L.append(f'- {k}: {t["parity"]["bgrep"]["lines"]} líneas; {t["parity"]["bgrep"]["sha256_sorted"]}')
L.append("\n## Verificación de programas compilados\n")
for v in C["verification"]:
 L.append("- " + json.dumps(v,ensure_ascii=False))
(ROOT/"results/summary.md").write_text("\n".join(L)+"\n")
print("\n".join(L))
print(json.dumps({"data":S["data"],"lines":C["line_counts"],"load_search":[S.get("load_start"),S.get("load_end")],"load_compile":[C.get("load_start"),C.get("load_end")]},indent=2))
