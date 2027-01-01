"""Metre-scale, Y-up geometry and instancing for the river study."""

from pathlib import Path
from math import pi, sin, cos, sqrt, hypot, atan2, radians
import sys, random, io, json, hashlib, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from geometry import Build

OUT = ROOT / "assets/generated"
TILE = ROOT / "studies/thames"
B = Build()
R = random.Random(1829)
V = np.array


def tex(image):
    buf = io.BytesIO()
    image.save(buf, format="PNG", compress_level=3)
    return B.texture(buf.getvalue())


def sky(path):
    # Retain the cloud hemisphere. The material is stored as sRGB for correct GL filtering.
    raw = path.read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == "3061c00a16ecae748e84fd6c44c04804f539c118bb66325db858bad87b11bf88"
    )
    s = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            path,
            "-vf",
            "crop=4096:1024:0:0",
            "-pix_fmt",
            "gbrpf32le",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    cloud = np.frombuffer(s, "<f").reshape((3, 1024, 4096))[[2, 0, 1]].transpose(1, 2, 0)
    c = cloud * np.array([1.18, 1.02, 0.88], np.float32)
    c = c / (0.48 + c) * 0.91
    c = c * 0.86 + c.mean(2)[:, :, None] * 0.14
    Image.fromarray(np.uint8(np.clip(255 * (c ** (1 / 2.2)), 0, 255))).resize(
        (3072, 768), Image.Resampling.LANCZOS
    ).save(TILE / "clouds.jpg", quality=97, subsampling=0)


def grain():
    rng = np.random.default_rng(4832)

    def fbm(widths):
        n = np.zeros((1024, 1024), "f")
        for w, weight in widths:
            a = rng.normal(0, 1, (w, w)).astype("f")
            n += (
                np.asarray(Image.fromarray(a).resize((1024, 1024), Image.Resampling.BICUBIC))
                * weight
            )
        return n

    fine = fbm([(1024, 0.8), (512, 0.54), (256, 0.28), (128, 0.27), (64, 0.18)])
    broad = fbm([(210, 0.18), (97, 0.27), (40, 0.43), (16, 0.49), (8, 0.54), (4, 0.31)])
    pits = fbm(
        [(1024, 0.38), (440, 0.23), (270, 0.22), (120, 0.26), (72, 0.15), (32, 0.34), (14, 0.41)]
    )
    texel = np.stack([fine, broad, pits], axis=2)
    return tex(Image.fromarray(np.uint8(np.clip(185 + texel * 32, 0, 255))))


def materials():
    mineral = grain()
    atmos = tex(Image.open(TILE / "clouds.jpg"))
    lab = Image.new("RGB", (512, 512), (225, 218, 198))
    dr = ImageDraw.Draw(lab)
    for y, sz, label in [(99, 79, "TRINITY"), (213, 78, "H. W."), (311, 91, "1800.")]:
        dr.text(
            (256, y),
            label,
            (42, 38, 29),
            font=ImageFont.truetype("LiberationSerif-Regular.ttf", sz),
            anchor="mm",
        )
    dr.line((137, 378, 375, 378), fill="#392d22", width=6)
    dr.line((256, 456, 256, 387), fill="#392d22", width=5)
    dr.line([(220, 427), (256, 387), (292, 427)], fill="#392d22", width=5)
    dial = tex(lab)
    for name in (
        "Granite",
        "Ochre",
        "Vault",
        "OldVault",
        "Ashlar",
        "Timber",
        "Brick",
        "Pane",
        "Slate",
        "Iron",
        "Cloth",
        "Hull",
        "Dial",
        "Canvas",
        "Copper",
        "Coping",
        "Basalt",
        "Stone",
        "Stucco",
        "water",
    ):
        B.mat(name, [1, 1, 1])
        m = B.j["materials"][-1]
        m["doubleSided"] = name in ("Canvas", "Dial", "Cloth")
        m["pbrMetallicRoughness"]["baseColorTexture"] = (
            atmos if name == "water" else dial if name == "Dial" else mineral
        )


# Flat quads plus explicitly smoothed profiles. Vertices stay compact during authoring.
def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def length(a):
    return sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def norm(a):
    return mul(a, 1 / max(1e-18, length(a)))


def tone(col, t):
    return tuple(min(0.999, max(0.001, c * t)) for c in col)


