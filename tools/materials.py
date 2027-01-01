"""Process CC0 field scans to normalized material maps. Keep texel density in the geometry recipe."""

from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, zoom, distance_transform_edt, map_coordinates
from math import pi, sin, cos
import random, io
from finishes import png, srgb

SRC = Path(__file__).resolve().parents[1] / "assets/scans"


def scan(asset, channel="Diffuse", size=1024):
    img = Image.open(SRC / (asset + "_" + channel + ".jpg")).convert("RGB")
    if size != 1024:
        img = img.resize((size, size), Image.Resampling.LANCZOS)
    return np.asarray(img, dtype="f") / 255


def luminance(rgb):
    return rgb[:, :, 0] * 0.2126 + rgb[:, :, 1] * 0.7152 + rgb[:, :, 2] * 0.0722


def bounded(x):
    return np.clip(x, 0, 1)


def normalmap(h, x, y):
    dx = (np.roll(h, 1, 1) - np.roll(h, -1, 1)) * 0.5 + x
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * 0.5 + y
    normal = np.stack((dx, dy, np.ones_like(h)), 2)
    return normal / np.linalg.norm(normal, axis=-1, keepdims=True) * 0.5 + 0.5


def texture_set(kind, N):
    rng = np.random.default_rng(440 + sum(map(ord, kind)))

    def noise(n, m=None):
        m = m or n
        a = rng.normal(size=(n, m)).astype("f")
        return (
            zoom(a, (N / n, N / m), order=3, mode="grid-wrap", grid_mode=True) if n < N or m < N else a
        )

    y, x = np.mgrid[:N, :N].astype("f") / N
    fine = noise(N)
    mid = noise(63) * 0.6 + noise(146) * 0.36 + noise(341) * 0.28
    cloud = noise(5) * 0.58 + noise(13) * 0.32 + noise(29) * 0.23 + mid * 0.16
    ao = rough = np.ones_like(x)
    metal = np.ones_like(x)
    nx = ny = h = 0.0
    tint = np.array([1.0, 0.99, 0.97], dtype="f")
    rgb = None
    if kind in ("stone", "stucco", "tile", "paint", "wood"):
        src = {
            "stone": "marble_01",
            "stucco": "plastered_wall_04",
            "tile": "grey_tiles",
            "paint": "distressed_painted_planks",
            "wood": "wood_table_001",
        }[kind]
        c = scan(src, size=N)
        value = luminance(c)
        v = (value / np.mean(value)) ** 2.15
        n = scan(src, "nor_gl", N) * 2 - 1
        arm = scan(src, "arm", N)
        ao = bounded(1 - 2.1 * (1 - arm[:, :, 0]))
        textureRoughness = arm[:, :, 1] - arm[:, :, 1].mean()
        nx = n[:, :, 0] - n[:, :, 0].mean()
        ny = -(n[:, :, 1] - n[:, :, 1].mean())
        rough = bounded(0.885 + textureRoughness * 1.67 + 0.057 * cloud)
        if kind in ("stone", "stucco"):
            age = scan("rough_plaster_03", size=N)
            spots = luminance(age) - 0.512
            crack = bounded((-spots - 0.1) * 3.9)
            grain = scan("rough_plaster_03", "nor_gl", N) * 2 - 1
            wear = bounded(0.19 + 0.18 * cloud + 0.34 * crack)
            fac = 1.0 if kind == "stone" else 0.76
            b = (0.8 if kind == "stone" else 0.84) * (
                1 + fac * (v - 1) * 1.06 + (0.34 + wear * 0.74) * spots + 0.047 * cloud + 0.018 * fine
            )
            if kind == "stone":
                # Sparse oxide pits with a dark occluded core on otherwise honed limestone.
                flaw = bounded((-mid - 0.98) * 1.3) * bounded(0.46 - 0.28 * cloud)
                b -= flaw * 0.24
                h = -flaw * 0.64
            else:
                h = mid * 0.046
            nx = nx * 1.3 + grain[:, :, 0] * wear * 0.78
            ny = ny * 1.3 - grain[:, :, 1] * wear * 0.78
            ao *= 1 - crack * 0.28
            b *= 1 - 0.22 * crack
            tint = np.stack((1.0 + spots * 0.045, 0.981 + spots * 0.036, 0.938 + spots * 0.077), axis=2)
        if kind == "tile":
            # 4 x 4 stone modules. The scan's actual joints supply the broad relief.
            u = x * 4
            w = y * 4
            cell = rng.uniform(-1, 1, (4, 4))[w.astype(int), u.astype(int)]
            d = np.minimum(np.abs((u + 0.5) % 1 - 0.5), np.abs((w + 0.5) % 1 - 0.5))
            seam = bounded((d - 0.0032 + 0.00086 * mid) * 170)
            wet = bounded(0.50 + 0.65 * noise(4) + 0.21 * noise(9) + 0.122 * noise(32))
            b = (
                (0.80 * v + 0.135 * cell + 0.064 * cloud + 0.022 * fine)
                * (0.90 - 0.28 * wet)
                * (0.48 + 0.52 * seam)
            )
            rough = (
                bounded(0.91 - 0.57 * wet + 0.093 * cloud + 0.96 * textureRoughness) * seam + 1 - seam
            )
            nx *= 1.38
            ny *= 1.38
            h = 0.085 * mid + 0.13 * cloud + 0.76 * seam
            ao *= 0.64 + 0.36 * seam
            tint = np.stack((1.0 + cell * 0.043, 0.957 + cell * 0.023, 0.876 - cell * 0.037), axis=2)
        if kind == "wood":
            b = 0.49 * v**0.74 + 0.036 * noise(38, 371) + 0.026 * fine
            nx *= 3
            ny *= 3
            h = mid * 0.119 + noise(14, 244) * 0.09
            rough = bounded(0.8 + 0.35 * (1.0 - v) + textureRoughness * 0.61)
        if kind == "paint":
            # Keep variations in the old enamel. Map the exposed wood to warm cedar.
            g = luminance(scan("wood_table_001", size=N))
            g = g / g.mean() - 1
            exposed = bounded((c[:, :, 0] - c[:, :, 1] - 0.054) * 13 + 0.22 * mid + 0.12 * cloud)
            p = bounded(v**1.3 * 0.74 + 0.2 * g + 0.048 * cloud + 0.018 * fine)
            flakes = bounded((noise(21, 147) + 0.68 * mid + 0.4 * fine - 1.68) * 2) * bounded(
                0.29 + 0.29 * cloud
            )
            exposed = bounded(exposed + flakes)
            rgb = (
                np.array([0.035, 0.23, 0.191], dtype="f") * p[:, :, None] * (1 - exposed[:, :, None])
                + np.array([0.285, 0.142, 0.066], dtype="f")
                * exposed[:, :, None]
                * bounded(0.78 + 0.26 * g)[:, :, None]
            )
            rough = bounded(0.67 + 0.15 * exposed + 0.07 * cloud + textureRoughness * 1.4)
            nx *= 0.78
            ny *= 1.4
            h = -exposed * 0.71 + 0.13 * noise(20, 420) + 0.081 * mid
    elif kind == "metal":
        # Brass: rough tarnished islands, threadlike scratches and areas of bright abrasion.
        stain = bounded((cloud + 0.65 * mid + 0.11 * fine - 0.45) * 0.87)
        scratch = np.maximum(noise(400, 9) - 1.02, 0)
        pits = bounded((-mid - 1.6) * 2)
        patina = bounded((noise(14) + 0.62 * cloud + 0.24 * mid - 1.23) * 1.24)
        b = bounded(0.886 - 0.43 * stain - 0.29 * patina + 0.042 * fine - 0.085 * scratch - 0.37 * pits)
        rgb = np.stack(
            [b * (1.0 - 0.82 * patina), b * (0.918 + 0.082 * patina), b * (0.68 + 0.32 * patina)], 2
        )
        rough = bounded(0.55 + 0.28 * stain + 0.08 * mid + 0.21 * patina + 0.07 * scratch)
        metal = 1 - 0.85 * patina - 0.11 * stain
        h = (
            0.041 * mid
            + 0.024 * fine
            - 0.11 * pits
            - 0.026 * scratch
            - 0.083 * patina
            + 0.39 * noise(12)
        )
    elif kind == "bark":
        rgb = bounded(scan("bark_brown_01", size=N) ** 2.1 * 2.3)
        h = 2.8 * luminance(rgb) + 0.15 * mid
        rough = bounded(0.94 + 0.048 * cloud)
    elif kind in ("mosaic", "relief", "inlay"):
        return ceramic(kind, N, rng, x, y, cloud, mid, fine)
    elif kind == "bed":
        u = x * 16
        w = y * 16
        tile = rng.uniform(-1, 1, (16, 16))[w.astype(int), u.astype(int)]
        d = np.minimum(np.abs((u + 0.5) % 1 - 0.5), np.abs((w + 0.5) % 1 - 0.5))
        join = bounded((d - 0.012 + 0.003 * mid) * 52)
        b = (0.70 + 0.079 * tile + 0.072 * cloud + 0.044 * mid + 0.024 * fine) * (0.63 + 0.37 * join)
        h = 0.88 * join + 0.047 * mid + 0.12 * cloud
        rough = 0.66 + 0.15 * tile
    else:
        raise ValueError(kind)
    if rgb is None:
        rgb = bounded(b)[:, :, None] * tint
    return png(srgb(bounded(rgb))), png(normalmap(h, nx, ny)), png(np.stack((ao, rough, metal), axis=2))


