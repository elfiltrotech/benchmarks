#!/usr/bin/env python3
import hashlib, json, os, re, statistics, subprocess, sys, time, unicodedata
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
RAW = RES / "raw"
THREADS = 4
REPEATS = int(os.environ.get("BENCH_REPEATS", "3"))
MODELS = ["tinyasr", "whisper-tiny", "whisper-base", "whisper-small"]
TERMS = ["Kubernetes", "PostgreSQL", "OpenTelemetry", "ripgrep", "WebAssembly", "SHA-256"]

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()

def normalize(s):
    s = unicodedata.normalize("NFKC", s).lower()
    s = "".join(" " if unicodedata.category(c)[0] in ("P", "S") else c for c in s)
    return s.split()

def edit(ref, hyp):
    n, m = len(ref), len(hyp)
    # Each cell stores (distance, substitutions, deletions, insertions).
    prev = [(j, 0, 0, j) for j in range(m + 1)]
    for i in range(1, n + 1):
        cur = [(i, 0, i, 0)]
        for j in range(1, m + 1):
            if ref[i-1] == hyp[j-1]:
                cur.append(prev[j-1])
            else:
                a, b, c = prev[j-1], prev[j], cur[j-1]
                cur.append(min(
                    (a[0]+1, a[1]+1, a[2], a[3]),
                    (b[0]+1, b[1], b[2]+1, b[3]),
                    (c[0]+1, c[1], c[2], c[3]+1),
                    key=lambda x: x[0]))
        prev = cur
    d, s, de, ins = prev[m]
    return {"errors": d, "substitutions": s, "deletions": de, "insertions": ins,
            "reference_length": n, "rate": d / n if n else 0.0}

def command(model, audio):
    if model == "tinyasr":
        return [str(ROOT / "bin/tinyasr-bench-runner"), str(ROOT / "models/en-es-it-pt.tzf"),
                str(ROOT / "models/silero_vad.onnx"), str(audio), str(THREADS)]
    return [str(ROOT / ".venv/bin/python"), str(ROOT / "scripts/whisper_run.py"),
            model.split("-")[1], str(audio), str(THREADS)]

def model_files(model):
    if model == "tinyasr":
        return [ROOT / "models/en-es-it-pt.tzf", ROOT / "models/silero_vad.onnx"]
    d = ROOT / "models" / model
    return sorted(p for p in d.iterdir() if p.is_file())

def fileinfo(p):
    return {"file": str(p.relative_to(ROOT)), "bytes": p.stat().st_size,
            "mb": p.stat().st_size / 1e6, "mib": p.stat().st_size / 1024**2, "sha256": sha(p)}

def parse_time(s):
    def get(label):
        m = re.search(re.escape(label) + r":\s*(.+)", s)
        if not m:
            raise ValueError(f"Missing {label} in time output")
        return m.group(1).strip()
    return {
        "peak_rss_kib": int(get("Maximum resident set size (kbytes)")),
        "user_s": float(get("User time (seconds)")),
        "sys_s": float(get("System time (seconds)")),
    }

def aggregate(items):
    errors = sum(x["wer"]["errors"] for x in items)
    words = sum(x["wer"]["reference_length"] for x in items)
    return {"errors": errors, "reference_words": words, "wer": errors / words}

