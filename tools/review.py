"""Build annotated review sheets from actual captures."""

import pathlib, json, hashlib
from PIL import Image, ImageDraw, ImageFont, ImageOps

P = pathlib.Path(__file__).resolve().parents[1]
Q = P / "evidence/visual"
Q.mkdir(parents=True, exist_ok=True)


def font(n, bold=False):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans" + ("-Bold" if bold else "") + ".ttf", n
    )


def board(dest, title, subtitle, items, cols=2, size=(606, 341), gap=16):
    w, h = size
    rows = (len(items) + cols - 1) // cols
    W = 2 * 32 + cols * w + (cols - 1) * gap
    H = 123 + rows * (h + 55) + 22
    page = Image.new("RGB", (W, H), "#101e23")
    d = ImageDraw.Draw(page)
    d.text((32, 24), title, font=font(30, True), fill="#fcf1d6")
    d.text((32, 73), subtitle, font=font(17), fill="#a9c9c7")
    for i, (f, txt) in enumerate(items):
        x = 32 + i % cols * (w + gap)
        y = 123 + i // cols * (h + 55)
        im = Image.open(f).convert("RGB")
        im.thumbnail((w, h), Image.Resampling.LANCZOS)
        page.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))
        d.text((x, y + h + 10), txt, font=font(16), fill="#e2eceb")
    page.save(Q / dest, quality=94, subsampling=0)


S = P / "build/linux-release/settle"
B = P / "build/linux-release/lighting"
R = P / "runs/path-guides"
C = P / "build/linux-release/cards"
names = [
    "Pool approach",
    "Arcade and shaded wall",
    "Door closed",
    "Rear chamber",
    "Reverse view",
    "Western edge",
]
board(
    "Canal-Court.jpg",
    "Canal Court   /   Six views",
    "Intel UHD 630    ·    1280 × 720 source    ·    Eight samples at rest    ·    Planar reflection when visible",
    [(S / (k + ".png"), f"{k}     {n}") for k, n in zip("ABCDEF", names)],
)
board(
    "inspection.jpg",
    "Canal Court   /   Geometry and light",
    "Camera cuts at the entrance, the pool edge and under the portico",
    [
        (B / (k + ".png"), n)
        for k, n in [
            ("door-0", "0°    Closed"),
            ("door-45", "45°    Mid-swing"),
            ("door-90", "90°    Open"),
            ("inside", "Reverse from the rear bay"),
            ("soffit", "Looking up at the soffit"),
            ("west", "Side arcade"),
        ]
    ]
    + [(R / "gl-pool.png", "Low reflection"), (R / "gl-edge.png", "Coping and waterline")],
    size=(512, 288),
)
board(
    "lighting-guides.jpg",
    "Canal Court   /   Bake and lighting review",
    "Left: 32-sample CPU diffuse reference.    Right: eight-sample GL output with specular, lamp fill, haze and moving water.",
    [
        (R / (prefix + k + ".png"), k + "   " + n)
        for k in [*"ABCDEF", "edge", "pool", "hinge"]
        for prefix, n in [("ref-", "CPU"), ("gl-", "OpenGL")]
    ],
    size=(458, 258),
)
board(
    "fixtures.jpg",
    "Calibration   /   Materials and normals",
    "Khronos glTF samples by Ed Mackey, Analytical Graphics, Inc.  ·  CC BY 4.0  ·  See third_party/README.md",
    [
        (C / (name + ".png"), name)
        for name in ["chart", "MetalRoughSpheres", "AlphaBlendModeTest", "NormalTangentMirrorTest"]
    ],
)
