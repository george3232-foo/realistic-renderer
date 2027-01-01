#!/usr/bin/env bash
# Unpack to a path with spaces. Pass 'source' for complete local build + bake and checksum comparisons.
set -euo pipefail
P=$(cd "$(dirname "$0")/.." && pwd)
cd "$P"
root=$(mktemp -d "$P/build/package test-XXXXXXXX")
trap 'rm -rf -- "$root"' EXIT
if [[ "${1:-binary}" == source ]];then
  unzip -q dist/CanalCourt-source-offline.zip -d "$root"
  cd "$root/CanalCourt"
  sha256sum --quiet -c SHA256SUMS
  # Source caches must be sufficient; don't allow accidental network dependency.
  mkdir "$root/no-net"
  printf '#!/bin/sh\nexit 71\n' > "$root/no-net/curl"
  chmod +x "$root/no-net/curl"
  export PATH="$root/no-net:$PATH"
  ./tools/build.sh
  for f in assets/generated/{canal-court,chart,cards,pole}.glb assets/generated/light.bin;do cmp "$f" "$P/$f";done
  python3 tests/regression.py
  echo 'Offline rebuild, generated geometry and bake reproduced.'
else
  unzip -q dist/CanalCourt-Linux-x86_64.zip -d "$root"
  cd "$root/CanalCourt"
  sha256sum --quiet -c SHA256SUMS
  ./Play.sh --frames 9 --out view.json
  ./rr capture --root . --out frame --planar --spp 8
  cmp frame.png "$P/evidence/visual/baseline/A-rest.png"
  cat view.json
  echo 'Extracted viewer works; identical PNG.'
fi