def ceramic(kind, N, rng, x, y, cloud, mid, fine):
    """4-fold and 8-fold tile moulds with irregular grout and overglaze variation."""
    frequency = 4 if kind == "mosaic" else 3 if kind == "relief" else 2
    u = x * frequency + 0.0027 * mid + 0.002 * cloud
    v = y * frequency + 0.0024 * fine + 0.002 * cloud

    def motif(q, s):
        a = abs((q + 0.5) % 1 - 0.5)
        b = abs((s + 0.5) % 1 - 0.5)
        return np.minimum(np.maximum(a, b), (a + b) * 0.707107), np.maximum(
            np.maximum(a, b), (a + b) * 0.707107
        )

    r, bound = motif(u, v)
    alt, outer = motif(u + 0.5, v + 0.5)
    if kind == "relief":
        # Recessed eight-pointed stars and fine carved strapwork.
        ring = np.minimum.reduce(
            [abs(r - 0.292), abs(r - 0.228), abs(alt - 0.186), abs(bound - 0.141), abs(alt - 0.265)]
        )
        band = bounded((ring - 0.007) * 70)
        rel = 1 - bounded((r - 0.13) * 52)
        hole = bounded((0.181 - r) * 60) * (1 - rel)
        high = bounded((ring - 0.012) * 26)
        depth = band * 0.815 + 0.185 * high - 0.41 * hole - 0.12 * (alt < 0.12)
        shade = 0.52 + 0.31 * band - 0.09 * hole + 0.035 * cloud + 0.021 * mid
        rgb = shade[:, :, None] * np.array([1, 0.984, 0.94])
        rough = 0.85 + 0.038 * cloud
        ao = bounded(0.39 + 0.65 * band - 0.13 * hole)
        h = depth * 1.85 + 0.077 * mid
    else:
        # Zellij: a large star, satellite stars, interlocking kites and glazed ivory ribbon.
        palette = np.array(
            [
                [0.009, 0.081, 0.079],
                [0.023, 0.296, 0.266],
                [0.021, 0.082, 0.163],
                [0.764, 0.685, 0.492],
                [0.60, 0.292, 0.062],
                [0.139, 0.047, 0.021],
                [0.71, 0.687, 0.585],
            ]
        )
        index = np.where(r < 0.311, 2, 0)
        index[alt < 0.296] = 1
        index[(r < 0.267) & (r > 0.192)] = 6
        index[(alt < 0.25) & (alt > 0.18)] = 3
        index[bound < 0.157] = 4
        index[outer < 0.142] = 2
        index[bound < 0.094] = 1
        index[outer < 0.079] = 4
        seam = np.minimum.reduce(
            [
                abs(r - 0.311),
                abs(alt - 0.296),
                abs(r - 0.267),
                abs(r - 0.192),
                abs(alt - 0.25),
                abs(alt - 0.18),
                abs(bound - 0.157),
                abs(outer - 0.142),
                abs(bound - 0.094),
                abs(outer - 0.079),
            ]
        )
        j = bounded((seam - 0.0038 + 0.0015 * mid) * 146)
        code = palette[index]
        fleck = bounded(0.8 + 0.065 * cloud + 0.043 * mid + 0.018 * fine)
        rgb = (j[:, :, None] * code + (1 - j[:, :, None]) * np.array([0.225, 0.183, 0.142])) * fleck[
            :, :, None
        ]
        ao = 0.64 + 0.36 * j
        rough = bounded(0.93 - 0.48 * j + 0.075 * cloud + 0.055 * mid)
        h = j * 1.23 + 0.031 * mid + 0.2 * cloud
    return (
        png(srgb(bounded(rgb))),
        png(normalmap(h, 0, 0)),
        png(np.stack((ao, rough, np.ones_like(x)), 2)),
    )


