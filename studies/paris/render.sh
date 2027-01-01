#!/usr/bin/env bash
# Offline native exterior. The optional JPEG is opened by compare.py only.
set -euo pipefail
cd "$(dirname "$0")/../.."
export OPENBLAS_NUM_THREADS=1
mkdir -p runs/paris dist/paris evidence/paris
rr=${RR:-build/paris/rr}
if [[ ${1:-} == --rebuild ]]; then
    python3 tools/bootstrap.py --core
    cmake -S . -B build/paris -DCMAKE_BUILD_TYPE=Release
    cmake --build build/paris --parallel 2
    python3 studies/paris/generate.py
    "$rr" cook --scene paris --spp 40
    shift
fi
"$rr" capture --scene paris --prepass --width 1045 --height 1568 --spp 32 --optics --aperture .006 --focus 80 --exr --out dist/paris/Paris
"$rr" capture --scene paris --prepass --width 1600 --height 1256 --spp 24 --x 1.4 --z -11.5 --yaw .8 --pitch 14.2 --optics --aperture .005 --focus 65 --out dist/paris/Avenue
"$rr" capture --scene paris --prepass --width 1045 --height 1568 --spp 4 --debug 2 --bypass --out evidence/paris/normals
"$rr" capture --scene paris --prepass --width 1045 --height 1568 --spp 4 --debug 8 --bypass --out evidence/paris/access
"$rr" capture --scene paris --prepass --width 1200 --height 805 --spp 8 --x -3 --z -43 --yaw 176 --pitch 8 --optics --out evidence/paris/reverse
"$rr" capture --scene paris --prepass --width 1200 --height 805 --spp 8 --x -2 --z -6 --yaw 18 --pitch 15 --optics --out evidence/paris/near
if [[ $# -gt 0 || -e dist/paris/Reference.jpg ]]; then
    python3 studies/paris/compare.py "$@"
fi
python3 studies/paris/verify.py --outputs
