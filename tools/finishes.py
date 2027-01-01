"""Original tileable court finishes. RGB factors and texture data are linear until PNG encoding."""

import numpy as np
from scipy.ndimage import gaussian_filter, zoom
from PIL import Image, ImageDraw
from math import sin, cos, pi
import io, random


def png(a):
    f = io.BytesIO()
    Image.fromarray(np.uint8(np.clip(a * 255 + 0.5, 0, 255))).save(f, format="PNG", compress_level=4)
    return f.getvalue()


def srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 0) ** (1 / 2.4) - 0.055)


def surface(kind, N=512):
    rng = np.random.default_rng(630 + sum(map(ord, kind)))
    y, x = np.mgrid[:N, :N].astype("f") / N

    def noise(n, m=None):
        m = m or n
        a = rng.normal(size=(n, m)).astype("f")
        return (
            zoom(a, (N / n, N / m), order=3, mode="grid-wrap", grid_mode=True) if n < N or m < N else a
        )

    clouds = (
        noise(5) * 0.44 + noise(12) * 0.31 + noise(32) * 0.19 + noise(79) * 0.13 + noise(176) * 0.09
    )
    fine = noise(N)
    pores = np.maximum(0, noise(211) - 1.18)
    b = 0.78 + 0.098 * clouds + 0.038 * fine - 0.115 * pores
    h = 0.25 * clouds + 0.048 * fine - 0.09 * pores
    rough = 0.91 - 0.055 * clouds
    tint = np.array([1, 0.99, 0.976])
    if kind == "stone":
        vein = np.abs(noise(10, 4) + 0.34 * clouds + 0.038 * fine)
        b -= 0.095 * np.exp(-vein * 16) + 0.075 * np.maximum(0, noise(43, 9) - 0.9)
    if kind == "wood":
        lines = noise(6, 95) + 0.4 * noise(32, 341)
        gap = np.minimum(x * 8 % 1, 1 - x * 8 % 1)
        joint = np.minimum(gap * 60, 1)
        b = (0.69 + 0.083 * lines + 0.065 * clouds + 0.04 * fine) * (0.4 + 0.6 * joint)
        h = 0.6 * h + 0.12 * lines + 1.7 * joint
        tint = np.array([1, 0.96, 0.89])
    if kind in ("tile", "bed", "zellige"):
        n = {"tile": 4, "bed": 18, "zellige": 10}[kind]
        u = x * n
        v = y * n
        d = np.minimum(np.abs((u + 0.5) % 1 - 0.5), np.abs((v + 0.5) % 1 - 0.5))
        variation = rng.uniform(-1, 1, (n, n))[v.astype(int), u.astype(int)]
        if kind == "tile":
            # 0.6 m square modules: half a joint plus 3 mm arris. 2.4 m repeat.
            join = np.clip((d - 0.00416 + 0.00045 * fine) * 200, 0, 1)
            ripple = noise(42) + 0.7 * noise(93)
            b = (
                0.695 + 0.12 * variation + 0.08 * clouds + 0.031 * fine - 0.09 * pores + 0.02 * ripple
            ) * (0.42 + 0.58 * join)
            h = 0.24 * clouds + 0.039 * fine + 0.028 * ripple - 0.1 * pores + 2.1 * join
            rough = np.clip(0.84 + 0.12 * clouds + 0.08 * variation, 0.4, 1) * join + 1 - join
        else:
            join = np.clip((d - 0.014) * 55, 0, 1)
            h = 0.29 * h + 1.35 * join + 0.08 * variation
            b = (0.71 + 0.21 * variation + 0.071 * clouds + 0.032 * fine) * join + 0.32 * (1 - join)
            if kind == "zellige":
                a = u % 1 - 0.5
                c = v % 1 - 0.5
                r = np.maximum(np.maximum(abs(a), abs(c)), 0.7071 * (abs(a) + abs(c)))
                gold = (r < 0.36) & (r > 0.315) | (r < 0.119)
                star = np.minimum(np.maximum(abs(a), abs(c)), 0.7071 * (abs(a) + abs(c))) < 0.26
                tint = np.where(
                    gold[:, :, None],
                    [1, 0.63, 0.18],
                    np.where(star[:, :, None], [0.97, 0.9, 0.67], [0.028, 0.264, 0.28]),
                )
    if kind == "stucco":
        b = 0.845 + 0.054 * clouds + 0.02 * fine - 0.073 * pores
        h *= 0.67
    if kind == "metal":
        b = 0.84 + 0.048 * clouds + 0.039 * noise(388, 8)
        h *= 0.22

    def slope(k):
        return (np.roll(h, 1, k) - np.roll(h, -1, k)) * 0.33

    norm = np.stack([slope(1), slope(0), np.ones_like(h)], 2)
    norm /= np.linalg.norm(norm, axis=2, keepdims=True)
    return (
        png(srgb(np.clip(b[:, :, None] * tint, 0, 1))),
        png(norm * 0.5 + 0.5),
        png(np.stack([np.ones_like(h), rough, np.ones_like(h)], 2)),
    )


