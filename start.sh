#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x build/linux-release/rr || ! -f assets/generated/light.bin ]]; then
  tools/build.sh
fi
exec build/linux-release/rr view --root "$PWD" "$@"