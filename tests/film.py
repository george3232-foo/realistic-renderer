#!/usr/bin/env python3
"""Interruptible 48-frame acceptance job. Compare re-rendered pixels, hashes and independent CPU transform."""
import argparse, pathlib, json, hashlib, subprocess, numpy as np, sys, shutil
from PIL import Image
from metrics import exr, display

P = pathlib.Path(__file__).resolve().parents[1]
a = argparse.ArgumentParser()
a.add_argument("--bin", default=P / "build/linux-release/rr")
a.add_argument("--dir", type=pathlib.Path, default=P / "runs/sequence")
a.add_argument("--spp", default="8")
a.add_argument("--size", type=int, default=1280)
a = a.parse_args()
base = [
    str(a.bin),
    "film",
    "--out",
    str(a.dir),
    "--width",
    str(a.size),
    "--height",
    str(a.size * 9 // 16),
    "--start",
    "16",
    "--fps",
    "24",
    "--spp",
    str(a.spp),
    "--shutter",
    "180",
    "--focus",
    "2.15",
    "--aperture",
    "0.006",
]
metrics = []


def part(first, count):
    subprocess.run(base + ["--first", str(first), "--frames", str(count)], check=True, cwd=P)
    metrics.append(json.loads((a.dir / "last-run.json").read_text()))


def hashes():
    return {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest()
        for ext in ["*.png", "*.exr"]
        for f in sorted(a.dir.glob(ext))
    }


part(0, 17)
before = hashes()
part(0, 48)
full = hashes()
assert len(full) == 96 and all(full[k] == v for k, v in before.items())
part(0, 48)
assert metrics[-1]["skipped"] == 48
# Recompute the overlap around the restart point, with fresh camera, mirror, PBO and timestamp state.
for i in [0, 16, 17, 23, 47]:
    f = a.dir / f"frame-{i:06}.json"
    f.unlink()
part(0, 48)
assert metrics[-1]["rendered"] == 5 and hashes() == full
bad = subprocess.run(
    [("23" if x == "24" else x) for x in base] + ["--frames", "1"],
    cwd=P,
    capture_output=True,
    text=True,
)
assert bad.returncode and "configuration changed" in bad.stderr
# Reference transform is evaluated in float64. Test every pixel, including HDR highlights.
maximum = 0
changed = 0
per_frame = []
peak = 0.0
black = 1e6
for i in range(48):
    f = a.dir / f"frame-{i:06}"
    linear = exr(f.with_suffix(".exr"))
    assert np.isfinite(linear).all()
    peak = max(peak, float(linear.max()))
    black = min(black, float(linear.min()))
    d = abs(display(linear) - np.array(Image.open(f.with_suffix(".png"))).astype("i2"))
    maximum = max(maximum, int(d.max()))
    per_frame.append(int(np.any(d > 0, axis=-1).sum()))
    changed += per_frame[-1]
proof = {
    "manifest": json.loads((a.dir / "manifest.json").read_text()),
    "jobs": metrics,
    "restart_identical": True,
    "recomputed_frames": [0, 16, 17, 23, 47],
    "rejects_wrong_fps": True,
    "peak_hdr": peak,
    "min_hdr": black,
    "max_display_error": maximum,
    "per_frame_changed": per_frame,
    "max_frame_changed_fraction": max(per_frame) / (a.size * (a.size * 9 // 16)),
    "changed_pixels_vs_cpu": changed,
    "checked_pixels": a.size * (a.size * 9 // 16) * 48,
    "sha256": full,
}
print({k: v for k, v in proof.items() if k not in ["sha256", "manifest", "jobs"]})
(P / "evidence/film").mkdir(exist_ok=True, parents=True)
(P / "evidence/film/resume.json").write_text(json.dumps(proof, indent=2) + "\n")
assert maximum <= 1 and proof["max_frame_changed_fraction"] <= 0.001
