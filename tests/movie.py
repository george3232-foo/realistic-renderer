#!/usr/bin/env python3
"""Verify optical and temporal consistency of the delivered walk and save a small contact sheet."""
import json, subprocess, pathlib, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont

P = pathlib.Path(__file__).resolve().parents[1]
p = P / "dist/Canal-Court.mp4"
cmd = [
    "ffprobe",
    "-v",
    "error",
    "-show_entries",
    "stream=width,height,duration,r_frame_rate,codec_name,nb_frames,pix_fmt,color_space",
    "-of",
    "json",
    p,
]
s = json.loads(subprocess.check_output(cmd))["streams"]
assert len(s) == 1
s = s[0]
assert (
    int(s["nb_frames"]) == 900
    and (s["width"], s["height"]) == (1280, 720)
    and s["r_frame_rate"] == "30/1"
    and float(s["duration"]) == 30
)
b = subprocess.check_output(
    [
        "ffmpeg",
        "-v",
        "error",
        "-threads",
        "2",
        "-i",
        p,
        "-filter_threads",
        "2",
        "-vf",
        "scale=256:144",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
)
a = np.frombuffer(b, dtype="uint8").reshape(-1, 144, 256, 3)
assert len(a) == 900
means = a.mean(axis=(1, 2, 3))
diffs = []
for i in range(1, len(a)):
    diffs.append(float(abs(a[i].astype("i2") - a[i - 1]).mean()))
assert means.min() > 5 and means.max() < 240 and min(diffs) > 0
sheet = Image.new("RGB", (4 * 262 + 24, 4 * 178 + 20), "#11232b")
d = ImageDraw.Draw(sheet)
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
for i, t in enumerate([0, 2, 4, 6, 8, 10, 12, 14, 16, 17, 18, 19, 21, 22, 26, 29.96]):
    k = round(30 * t)
    x = 14 + i % 4 * 262
    y = 12 + i // 4 * 178
    sheet.paste(Image.fromarray(a[k]), (x, y))
    d.text((x, y + 148), f"{t:05.2f} s     /     {k:03}", font=f, fill="#dfebdf")
sheet.save(P / "evidence/film/walk.jpg", quality=95)
r = dict(
    stream=s,
    frames=len(a),
    mean_code_range=[means.min(), means.max()],
    mean_frame_difference_min=min(diffs),
    mean_frame_difference_max=max(diffs),
    largest_change_frame=int(np.argmax(diffs) + 1),
)
(P / "evidence/film/walk.json").write_text(json.dumps(r, indent=2) + "\n")
print(r)
