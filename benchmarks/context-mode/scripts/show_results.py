#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
d = json.loads((ROOT / "results/summary.json").read_text())

def n(x):
    return f"{x:,}".replace(",", ".")

def f(x):
    return f"{x:.2f}".replace(".", ",")

def status(r):
    a = r["compiler"]["critical_error_present"]
    b = r["runtime"]["critical_error_present"]
    return f"{int(a) + int(b)}/2"

raw = d["raw"]
o = d["overhead"]["tools_array_compact"]
print(f"context-mode {d['software']['version']} | {d['software']['commit'][:12]} | tiktoken o200k_base")
print(f"Log original : {n(raw['lines'])} líneas | {n(raw['bytes'])} bytes | {n(raw['tokens'])} tokens")
print(f"tools/list   : {d['overhead']['tool_count']} herramientas | {n(o['bytes'])} bytes | {n(o['tokens'])} tokens")
print()
print(f"{'Consulta':<29}{'Bytes':>8}{'Tokens':>8}{'Reducción':>12}{'+ esquema':>12}{'Errores':>10}")
names = [
    ("generic_error", '["error"]'),
    ("generic_pair", '["error", "FAIL"]'),
    ("natural_language", "lenguaje natural"),
    ("targeted", '["TS2322", "FAIL"]'),
    ("targeted_assertion", '["TS2322", "AssertionError"]'),
    ("batch_generic", "ctx_batch genérico"),
    ("execute_generic", "ctx_execute genérico"),
]
for key, label in names:
    s = d["scenarios"][key]
    print(f"{label:<29}{n(s['payload']['bytes']):>8}{n(s['payload']['tokens']):>8}"
          f"{f(s['reduction_percent']['payload']['tokens']) + '%':>12}"
          f"{f(s['reduction_percent']['payload_plus_schema']['tokens']) + '%':>12}"
          f"{status(s['retrieval']):>10}")
print("Reducciones en tokens; + esquema incluye tools/list una sola vez.")
print()
t = d["scenarios"]["targeted"]
sql = d["sqlite_instrumented"]
print(f"MCP (mediana): indexar {f(d['timing']['index_all_fresh_sessions_ms']['median'])} ms"
      f" | primera búsqueda dirigida {f(t['first_search_or_combined_call_ms']['median'])} ms"
      f" | repetida {f(t['warm_search_ms']['median'])} ms")
print(f"SQL FTS5 (traza separada): insertar {f(sql['index']['fts_insert_ms']['median'])} ms"
      f" | consultar {f(sql['search']['fts_statement_ms']['median'])} ms")
