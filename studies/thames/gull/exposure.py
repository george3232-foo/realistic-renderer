"""Render an identical pose and aperture with two exposure durations."""

from route import *
import subprocess, shutil
from PIL import Image, ImageDraw

os.chdir(ROOT)
args = [
    "build/thames/rr",
    "film",
    "--root",
    str(SITE),
    "--scene",
    "thames",
    "--preview",
    "--optics",
    "--width",
    "1920",
    "--height",
    "1080",
    "--first",
    "249",
    "--frames",
    "1",
    "--fps",
    "30",
    "--spp",
    "20",
    "--aperture",
    ".006",
    "--focus",
    "18",
]
if shutil.which("prime-run") and os.environ.get("THAMES_GPU", "auto") != "default":
    args.insert(0, "prime-run")
imgs = []
scores = []
for angle in (0, 228):
    rgb = subprocess.check_output([*args, "--shutter", str(angle)])
    img = Image.frombytes("RGB", (1920, 1080), rgb)
    imgs.append(img)
    lum = np.asarray(img.convert("L"), float)
    scores.append(float(np.mean(np.diff(lum, axis=0) ** 2) + np.mean(np.diff(lum, axis=1) ** 2)))
err = np.abs(np.array(imgs[0], float) - np.array(imgs[1], float))
report = dict(
    frame=249,
    shutter_degrees=[0, 228],
    mean_abs_difference=float(err.mean()),
    gradient_energy=scores,
)
print(report)
assert err.mean() > 1 and scores[1] < scores[0]
(E / "blur.json").write_text(json.dumps(report, indent=2) + "\n")
for i, img in enumerate(imgs):
    img.save(RUN / ("blur%d.png" % i))
