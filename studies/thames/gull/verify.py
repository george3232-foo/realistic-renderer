"""Decode the delivered streams and check timing, movement and sound."""

from pathlib import Path
import json, hashlib, sys, subprocess
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "tests"))


out = root / "dist/thames"
e = root / "evidence/thames/gull"
film = out / "Gulls-Eye.mp4"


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
meta = read(e / "film.json")
assert (
    meta["rendered"] == 1048
    and meta["skipped"] == 0
    and meta["gpu_bytes_including_pbos"] < 320 * 1048576
)
assert changes.argmax() == 523
summary = dict(
    frames=len(frames),
    duration=float(v["duration"]),
    bytes=film.stat().st_size,
    audio_peak=float(abs(sound).max()),
    largest_transition=int(changes.argmax() + 1),
    minimum_frame_change=float(changes.min()),
    max_pts_error_us=float(err.max() * 1e6),
    sha256=hashlib.sha256(film.read_bytes()).hexdigest(),
)
print(summary)
(e / "verified.json").write_text(json.dumps(summary, indent=2) + "\n")
