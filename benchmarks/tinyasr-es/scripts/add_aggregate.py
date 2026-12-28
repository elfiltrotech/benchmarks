#!/usr/bin/env python3
"""Add accuracy metrics pooled over every repetition; preserves first-run metrics."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from benchmark import ROOT, normalize, edit, TERMS

path = ROOT / "results/summary.json"
s = json.loads(path.read_text())
refs = {c["id"]: c for c in s["clips"]}

def pool(items):
    errors = words = cerr = chars = 0
    for c, x in items:
        ref = normalize(refs[c]["reference"])
        for r in x["runs"]:
            hyp = normalize(r["text"])
            w = edit(ref, hyp)
            ch = edit(list(" ".join(ref)), list(" ".join(hyp)))
            errors += w["errors"]; words += w["reference_length"]
            cerr += ch["errors"]; chars += ch["reference_length"]
    return {"errors": errors, "reference_words": words, "wer": errors / words,
            "char_errors": cerr, "reference_chars": chars, "cer": cerr / chars}

for m, d in s["models"].items():
    for c, x in d["clips"].items():
        x["all_runs"] = pool([(c, x)])
        if "technical" in x["category"]:
            hits = []
            for r in x["runs"]:
                joined = " " + " ".join(normalize(r["text"])) + " "
                hits.append({t: (" " + " ".join(normalize(t)) + " ") in joined for t in TERMS})
            x["technical_terms_per_run"] = hits
    items = list(d["clips"].items())
    d["all_runs"] = {
        "overall": pool(items),
        "all_clean": pool([(c,x) for c,x in items if "noisy" not in x["category"]]),
        "all_noisy": pool([(c,x) for c,x in items if "noisy" in x["category"]]),
        "per_repeat": []
    }
    for i in range(s["config"]["repeats"]):
        e = n = 0
        for c, x in items:
            w = edit(normalize(refs[c]["reference"]), normalize(x["runs"][i]["text"]))
            e += w["errors"]; n += w["reference_length"]
        d["all_runs"]["per_repeat"].append({"repeat": i+1, "errors": e, "reference_words": n, "wer": e/n})

s["config"]["primary_accuracy"] = "all_runs: pooled WER over all repetitions, because some Whisper transcripts varied between runs. Legacy wer/overall/groups fields describe the first repetition."
provenance = ROOT / "sources/provenance.json"
if provenance.exists():
    s["provenance"] = json.loads(provenance.read_text())
path.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n")

lines = ["# Transcripciones literales", "", "Todas las repeticiones. WER normalizado; se conservan las tildes.", ""]
for c in s["clips"]:
    lines += [f"## {c['id']} ({c['duration_s']:.3f} s)", "", f"**Referencia:** {c['reference']}", ""]
    for m, d in s["models"].items():
        x = d["clips"][c["id"]]
        lines += [f"### {m}", ""]
        for r in x["runs"]:
            w = edit(normalize(c["reference"]), normalize(r["text"]))
            lines += [f"- Repetición {r['repeat']} — WER {w['rate']*100:.2f}% ({w['errors']}/{w['reference_length']}): {r['text']}"]
        lines += [""]
(ROOT / "results/transcripts.md").write_text("\n".join(lines))
