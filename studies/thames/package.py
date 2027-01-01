"""Portable offline reproduction bundle for this study only. No photograph required."""

from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import hashlib, os

root = Path(__file__).resolve().parents[2]
dest = root / "dist/thames/Two-Bridges-Linux.zip"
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
    "studies/thames/*",
    "evidence/thames/*.json",
    "evidence/thames/nvidia/*.json",
    "assets/generated/thames.*",
]
files = {
    str(f.relative_to(root)): f for pattern in include for f in root.glob(pattern) if f.is_file()
}
files["build/thames/rr"] = root / "build/thames/rr"
sums = []
with ZipFile(dest.with_suffix(".part"), "w", compression=ZIP_DEFLATED, compresslevel=5) as z:

    def put(path, body, executable=False):
        info = ZipInfo("Thames/" + path, (2027, 1, 1, 0, 0, 0))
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
exec ./studies/thames/stills.sh
""",
        True,
    )
    put(
        "View.sh",
        b"""#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec ./studies/thames/view.sh "$@"
""",
        True,
    )
    put(
        "Film.sh",
        b'#!/usr/bin/env bash\nset -euo pipefail\ncd "$(dirname "$0")"\nexec python3 studies/thames/film.py\n',
        True,
    )
    put(
        "README.txt",
        b"Two Bridges | Canal Court. Unzip and run ./View.sh on a Linux desktop with SDL3, libcrypto.so.3 and OpenGL 3.3. R pauses and restarts the camera; E changes the period. ./Render.sh makes 4 images and one linear EXR; ./Film.sh renders the MP4 with Python and FFmpeg. See studies/thames/README.md for controls, dependencies and limits. The reference movie and finished renders are separate.\n",
    )
    put("SHA256SUMS", ("\n".join(sums) + "\n").encode())
dest.with_suffix(".part").replace(dest)
print(dest, dest.stat().st_size)
