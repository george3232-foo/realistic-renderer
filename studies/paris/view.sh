#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
exec ./build/paris/rr view --root . --scene paris --width 480 --height 720 --optics --prepass "$@"