def leaf_maps(kind):
    if kind == "flower":
        rgb = scan("periwinkle_plant")
        alpha = scan("periwinkle_plant", "opacity")[:, :, 0]
    else:
        name = "tree_small_02" if kind == "leafy" else "jacaranda_tree"
        rgb = scan(name, "leaves_diff")
        alpha = scan(name, "leaves_alpha")[:, :, 0]
    # Extrude leaf colors into transparent gutters before alpha-aware mip filtering.
    keep = alpha > 0.39
    ids = distance_transform_edt(~keep, return_indices=True, return_distances=False)
    rgb = rgb[tuple(ids)]
    if kind == "flower":
        blossom = (rgb[:, :, 0] > 0.53) & (rgb[:, :, 2] > 0.31)
        rgb[blossom] *= [1.25, 0.62, 0.72]
        rgb[~blossom] *= [0.90, 1.11, 1.13]
    return png(np.dstack((bounded(rgb), alpha)))


def crown_map(fern=False):
    # Assemble open sprays from isolated atlas leaves. Match opacity and spacing at different distances.
    rng = random.Random(143 if fern else 432)
    N = 1024
    im = Image.new("RGBA", (N, N))
    draw = ImageDraw.Draw(im)
    name = "jacaranda_tree" if fern else "tree_small_02"
    rgb = Image.open(SRC / (name + "_leaves_diff.jpg")).convert("RGBA")
    rgb.putalpha(Image.open(SRC / (name + "_leaves_alpha.jpg")).convert("L"))

    def stamp(tile, p, length, angle, light):
        ratio = tile.height / tile.width
        pic = tile.resize((int(length), max(1, int(length * ratio))), Image.Resampling.BILINEAR).rotate(
            -angle * 180 / pi, expand=True, resample=Image.Resampling.BILINEAR
        )
        data = np.asarray(pic, dtype="f")
        data[:, :, :3] *= light
        pic = Image.fromarray(data.clip(0, 255).astype("u1"))
        im.alpha_composite(pic, (round(p[0] - pic.width * 0.5), round(p[1] - pic.height * 0.5)))

    if fern:
        tile = rgb.crop((188, 0, 1024, 459))
        for k in range(50):
            a = rng.uniform(0, 2 * pi)
            l = rng.uniform(0.08, 0.84) * 347
            shade = rng.uniform(0.70, 1.27)
            p = (512 + l * cos(a), 505 + l * sin(a))
            draw.line((512, 790, *p), (75, 65, 28, 255), 4)
            stamp(tile, p, rng.uniform(182, 368), a, shade)
    else:
        tiles = [
            rgb.crop(t)
            for t in [
                (11, 447, 218, 555),
                (240, 516, 466, 677),
                (58, 612, 218, 738),
                (245, 767, 446, 885),
                (549, 444, 686, 565),
            ]
        ]
        for j in range(8):
            a = -pi / 2 + (j - 3.5) * 0.31
            d = rng.uniform(410, 682)
            x0 = 508
            y0 = 915
            end = (x0 + cos(a) * d * 0.67, y0 + sin(a) * d)
            draw.line((x0, y0, *end), (101, 72, 29, 255), 9)
            for k in range(11):
                t = 0.17 + k * 0.079
                angle = a + rng.uniform(0.44, 1.23) * (-1) ** k
                x = x0 + (end[0] - x0) * t
                y = y0 + (end[1] - y0) * t
                size = rng.uniform(0.68, 1.19)
                xx = x + size * cos(angle) * 114
                yy = y + size * sin(angle) * 129
                draw.line((x, y, xx, yy), (105, 96, 36, 255), 4)
                for i in range(5):
                    q = (i + 1) / 5
                    a1 = angle + (-1) ** i * 0.77
                    l = size * rng.uniform(65, 127)
                    p = (x + (xx - x) * q + cos(a1) * l * 0.33, y + (yy - y) * q + sin(a1) * l * 0.33)
                    stamp(
                        rng.choice(tiles), p, l, a1, rng.uniform(0.72, 1.36) * (1.17 - 0.32 * y / 1024)
                    )
    a = np.array(im)
    a[:14, :, 3] = a[-14:, :, 3] = a[:, :14, 3] = a[:, -14:, 3] = 0
    ids = distance_transform_edt(a[:, :, 3] < 72, return_indices=True, return_distances=False)
    a[:, :, :3] = a[tuple(ids)][:, :, :3]
    return png(a.astype("f") / 255)
