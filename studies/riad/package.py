"""Portable offline reproduction bundle for this study only. No photograph required."""

from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import hashlib, os, zipfile

root = Path(__file__).resolve().parents[2]
dest = root / "dist/riad/Riad-Renderer-Linux.zip"
include = [
    "CMakeLists.txt",
    "src/*",
    "shaders/*",
    "third_party/**/*",
    "spec/*.json",
    ".deps/*.src",
    "tools/geometry.py",
    "tools/finishes.py",
    "tools/materials.py",
    "tools/bootstrap.py",
    "tests/metrics.py",
    "tests/placement.py",
    "tests/device.py",
    "studies/riad/*",
    "assets/generated/riad.*",
    "assets/scans/marble_01_Diffuse.jpg",
    "assets/scans/marble_01_nor_gl.jpg",
    "assets/scans/plastered_wall_04_Diffuse.jpg",
    "assets/scans/plastered_wall_04_nor_gl.jpg",
    "assets/scans/rough_plaster_03_Diffuse.jpg",
    "assets/scans/wood_table_001_Diffuse.jpg",
]
files = {
    str(f.relative_to(root)): f for pattern in include for f in root.glob(pattern) if f.is_file()
}
files["build/riad/rr"] = root / "build/riad/rr"
sums = []
with ZipFile(dest.with_suffix(".part"), "w", compression=ZIP_DEFLATED, compresslevel=5) as z:

    def put(path, body, executable=False):
        info = ZipInfo("Riad/" + path, (2026, 12, 31, 0, 0, 0))
        info.external_attr = (0o100755 if executable else 0o100644) << 16
        info.compress_type = ZIP_DEFLATED
        z.writestr(info, body)
        sums.append(hashlib.sha256(body).hexdigest() + "  " + path)

    for name, src in sorted(files.items()):
        put(name, src.read_bytes(), os.access(src, os.X_OK))
    put(
        "Render.sh",
        b"""#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p dist/riad
exec ./build/riad/rr capture --root . --scene riad --prepass --width 1890 --height 1257 --spp 32 --optics --aperture .0056 --focus 5.9 --exr --out dist/riad/Riad
""",
        True,
    )
    put(
        "README.txt",
        b"Run ./Render.sh from an extracted folder on Linux x86-64 with SDL3, libcrypto.so.3 and a GL 3.3 desktop. Output: dist/riad/Riad.png and Riad.exr. Full offline source rebuild: bash studies/riad/render.sh --rebuild. See studies/riad/README.md. The photo is omitted; only the optional comparison sheet needs that file.\n",
    )
    put("SHA256SUMS", ("\n".join(sums) + "\n").encode())
dest.with_suffix(".part").replace(dest)
print(dest, dest.stat().st_size)
