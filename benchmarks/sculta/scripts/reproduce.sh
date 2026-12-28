#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1

if [[ -z "${BLENDER_BIN:-}" ]]; then
  if [[ -x /tmp/sculta-blender/blender-5.3.0-linux-x64/blender ]]; then
    export BLENDER_BIN=/tmp/sculta-blender/blender-5.3.0-linux-x64/blender
  elif command -v blender >/dev/null 2>&1; then
    export BLENDER_BIN="$(command -v blender)"
  else
    mkdir -p /tmp/sculta-blender
    (
      cd /tmp/sculta-blender
      curl -fsSLO https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz
      echo "dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05  blender-5.3.0-linux-x64.tar.xz" | sha256sum -c -
      python3 -c 'import tarfile; tarfile.open("blender-5.3.0-linux-x64.tar.xz").extractall(".", filter="tar")'
    )
    export BLENDER_BIN=/tmp/sculta-blender/blender-5.3.0-linux-x64/blender
  fi
fi

python3 scripts/benchmark.py | tee results/benchmark.log
for fmt in glb stl obj step 3mf; do
  binaries/sculta eval --strict --out "artifacts/flange.$fmt" artifacts/flange.sculta >/dev/null
done
binaries/sculta eval --strict --out artifacts/flange.blend artifacts/flange.sculta >/dev/null
for solver in MANIFOLD EXACT; do
  "$BLENDER_BIN" --background --factory-startup --offline-mode --python-exit-code 1 \
    --python scripts/blender_flange.py -- "artifacts/blender-$solver.glb" flange "$solver" >/dev/null
done
python3 scripts/verify.py >/dev/null
python3 scripts/make_summary.py
python3 scripts/capture_terminal.py >/dev/null
python3 scripts/render_images.py
python3 scripts/make_readme.py
