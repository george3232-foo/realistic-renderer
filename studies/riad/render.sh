#!/usr/bin/env bash
# Render the balcony, salon and diagnostics through the native executable.
set -euo pipefail
cd "$(dirname "$0")/../.."
export OPENBLAS_NUM_THREADS=1
mkdir -p runs/riad dist/riad evidence/riad
rr=${RR:-build/riad/rr}
if [[ ${1:-} == --rebuild ]]; then
    python3 tools/bootstrap.py --core
    cmake -S . -B build/riad -DCMAKE_BUILD_TYPE=Release
    cmake --build build/riad --parallel 2
    PYTHONPATH=tools:studies/riad python3 studies/riad/architecture.py
    "$rr" cook --scene riad --spp 72
    shift
fi
"$rr" capture --scene riad --prepass --width 1890 --height 1257 --spp 32 --optics --aperture .0056 --focus 5.9 --exr --out dist/riad/Riad
"$rr" capture --scene riad --prepass --width 1620 --height 1080 --spp 24 --x -0.493 --y 1.822 --z 1.846 --yaw 15.65 --pitch -23.8 --optics --aperture .0037 --focus 2.3 --out dist/riad/Salon
"$rr" capture --scene riad --prepass --width 1260 --height 838 --spp 8 --debug 1 --bypass --out evidence/riad/albedo
"$rr" capture --scene riad --prepass --width 1260 --height 838 --spp 8 --debug 3 --bypass --out evidence/riad/normals
"$rr" capture --scene riad --prepass --width 1260 --height 838 --spp 12 --x .463 --y 4.912 --z -1.715 --yaw -151 --pitch -23 --optics --focus 4.4 --aperture .0034 --out evidence/riad/reverse
if [[ $# -gt 0 || -e dist/riad/study-s.jpg ]]; then
    python3 studies/riad/compare.py "$@"
fi
python3 studies/riad/verify.py --outputs
