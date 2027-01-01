#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p dist/thames
rr=(build/thames/rr capture --root . --scene thames --width 1920 --height 1080 --optics --spp 24 --aperture .006 --focus 18)
if command -v prime-run >/dev/null && [[ ${THAMES_GPU:-auto} != default ]]; then rr=(prime-run "${rr[@]}"); fi
"${rr[@]}" --time .16 --exr --out dist/thames/Old-Bridge
"${rr[@]}" --time 8.48 --out dist/thames/Derricks
"${rr[@]}" --time 20.55 --out dist/thames/New-Bridge
"${rr[@]}" --time 12.51 --out dist/thames/Upstream
