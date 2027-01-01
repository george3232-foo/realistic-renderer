#!/usr/bin/env bash
# Prepare the viewer and all tests. Dependency fetches are skipped when the lock verifies offline.
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1
python3 tools/bootstrap.py
python3 tools/geometry.py
python3 tools/cards.py
python3 tools/court.py
cmake --preset linux-release
cmake --build --preset linux-release
build/linux-release/rr cook --spp 24
ctest --preset linux-release