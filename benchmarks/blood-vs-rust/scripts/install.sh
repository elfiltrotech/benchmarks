#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p downloads tools/bin
sh downloads/install-blood.sh --version 0.0.25
curl -fsSL https://anoma.ly/release/bgrep/files/329abdc0d96467cb97d56cbfdc4f8c64dff051c97ae284deccbf1e81ac6d37fb/bgrep-0.1.9-linux-x64.tar.gz -o downloads/bgrep.tar.gz
echo "329abdc0d96467cb97d56cbfdc4f8c64dff051c97ae284deccbf1e81ac6d37fb  downloads/bgrep.tar.gz" | sha256sum -c -
mkdir -p tools/bgrep tools/ripgrep tools/hyperfine
tar -xzf downloads/bgrep.tar.gz -C tools/bgrep
ln -sf "$(find "$PWD/tools/bgrep" -type f -name bgrep | head -1)" tools/bin/bgrep

R=ripgrep-16.0.0-x86_64-unknown-linux-gnu.tar.gz
curl -fsSL "https://github.com/BurntSushi/ripgrep/releases/download/16.0.0/$R" -o "downloads/$R"
curl -fsSL "https://github.com/BurntSushi/ripgrep/releases/download/16.0.0/$R.sha256" -o "downloads/$R.sha256"
(cd downloads && sha256sum -c "$R.sha256")
tar -xzf "downloads/$R" -C tools/ripgrep
ln -sf "$PWD/tools/ripgrep/ripgrep-16.0.0-x86_64-unknown-linux-gnu/rg" tools/bin/rg

H=hyperfine-v2.0.0-x86_64-unknown-linux-gnu.tar.gz
curl -fsSL "https://github.com/sharkdp/hyperfine/releases/download/v2.0.0/$H" -o "downloads/$H"
tar -xzf "downloads/$H" -C tools/hyperfine
ln -sf "$(find "$PWD/tools/hyperfine" -type f -name hyperfine | head -1)" tools/bin/hyperfine
echo DONE
