#!/usr/bin/env python3
"""Create a relocatable native viewer plus command line tools, and a separate offline source archive."""
from pathlib import Path
import io, hashlib, zipfile, os, stat

P = Path(__file__).resolve().parents[1]
D = P / "dist"
D.mkdir(exist_ok=True)


def package(name, members, extra):
    target = D / (name + ".zip")
    hashes = []
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as out:

        def add(where, content, executable=False):
            info = zipfile.ZipInfo("CanalCourt/" + where, (2026, 12, 31, 0, 0, 0))
            info.external_attr = (0o100755 if executable else 0o100644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            out.writestr(info, content)
            hashes.append(hashlib.sha256(content).hexdigest() + "  " + where)

        for where, value in extra.items():
            add(where, value.encode(), where.endswith(".sh"))
        for where, file in sorted(members.items()):
            add(where, file.read_bytes(), os.access(file, os.X_OK))
        add("SHA256SUMS", ("\n".join(hashes) + "\n").encode())
    print(target, target.stat().st_size)


def collect(*paths):
    return {
        str(f.relative_to(P)): f
        for glob in paths
        for f in P.glob(glob)
        if f.is_file() and "__pycache__" not in str(f)
    }


common = collect(
    "spec/*",
    "shaders/*",
    "third_party/README.md",
    "third_party/notices/*",
    "third_party/glad/LICENSE",
    "docs/USAGE.md",
)
launch = """#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec ./rr view --root "$PWD" "$@"
"""
package(
    "CanalCourt-Linux-x86_64",
    common | collect("assets/generated/*") | {"rr": P / "build/linux-release/rr"},
    {
        "Play.sh": launch,
        "README.txt": "Linux x86-64, SDL 3.4, libcrypto.so.3 and a desktop GL 3.3 Core device. Run ./Play.sh or ./Play.sh --tour. For the CLI: ./rr capture --root . --out photo --planar --spp 8. See docs/USAGE.md.\n",
    },
)
package(
    "CanalCourt-source-offline",
    common
    | collect(
        "CMake*",
        "README.md",
        "BUILD_PROMPT.md",
        "RENDER_PLAN.pdf",
        ".clang-format",
        ".gitignore",
        "src/*",
        "start.sh",
        "tools/*",
        "tests/*",
        "third_party/**/*",
        "docs/*",
        ".deps/*.src",
        "assets/fixtures/**/*",
        "assets/scans/*",
        "evidence/m0/*",
        "evidence/*json",
        "evidence/visual/**/*",
        "evidence/performance/*.json",
        "evidence/tests/*.json",
        "evidence/film/*.jpg",
        "evidence/performance/*/*",
        "evidence/tests/*.log",
        "evidence/tests/before/*",
        "evidence/film/*.json",
    ),
    {
        "BUILD.txt": "On the verified Kali environment: ./tools/build.sh && ./start.sh. This archive includes locked archives and sample GLBs. Python, NumPy, SciPy, Pillow, CMake, Make, OpenSSL development files, g++, SDL 3 runtime and desktop GL are host prerequisites.\n"
    },
)
