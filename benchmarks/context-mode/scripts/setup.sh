#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -d upstream/.git ]; then
  git clone --depth 1 --branch v2.2.25 https://github.com/mksglu/context-mode upstream
  git -C upstream checkout --detach 15ae6ff672e394b8cb57f59658c38f2b6f243193
fi
mkdir -p runtime
cp scripts/runtime-package.json runtime/package.json
cp scripts/runtime-package-lock.json runtime/package-lock.json
npm ci --prefix runtime --ignore-scripts
(cd runtime && npm pack context-mode@2.2.25)
(cd runtime/node_modules/context-mode && sha256sum -c SHA256SUMS)

if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install -r requirements.txt
