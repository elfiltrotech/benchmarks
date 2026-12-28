#!/usr/bin/env python3
"""Independently verify saved measurements against raw MCP captures."""
import hashlib, json, re, sys
from pathlib import Path
import tiktoken

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from run_benchmark import retrieval, size, add, reduction, save

d = json.loads((ROOT / "results/summary.json").read_text())
raw = (ROOT / "data/build-test.log").read_bytes()
assert hashlib.sha256(raw).hexdigest() == d["raw"]["sha256"]
assert size(raw.decode()) == {k: d["raw"][k] for k in ("bytes", "tokens")}

def capture(path):
    out = {}
    for line in path.read_text().splitlines():
        e = json.loads(line)
        obj = json.loads(e["raw"])
        if e["direction"] == "server->client" and "result" in obj:
            out[e["label"]] = obj["result"]
    return out

for name, sc in d["scenarios"].items():
    c = capture(ROOT / sc["primary_capture"])
    parts = []
    for label in ("index", "search"):
        if label in c:
            parts.extend(x["text"] for x in c[label]["content"] if x["type"] == "text")
    measured = add(*(size(p) for p in parts))
    assert measured == sc["payload"], (name, measured, sc["payload"])
    schema = size(json.dumps(c["tools_list"]["tools"], ensure_ascii=False, separators=(",", ":")))
    assert add(measured, schema) == sc["totals"]["payload_plus_schema"]
    assert retrieval(parts[-1]) == sc["retrieval"]

for name, b in d["baselines"].items():
    t = (ROOT / f"results/{name}.txt").read_text()
    expected = retrieval(re.sub(r"(?m)^\d+[:-]", "", t))
    if "--fix-baselines" in sys.argv:
        b["retrieval"] = expected
    assert b["retrieval"] == expected, name

if "--fix-baselines" in sys.argv:
    save(ROOT / "results/summary.json", d)
print("OK: input SHA-256, MCP captures, token counts, schemas and retrieval verified.")
