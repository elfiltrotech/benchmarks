#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p bin repos

if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install -r requirements.txt

download() {
  local repo="$1" version="$2" archive="$3" checksum="$4" binary="$5"
  local url="https://github.com/VictoriaMetrics/$repo/releases/download/$version"
  curl -fsSL "$url/$archive" -o "bin/$archive"
  curl -fsSL "$url/$checksum" -o "bin/$repo-checksums.txt"
  (cd bin && awk -v f="$archive" '$2 == f || $2 == "*"f' "$repo-checksums.txt" | sha256sum -c -)
  tar -xzf "bin/$archive" -C bin "$binary"
}
download VictoriaLogs v1.57.0 victoria-logs-linux-amd64-v1.57.0.tar.gz victoria-logs-linux-amd64-v1.57.0_checksums.txt victoria-logs-prod
download mcp-victorialogs v1.12.0 mcp-victorialogs_Linux_x86_64.tar.gz checksums.txt mcp-victorialogs
download mcp-victoriametrics v1.23.0 mcp-victoriametrics_Linux_x86_64.tar.gz checksums.txt mcp-victoriametrics

clone_pin() {
  local repo="$1" commit="$2"
  if [ ! -d "repos/$repo/.git" ]; then
    git clone "https://github.com/VictoriaMetrics/$repo.git" "repos/$repo"
  fi
  git -C "repos/$repo" checkout --detach "$commit"
}
clone_pin mcp-victorialogs 5fa859b5ee9f4055a0341d559232dd63e817624c
clone_pin mcp-victoriametrics e8003cb922dccdc81b0aa6c1ad2fec10aa05215f
clone_pin skills e8b8e13b00b425036b74272f6906a5c3cd823991
