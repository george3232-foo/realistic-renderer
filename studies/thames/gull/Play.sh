#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x build/thames/rr ]]; then cd ../../..; exec ./studies/thames/gull/view.sh "$@"; fi
exec build/thames/rr view --root . --scene thames --tour --optics --width 1280 --height 720 "$@"