def main():
    RAW.mkdir(parents=True, exist_ok=True)
    clips = json.loads((ROOT / "audio/ground_truth.json").read_text())["clips"]
    for c in clips:
        assert sha(ROOT / c["file"]) == c["sha256"], c["id"]

    env = dict(os.environ)
    env.update({"LC_ALL": "C", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
                "OMP_NUM_THREADS": str(THREADS), "OPENBLAS_NUM_THREADS": str(THREADS)})
    # Run inference in a new network namespace to verify offline operation.
    prefix = ["unshare", "-Urn", "--"]
    probe = subprocess.run(prefix + ["true"], capture_output=True)
    if probe.returncode != 0:
        raise SystemExit("Cannot create offline network namespace: " + probe.stderr.decode())

    started = datetime.now().astimezone().isoformat()
    runs = {(m, c["id"]): [] for m in MODELS for c in clips}
    # Rotate model order across repetitions to reduce ordering bias.
    for rep in range(1, REPEATS + 1):
        order = MODELS[(rep-1) % len(MODELS):] + MODELS[:(rep-1) % len(MODELS)]
        for c in clips:
            for m in order:
                tag = f"{m}__{c['id']}__run{rep}"
                tf = RAW / f"{tag}.time.txt"
                cmd = ["/usr/bin/time", "-v", "-o", str(tf), *command(m, ROOT / c["file"])]
                load_before = os.getloadavg()
                t0 = time.perf_counter()
                p = subprocess.run(prefix + cmd, capture_output=True, text=True, env=env)
                wall = time.perf_counter() - t0
                (RAW / f"{tag}.stdout.json").write_text(p.stdout)
                (RAW / f"{tag}.stderr.txt").write_text(p.stderr)
                if p.returncode:
                    raise SystemExit(f"Failed {tag}: {p.stderr}")
                out = json.loads(p.stdout)
                tm = parse_time(tf.read_text())
                run = {"repeat": rep, "wall_s": wall, **out, **tm,
                       "peak_rss_mib": tm["peak_rss_kib"] / 1024,
                       "rtf_wall": wall / c["duration_s"],
                       "rtf_transcribe": out["transcribe_s"] / c["duration_s"],
                       "loadavg_before": list(load_before),
                       "command": cmd}
                runs[(m, c["id"])].append(run)
                print(f"{rep}/{REPEATS} {m:14s} {c['id']:20s} wall={wall:.3f}s "
                      f"rss={run['peak_rss_mib']:.1f}MiB | {out['text']}", flush=True)

    summary = {
        "started_at": started, "finished_at": datetime.now().astimezone().isoformat(),
        "config": {"threads": THREADS, "repeats": REPEATS, "language": "es",
                   "offline_network_namespace": True,
                   "tinyasr": {"beam": 4, "mode": "full-context file transcription", "context_biasing": False},
                   "faster_whisper": {"compute_type": "int8", "device": "cpu", "beam_size": 5,
                                      "vad_filter": False, "initial_prompt": None},
                   "normalization": "NFKC, lowercase, Unicode punctuation and symbols replaced by spaces; Spanish accents preserved; no number rewriting.",
                   "aggregation": "Median of repetitions per clip; corpus WER = total word errors / total reference words.",
                   "wall_time": "Entire fresh process, including startup, model loading and transcription.",
                   "units": "MB = 1,000,000 bytes; MiB = 1,048,576 bytes."},
        "clips": [{k: c[k] for k in ("id", "category", "file", "reference", "duration_s", "sha256")} for c in clips],
        "models": {}
    }
    transcript_lines = []
    for m in MODELS:
        files = model_files(m)
        info = {"files": [fileinfo(p) for p in files]}
        info["disk_bytes"] = sum(p.stat().st_size for p in files)
        info["disk_mb"] = info["disk_bytes"] / 1e6
        if m == "tinyasr":
            compressed = [ROOT / "models/en-es-it-pt.tzf.gz", ROOT / "models/silero_vad.onnx.gz"]
            info["download_files"] = [fileinfo(p) for p in compressed]
            info["download_bytes"] = sum(p.stat().st_size for p in compressed)
            info["download_mb"] = info["download_bytes"] / 1e6
        else:
            info["download_bytes"] = info["disk_bytes"]
            info["download_mb"] = info["disk_mb"]
        info["clips"] = {}
        for c in clips:
            rr = runs[(m, c["id"])]
            texts = [r["text"] for r in rr]
            # Use the first run as the representative verbatim transcript.
            text = texts[0]
            ref = normalize(c["reference"])
            hyp = normalize(text)
            wer = edit(ref, hyp)
            cer = edit(list(" ".join(ref)), list(" ".join(hyp)))
            item = {
                "category": c["category"], "transcript": text,
                "all_repeats_identical": len(set(texts)) == 1,
                "wer": wer, "cer": cer["rate"],
                "wer_per_repeat": [edit(ref, normalize(t))["rate"] for t in texts],
            }
            for k in ["wall_s", "load_s", "transcribe_s", "rtf_wall", "rtf_transcribe", "peak_rss_mib"]:
                item[k] = statistics.median(r[k] for r in rr)
            if "technical" in c["category"]:
                joined = " " + " ".join(hyp) + " "
                item["technical_terms"] = {
                    t: (" " + " ".join(normalize(t)) + " ") in joined for t in TERMS
                }
            item["runs"] = rr
            info["clips"][c["id"]] = item
            (RAW / f"{m}__{c['id']}.txt").write_text(text + "\n")
            transcript_lines.append(f"## {m} / {c['id']}\n\nReferencia: {c['reference']}\n\nSalida: {text}\n\nWER: {wer['rate']*100:.2f}% ({wer['errors']}/{wer['reference_length']})\n")
        items = list(info["clips"].values())
        duration = sum(c["duration_s"] for c in clips)
        info["overall"] = {
            **aggregate(items),
            "audio_duration_s": duration,
            "wall_s": sum(x["wall_s"] for x in items),
            "transcribe_s": sum(x["transcribe_s"] for x in items),
            "rtf_wall": sum(x["wall_s"] for x in items) / duration,
            "rtf_transcribe": sum(x["transcribe_s"] for x in items) / duration,
            "peak_rss_mib": max(r["peak_rss_mib"] for x in items for r in x["runs"]),
            "median_peak_rss_mib": statistics.median(r["peak_rss_mib"] for x in items for r in x["runs"]),
        }
        info["overall"]["realtime_speed_wall"] = 1 / info["overall"]["rtf_wall"]
        info["overall"]["realtime_speed_transcribe"] = 1 / info["overall"]["rtf_transcribe"]
        info["groups"] = {
            "all_clean": aggregate([x for x in items if x["category"] in ("clean", "human", "technical")]),
            "all_noisy": aggregate([x for x in items if "noisy" in x["category"]]),
        }
        summary["models"][m] = info

    (RES / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    (RES / "transcripts.md").write_text("# Transcripciones literales\n\n" + "\n".join(transcript_lines))

if __name__ == "__main__":
    main()
