"""Portable offline reproduction bundle for this study only. No photograph required."""

from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import hashlib, os

root = Path(__file__).resolve().parents[2]
dest = root / "dist/paris/Paris-Renderer-Linux.zip"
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
    "studies/paris/*",
    "assets/generated/paris.*",
]
files = {
    str(f.relative_to(root)): f
    for pattern in include
    for f in root.glob(pattern)
    if f.is_file() and f.name not in ("check_release.py", "ui_test.py")
}
files["build/paris/rr"] = root / "build/paris/rr"
sums = []
with ZipFile(dest.with_suffix(".part"), "w", compression=ZIP_DEFLATED, compresslevel=5) as z:

    def put(path, body, executable=False):
        info = ZipInfo("Paris/" + path, (2026, 12, 31, 0, 0, 0))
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
mkdir -p dist/paris
exec ./build/paris/rr capture --root . --scene paris --prepass --width 1045 --height 1568 --spp 32 --optics --aperture .006 --focus 80 --exr --out dist/paris/Paris
""",
        True,
    )
    put(
        "View.sh",
        b"""#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec ./studies/paris/view.sh "$@"
""",
        True,
    )
    put(
        "README.txt",
        b"Paris / Canal Court. Unzip and run ./View.sh or ./View.sh --tour on an x86-64 Linux desktop with SDL3, libcrypto.so.3 and OpenGL 3.3. ./Render.sh writes the native portrait PNG and linear EXR under dist/paris. To rebuild from source: bash studies/paris/render.sh --rebuild. Read studies/paris/README.md for requirements, controls and limitations. The supplied reference photograph is excluded.\n",
    )
    put("SHA256SUMS", ("\n".join(sums) + "\n").encode())
dest.with_suffix(".part").replace(dest)
print(dest, dest.stat().st_size)
