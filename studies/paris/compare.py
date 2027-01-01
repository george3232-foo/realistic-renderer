"""Equal-scale comparison outside the renderer; the reference stays local."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys, shutil

D = Path(__file__).resolve().parents[2] / "dist/paris"
src = Path(sys.argv[1]) if len(sys.argv) > 1 else D / "Reference.jpg"
if src.resolve() != (D / "Reference.jpg").resolve():
    shutil.copyfile(src, D / "Reference.jpg")
ref = Image.open(D / "Reference.jpg").convert("RGB")
res = Image.open(D / "Paris.png").convert("RGB")
assert ref.size == res.size == (1045, 1568)
sheet = Image.new("RGB", (2162, 1672), "#171716")
draw = ImageDraw.Draw(sheet)
fonts = Path("/usr/share/fonts/truetype/lato")
title = ImageFont.truetype(str(fonts / "Lato-Bold.ttf"), 29)
small = ImageFont.truetype(str(fonts / "Lato-Regular.ttf"), 23)
for x, im, who, note in [
    (24, ref, "Reference photograph", "Paris  /  1045 × 1568"),
    (1093, res, "Native render", "Canal Court  /  Intel UHD 630"),
]:
    draw.text((x, 39), who, font=title, fill="#f9f3e7", anchor="lm")
    draw.text((x + 1045, 39), note, font=small, fill="#cac1b2", anchor="rm")
    sheet.paste(im, (x, 80))
sheet.save(D / "Comparison.png")
for name, im in [("Paris-preview", res), ("Comparison-preview", sheet)]:
    copy = im.copy()
    copy.thumbnail((1480, 1568), Image.Resampling.LANCZOS)
    for q in (94, 90, 85, 80):
        dst = D / (name + ".jpg")
        copy.save(dst, quality=q, optimize=True)
        if dst.stat().st_size <= 890000:
            break
    assert dst.stat().st_size <= 890000
shutil.copyfile(Path(__file__).with_name("compare.html"), D / "compare.html")
