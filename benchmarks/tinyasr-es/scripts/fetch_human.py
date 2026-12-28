import csv, io, json, subprocess, tarfile, urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[1]
src = root / "audio" / "sources"
src.mkdir(parents=True, exist_ok=True)
rev = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
base = f"https://huggingface.co/datasets/google/fleurs/resolve/{rev}/data/es_419"
tsv = urllib.request.urlopen(base + "/dev.tsv").read().decode("utf-8")
rows = {}
for line in tsv.splitlines():
    p = line.split("\t")
    rows[p[1]] = p

url = base + "/audio/dev.tar.gz"
proc = subprocess.Popen(["curl", "-fsSL", url], stdout=subprocess.PIPE)
chosen = None
try:
    with tarfile.open(fileobj=proc.stdout, mode="r|gz") as tar:
        for m in tar:
            if not m.isfile():
                continue
            name = Path(m.name).name
            p = rows.get(name)
            if not p:
                continue
            samples = int(p[5])
            dur = samples / 16000
            if 8 <= dur <= 16:
                (src / "fleurs-original.wav").write_bytes(tar.extractfile(m).read())
                chosen = {
                    "dataset": "google/fleurs", "config": "es_419", "split": "dev",
                    "revision": rev, "archive_url": url, "file": name,
                    "license": "CC BY 4.0", "sentence_id": p[0],
                    "raw_transcription": p[2], "normalized_transcription": p[3],
                    "gender": p[6], "selection": "First archive entry lasting 8–16 seconds, chosen before running any ASR."
                }
                break
finally:
    proc.terminate()
    proc.wait()
if not chosen:
    raise SystemExit("No suitable FLEURS clip found")
(src / "fleurs.json").write_text(json.dumps(chosen, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(chosen, ensure_ascii=False, indent=2))
