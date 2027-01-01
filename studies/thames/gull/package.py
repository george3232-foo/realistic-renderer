"""A compact Linux replay, with its own flight table and prebuilt native engine."""

from route import ROOT, OUT, SITE, E
from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path
import hashlib

bundle = OUT / "Gulls-Eye-Linux.zip"
items = [
    "build/thames/rr",
    "assets/generated/thames.glb",
    "spec/targets.json",
    "spec/dependencies.json",
]
for pattern in (
    "shaders/*",
    "third_party/notices/*",
    "studies/thames/gull/*.py",
    "studies/thames/gull/*.md",
):
    items.extend(str(p.relative_to(ROOT)) for p in ROOT.glob(pattern) if p.is_file())
sums = []
with ZipFile(bundle.with_suffix(".part"), "w", ZIP_DEFLATED) as z:
    for name in sorted(items + ["spec/thames.json", "View.sh"]):
        src = SITE / name if name == "spec/thames.json" else ROOT / name
        if name == "View.sh":
            src = Path(__file__).with_name("Play.sh")
        z.write(src, "Gull/" + name)
        sums.append(hashlib.sha256(src.read_bytes()).hexdigest() + "  " + name)
    z.writestr("Gull/SHA256SUMS", "\n".join(sums) + "\n")
bundle.with_suffix(".part").replace(bundle)
print(bundle, bundle.stat().st_size)
