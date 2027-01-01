"""Equal-scale photographic reference and renderer output. No filters or colour edits."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys, shutil

D = Path(__file__).resolve().parents[2] / "dist/riad"
ref = Path(sys.argv[1]) if len(sys.argv) > 1 else D / "study-s.jpg"
if ref.resolve() != (D / "study-s.jpg").resolve():
    shutil.copyfile(ref, D / "study-s.jpg")
if not (D / "study-s.jpg").is_file():
    raise SystemExit("Supply the path to the small reference JPEG.")
photo = Image.open(D / "study-s.jpg").convert("RGB")
render = Image.open(D / "Riad.png").convert("RGB")
assert photo.size == (630, 419) and render.size == (1890, 1257)
canvas = Image.new("RGB", (1318, 489), "#171817")
draw = ImageDraw.Draw(canvas)
fonts = Path("/usr/share/fonts/truetype/lato")
label = ImageFont.truetype(str(fonts / "Lato-Bold.ttf"), 18)
text = ImageFont.truetype(str(fonts / "Lato-Regular.ttf"), 14)
for x, im, title, meta in [
    (20, photo, "Reference photograph", "study-s.jpg"),
    (668, render, "Our 3D render", "Canal Court  /  Intel UHD 630"),
]:
    draw.text((x, 25), title, fill="#f2ede4", font=label, anchor="lm")
    draw.text((x + 630, 26), meta, fill="#c7bdac", font=text, anchor="rm")
    canvas.paste(im.resize(photo.size, Image.Resampling.LANCZOS), (x, 50))
canvas.save(D / "Comparison.png")
shutil.copyfile(Path(__file__).with_name("compare.html"), D / "compare.html")
