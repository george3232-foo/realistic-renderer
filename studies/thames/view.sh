#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
exec build/thames/rr view --root . --scene thames --optics --tour --width 1280 --height 720 "$@"
