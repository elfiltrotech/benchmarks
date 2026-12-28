import json
from pathlib import Path
from huggingface_hub import HfApi, snapshot_download

root = Path(__file__).resolve().parents[1]
manifest_path = root / "models" / "whisper-manifest.json"
old = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
api = HfApi()
manifest = {}
for size in ["tiny", "base", "small"]:
    repo = f"Systran/faster-whisper-{size}"
    rev = old.get(size, {}).get("revision") or api.model_info(repo).sha
    snapshot_download(repo_id=repo, revision=rev, local_dir=root / "models" / f"whisper-{size}",
                      allow_patterns=["config.json", "model.bin", "tokenizer.json", "vocabulary.*", "preprocessor_config.json"])
    manifest[size] = {"repo": repo, "revision": rev}
    print(size, rev, flush=True)
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
