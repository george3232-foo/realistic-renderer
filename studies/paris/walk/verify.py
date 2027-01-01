"""Probe and decode both MP4 tracks. Compare video movement and footfall timing."""

from pathlib import Path
import json, subprocess, hashlib
import numpy as np

root = Path(__file__).resolve().parents[3]
e = root / "evidence/paris/walk"
movie = root / "dist/paris/Paris-Walk.mp4"
data = json.loads((e / "film.json").read_text())


def run(*arg):
    return subprocess.check_output(arg)


probe = json.loads(
    run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", movie)
)
v, a = probe["streams"]
assert v["codec_name"] == "h264" and (v["width"], v["height"]) == (960, 1440)
assert int(v["nb_frames"]) == data["frames"] and v["avg_frame_rate"] == "30/1"
assert a["channels"] == 2 and int(a["sample_rate"]) == 48000
assert abs(float(v["duration"]) - float(a["duration"])) < 0.002
assert abs(float(v["start_time"]) - float(a["start_time"])) < 0.002
assert abs(float(v["duration"]) - data["duration_s"]) < 0.002
rgb = run(
    "ffmpeg",
    "-v",
    "error",
    "-i",
    movie,
    "-vf",
    "scale=160:240",
    "-f",
    "rawvideo",
    "-pix_fmt",
    "gray",
    "pipe:1",
)
grey = np.frombuffer(rgb, np.uint8).reshape(data["frames"], 240, 160)
assert grey.std(axis=(1, 2)).min() > 25
change = np.abs(np.diff(grey.astype("f"), axis=0)).mean(axis=(1, 2))
assert np.count_nonzero(change[30:-30] > 0.08) > 290
pcm = run("ffmpeg", "-v", "error", "-i", movie, "-vn", "-f", "f32le", "pipe:1")
signal = np.frombuffer(pcm, "<f4").reshape(-1, 2).mean(1)
# Compare the decoded waveform to the deterministic master around each contact.
# An amplitude threshold alone can trigger on the quiet air bed before an impact.
import tempfile, wave
from scipy.signal import correlate
from render import sound

with tempfile.TemporaryDirectory() as scratch:
    src = Path(scratch) / "reference.wav"
    sound(src, data)
    with wave.open(str(src), "rb") as reference:
        original = (
            np.frombuffer(reference.readframes(reference.getnframes()), dtype="<i2")
            .reshape(-1, 2)
            .mean(1)
            / 32768
        )
lags = []
quality = []
for t in data["step_times_s"]:
    k = round(t * 48000)
    expected = original[k : k + 4800]
    around = signal[k - 2400 : k + 7200]
    corr = correlate(around, expected, mode="valid", method="fft")
    offset = int(corr.argmax())
    found = around[offset : offset + len(expected)]
    lags.append(offset - 2400)
    quality.append(float(np.corrcoef(expected, found)[0, 1]))
assert max(map(abs, lags)) < 48 and min(quality) > 0.95, (lags, quality)
report = dict(
    file=movie.name,
    sha256=hashlib.sha256(movie.read_bytes()).hexdigest(),
    bytes=movie.stat().st_size,
    duration_s=float(v["duration"]),
    dimensions=[v["width"], v["height"]],
    fps=v["avg_frame_rate"],
    frames=len(grey),
    video=v["codec_name"],
    audio=a["codec_name"],
    audio_hz=a["sample_rate"],
    contact_lags_samples=lags,
    minimum_contact_correlation=min(quality),
    mean_abs_change=float(change.mean()),
    max_abs_change=float(change.max()),
)
(e / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
print(report)
