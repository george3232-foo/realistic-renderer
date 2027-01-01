"""Decode the delivered streams and check native linear/display parity."""

from pathlib import Path
import json, hashlib, sys, subprocess
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "tests"))
from metrics import exr, display

out = root / "dist/thames"
e = root / "evidence/thames"
film = out / "Two-Bridges.mp4"


def read(p):
    return json.loads(p.read_text())


def run(*argv):
    return subprocess.check_output(argv)


info = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-of", "json", film))
v, a = info["streams"]
assert (v["width"], v["height"], v["avg_frame_rate"], v["codec_name"]) == (
    1920,
    1080,
    "30/1",
    "h264",
)
assert a["codec_name"] == "aac" and a["channels"] == 2 and a["sample_rate"] == "48000"
assert (
    abs(float(v["duration"]) - 1048 / 30) < 0.001 and abs(float(a["duration"]) - 1048 / 30) < 0.001
)
assert v["start_time"] == a["start_time"] == "0.000000"
pts = np.array(
    json.loads(
        run(
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "packet=pts_time",
            "-of",
            "json",
            film,
        )
    )["packets"],
    dtype=object,
)
err = np.abs(np.sort([float(p["pts_time"]) for p in pts]) - np.arange(1048) / 30)
assert err.max() < 0.000001
frames = np.frombuffer(
    run(
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-i",
        film,
        "-vf",
        "scale=192:108",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ),
    np.uint8,
).reshape((1048, 108, 192, 3))
changes = np.abs(np.diff(frames.astype("i2"), axis=0)).mean((1, 2, 3))
std = frames.std((1, 2, 3))
assert changes.min() > 0.15 and std.min() > 8
sound = np.frombuffer(
    run("ffmpeg", "-v", "error", "-xerror", "-i", film, "-vn", "-f", "f32le", "-"), "<f4"
).reshape(-1, 2)
assert np.isfinite(sound).all() and 0.12 < abs(sound).max() < 1 and len(sound) >= int(48000 * 34.92)
cap = read(out / "Old-Bridge.json")
meta = read(e / "film.json")
assert (
    meta["rendered"] == 1048
    and meta["skipped"] == 0
    and meta["gpu_bytes_including_pbos"] < 320 * 1048576
)
assert (
    cap["mirror"] == 1
    and cap["dynamic_map"] == 1
    and cap["static_maps"] == 2
    and cap["rejected_degenerate"] == 0
)
assert cap["static_uploads_after_load"] == 0 and cap["peak_bytes"] < 320 * 1048576
assert (
    cap["asset_sha256"]
    == hashlib.sha256((root / "assets/generated/thames.glb").read_bytes()).hexdigest()
)
for name in ["Old-Bridge", "Derricks", "New-Bridge", "Upstream"]:
    image = Image.open(out / (name + ".png"))
    assert image.size == (1920, 1080)
    assert read(out / (name + ".json"))["asset_sha256"] == cap["asset_sha256"]
    if name == "Old-Bridge":
        hdr = exr(out / (name + ".exr"))
        assert np.isfinite(hdr).all() and hdr.min() >= 0
        delta = np.abs(display(hdr) - np.asarray(image))
        assert delta.max() <= 1
    image.resize((1152, 648), Image.Resampling.LANCZOS).save(
        out / (name + ".jpg"), quality=91, subsampling=0
    )
    assert (out / (name + ".jpg")).stat().st_size < 1048576
summary = dict(
    frames=len(frames),
    dimensions=[v["width"], v["height"]],
    fps=v["avg_frame_rate"],
    duration_s=float(v["duration"]),
    bytes=film.stat().st_size,
    worst_pts_error_us=round(err.max() * 1e6, 4),
    audio_peak=float(abs(sound).max()),
    minimum_spatial_std=float(std.min()),
    min_frame_change=float(changes.min()),
    largest_transitions=[int(i + 1) for i in np.argsort(-changes)[:6]],
    midcut_change=float(changes[523]),
    linear_range=[float(hdr.min()), float(hdr.max())],
    max_png_error=int(delta.max()),
    bands_rgb={
        str(i): [v.mean((0, 1)).round(1).tolist() for v in (frames[i, :26], frames[i, 74:])]
        for i in [0, 150, 330, 530, 970]
    },
)
print(summary)
(e / "verification.json").write_text(json.dumps(summary, indent=2) + "\n")
