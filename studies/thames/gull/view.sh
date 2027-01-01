#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
if [[ ! -f runs/thames/gull/world/spec/thames.json ]]; then
    OPENBLAS_NUM_THREADS=1 python3 studies/thames/gull/route.py
fi
exec build/thames/rr view --root runs/thames/gull/world --scene thames --optics --tour --width 1280 --height 720 "$@"
