#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export OPENBLAS_NUM_THREADS=1
python3 tools/bootstrap.py --core
cmake -S . -B build/thames -DCMAKE_BUILD_TYPE=Release
cmake --build build/thames -j 3
mkdir -p assets/generated evidence/thames
python3 studies/thames/generate.py
python3 studies/thames/placement_check.py
./studies/thames/stills.sh