def hexcol(s):
    return tuple((int(s[i : i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4))


PINE = (0.234, 0.114, 0.049)
OAK = (0.149, 0.074, 0.033)
DARK = (0.049, 0.033, 0.021)
FE = (0.054, 0.057, 0.055)
BRASS = (0.48, 0.236, 0.064)
WHITE = (0.64, 0.587, 0.49)
LIME = (0.44, 0.39, 0.31)
GREY = (0.324, 0.31, 0.293)
ROOF = (0.078, 0.085, 0.093)
BLUE = (0.052, 0.078, 0.113)
CLEAN = (0.505, 0.463, 0.432)
AGE = (0.432, 0.349, 0.241)
WET = (0.205, 0.182, 0.13)
BED = (0.131, 0.113, 0.085)


def group(name, pos, yaw=0, scale=(1, 1, 1)):
    B.instance(name, tuple(map(float, pos)), radians(yaw), tuple(map(float, scale)))


class G:
    def __init__(self, name, off=(0.0, 0.0, 0.0)):
        self.name, self.off = name, off

    def place(self, p, yaw=0, scale=(1, 1, 1)):
        group(self.name, p, yaw, scale)

    def face(self, points, m, c, uv=None, normal=None, extra=(0.0, 0.0), flip=False):
        p = points
        u = sub(p[1], p[0])
        v = sub(p[-1], p[0])
        t = norm(u)
        if uv is None:
            w = length(u)
            h = length(v)
            uv = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
        if normal is None:
            n = norm(cross(u, v))
            normal = [mul(n, -1) if flip else n] * len(p)
        verts, ids = B.group(self.name, m)
        k = len(verts)
        for i, a in enumerate(p):
            n = normal[i]
            tan = norm(cross(cross(n, t), n))
            pp = add(a, self.off)
            verts.append((*pp, *n, *tan, 1.0, *uv[i], *extra, *c, 1.0))
        ids.extend((k, k + 2, k + 1) if flip else (k, k + 1, k + 2))
        if len(p) == 4:
            ids.extend((k, k + 3, k + 2) if flip else (k, k + 2, k + 3))

    def box(self, x, y, z, w, h, d, m, c, sides=(0, 1, 2, 3, 4, 5)):
        a = x - w / 2
        b = x + w / 2
        l = y - h / 2
        u = y + h / 2
        s = z - d / 2
        t = z + d / 2
        p = ((a, l, s), (b, l, s), (b, u, s), (a, u, s), (a, l, t), (b, l, t), (b, u, t), (a, u, t))
        for i in sides:
            poly = (
                (5, 1, 2, 6),
                (0, 4, 7, 3),
                (7, 6, 2, 3),
                (0, 1, 5, 4),
                (4, 5, 6, 7),
                (1, 0, 3, 2),
            )[i]
            self.face([p[j] for j in poly], m, c)

    def beam(self, a, b, width, m, c, h=None, axis=None):
        direction = norm(sub(b, a))
        h = width if h is None else h
        if axis is None:
            axis = (0, 1, 0) if abs(direction[1]) < 0.98 else (0, 0, 1)
        x = mul(norm(cross(direction, axis)), width / 2)
        y = mul(norm(cross(direction, x)), h / 2)
        q = [add(x, y), sub(y, x), mul(add(x, y), -1), sub(x, y)]
        l = [add(a, v) for v in q]
        r = [add(b, v) for v in q]
        self.face(l[::-1], m, c)
        self.face(r, m, c)
        for i in range(4):
            self.face([l[i - 1], l[i], r[i], r[i - 1]], m, c)

    def turn(self, x, z, prof, m, c, n=12, ratio=1.0, caps=True, smooth=True):
        ring = [(cos(i * 2 * pi / n), sin(i * 2 * pi / n)) for i in range(n)]

        def layer(r, y):
            return [(x + r * a, y, z + r * b * ratio) for a, b in ring]

        for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
            lo = layer(r0, y0)
            hi = layer(r1, y1)
            ns = [norm((a * (y1 - y0), r0 - r1, b * (y1 - y0) / ratio)) for a, b in ring]
            for j in range(n):
                self.face(
                    [lo[j], lo[j - 1], hi[j - 1], hi[j]],
                    m,
                    c,
                    normal=[ns[j], ns[j - 1], ns[j - 1], ns[j]] if smooth else None,
                )
        if caps:
            for i in [0, -1]:
                p = layer(*prof[i])
                for j in range(2, n):
                    self.face([p[0], p[j - 1], p[j]], m, c, flip=i == -1)

    def post(self, x, y, z, r, h, m, c, n=10):
        self.turn(x, z, [(r, y), (r, y + h)], m, c, n)

    def oval(self, p, r, m, c, n=8, rows=5):
        x, y, z = p
        a, b, d = r
        self.turn(
            x,
            z,
            [(a * cos(k), y + b * sin(k)) for k in np.linspace(-1.5, 1.5, rows + 1)],
            m,
            c,
            n,
            d / a,
        )


def place_all(parts, loc, angle=0, scale=(1, 1, 1)):
    for p in parts:
        p.place(loc, angle, scale)