def branches(flowers=False):
    r = random.Random(744 if flowers else 630)
    N = 1024
    im = Image.new("RGBA", (N, N), (94, 134, 53, 0))
    draw = ImageDraw.Draw(im)

    def branch(x, y, a, l, depth):
        xx = x + cos(a) * l
        yy = y + sin(a) * l
        draw.line((x, y, xx, yy), (96, 79, 43, 255), max(depth * 2, 1))
        if depth:
            for sign in [-1, 1, 0]:
                branch(
                    xx,
                    yy,
                    a + r.uniform(0.24, 0.83) * sign + r.uniform(-0.16, 0.16),
                    l * r.uniform(0.56, 0.81),
                    depth - 1,
                )
        else:
            for i in range(7):
                u = xx + r.gauss(0, 26)
                v = yy + r.gauss(0, 30)
                theta = r.uniform(-pi, pi)
                size = r.uniform(13, 33)
                dx = cos(theta) * size
                dy = sin(theta) * size
                k = r.uniform(0.46, 1.10) * (1.14 - 0.38 * v / N)
                color = (int(133 * k), int(181 * k), int(69 * k), 255)
                if flowers and i % 5 == 0:
                    color = r.choice([(208, 47, 73, 255), (255, 134, 122, 255), (225, 38, 86, 255)])
                draw.polygon(
                    [
                        (u - dx, v - dy),
                        (u - dy * 0.44, v + dx * 0.44),
                        (u + dx, v + dy),
                        (u + dy * 0.44, v - dx * 0.44),
                    ],
                    color,
                )

    for k in range(9):
        branch(512, 995, -pi / 2 + (k - 4) * 0.299, 167, 4)
    # Irregular clusters with visible sky perforations. Never cut a leaf at the edge of the card.
    for k in range(65):
        theta = r.uniform(0, 2 * pi)
        rad = r.random() ** 0.6
        cx = 512 + cos(theta) * rad * 350
        cy = 459 + sin(theta) * rad * 313
        for j in range(r.randint(12, 38)):
            u = r.gauss(cx, 39)
            v = r.gauss(cy, 38)
            a = r.random() * pi
            d = r.uniform(9, 28)
            dx = cos(a) * d
            dy = sin(a) * d
            l = r.uniform(0.44, 1.09) * (1.17 - v * 0.00053)
            color = (
                (int(123 * l), int(173 * l), int(62 * l), 255)
                if not flowers or j % 5
                else (235, 73, 110, 255)
            )
            draw.polygon(
                [
                    (u - dx, v - dy),
                    (u - dy * 0.51, v + dx * 0.51),
                    (u + dx, v + dy),
                    (u + dy * 0.51, v - dx * 0.51),
                ],
                color,
            )
    im = im.resize((464, 464), Image.Resampling.LANCZOS)
    pad = Image.new("RGBA", (512, 512))
    pad.paste(im, (24, 24))
    a = np.array(pad)
    a[a[:, :, 3] < 12, :3] = [74, 119, 42]
    return png(a.astype("f") / 255)
