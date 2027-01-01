#!/usr/bin/env bash
# Execute serially on an idle desktop. Keep each campaign in a fresh directory.
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1
RR=build/linux-release/rr
out=${1:-runs/qa-$(date +%Y%m%d-%H%M%S)}
if [[ -e "$out" ]];then echo "choose a new run directory" >&2; exit 2;fi
mkdir -p "$out"
ctest --preset linux-release --output-on-failure
"$RR" probe --expect 'UHD Graphics 630' --cycles 100 --lifecycle --out "$out/device.json"
"$RR" stream --out "$out/stream"
python3 tests/images.py --case pairs --gold evidence/visual/baseline --out "$out/pairs"
python3 tests/regression.py --out "$out/replay"
"$RR" bench --profile uhd720 --runs 3 --out "$out/capacity"
python3 tests/perf.py "$out/capacity"
"$RR" bench --paced --runs 1 --out "$out/paced"
"$RR" bench --adaptive --runs 1 --out "$out/adaptive"
python3 tests/trials.py --out "$out/trials"
python3 tests/film.py --dir "$out/film"
if [[ "${SUSTAINED:-0}" == 1 ]];then "$RR" bench --paced --frames 18000 --runs 1 --out "$out/sustained"; fi
if [[ "${REFERENCE:-0}" == 1 ]];then python3 tests/images.py --case reference --out "$out/reference";fi