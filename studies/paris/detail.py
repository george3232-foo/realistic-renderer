"""Carved stone, casements, zinc drainage and the balcony kit."""

from math import pi, cos, sin, ceil
import random
from kit import Part

L = "Limestone"
I = "Iron"
E = "Enamel"


def fittings(b):
    # Narrow flutes, stacked rings and a Corinthian capital, reused along the oriels.
    p = Part(b, "Reeded order")
    p.profile(
        0,
        0,
        0,
        [
            (0, 0.263),
            (0.12, 0.263),
            (0.2, 0.207),
            (0.26, 0.244),
            (0.32, 0.207),
            (0.43, 0.202),
            (2.58, 0.199),
            (2.65, 0.208),
            (2.72, 0.194),
            (3.35, 0.178),
            (3.42, 0.222),
            (3.50, 0.176),
            (3.63, 0.25),
            (3.77, 0.284),
            (3.8, 0.304),
        ],
        L,
        0.96,
        18,
    )
    for j in range(18):
        t = 2 * pi * j / 18
        p.rod(
            (0.199 * cos(t), 0.43, 0.199 * sin(t)),
            (0.196 * cos(t), 2.60, 0.196 * sin(t)),
            0.013,
            L,
            0.79,
            4,
        )
    for j in range(8):
        a = p.at(0, 3.46, 0, j * pi / 4)
        for sign in (-1, 1):
            a.rod(
                (sign * 0.038, 0, 0.184),
                (sign * 0.088, 0.24, 0.292),
                0.049,
                L,
                0.95,
                6,
                0.032,
                True,
            )
            a.rod(
                (sign * 0.074, 0.218, 0.28),
                (sign * 0.074, 0.218, 0.347),
                0.065,
                L,
                0.81,
                9,
                0.052,
                True,
            )
    p.box(0, 3.82, 0, 0.66, 0.13, 0.66, L, 0.95)
    # The volute section is extruded across the width. Twin relief beads make the
    # shadows along its edges visible in a grazing street view.
    p = Part(b, "Modillion")
    outline = [
        (0, 0),
        (1.02, 0),
        (1.02, -0.15),
        (0.96, -0.28),
        (0.83, -0.36),
        (0.57, -0.42),
        (0.39, -0.55),
        (0.33, -0.8),
        (0.23, -0.94),
        (0, -1.01),
    ]
    for j in range(len(outline)):
        a, h = outline[j]
        c, k = outline[(j + 1) % len(outline)]
        p.face([(-0.17, h, a), (0.17, h, a), (0.17, k, c), (-0.17, k, c)], L, 0.89)
        for sign in [-1, 1]:
            pts = [(0.17 * sign, -0.2, 0.32), (0.17 * sign, h, a), (0.17 * sign, k, c)]
            p.face(pts[::sign], L, 0.65)
    for sign in [-1, 1]:
        for i in range(18):

            def q(k):
                angle = 0.3 + k * 0.511
                r = 0.235 - 0.011 * k
                return (0.182 * sign, -0.207 + r * sin(angle), 0.739 + r * cos(angle))

            p.rod(q(i), q(i + 1), 0.032, L, 0.99, 4)
        for i in range(5):
            p.rod(
                (0.17 * sign, -0.84, 0.18),
                (0.17 * sign, -0.32, 0.27 + i * 0.091),
                0.019,
                L,
                0.99,
                4,
            )
    p.box(0, -0.052, 0.532, 0.426, 0.104, 1.083, L, 0.96)
    p.box(0, -1, 0.105, 0.305, 0.128, 0.267, L, 0.91)
    # Low relief for the window keystones.
    p = Part(b, "Acanthus")
    for k in range(11):
        a = k * pi / 5.5
        r = 0.155
        p.rod((0, 0, 0.01), (r * cos(a), r * sin(a), 0.071), 0.038, L, 0.91, 6, 0.046, True)
    p.rod((0, 0, 0), (0, 0, 0.102), 0.079, L, 1, 12, 0.055, True)


def string(p, x, y, z, w, height, deep, tone=0.89):
    # Fascia, cavetto shadow and projecting drip.
    for h, r, d, t in [
        (-0.41, 0.18, 0.56, 0.74),
        (-0.16, 0.32, 0.74, 1),
        (0.08, 0.15, 0.84, 0.61),
        (0.27, 0.27, 1.0, 0.95),
        (0.45, 0.1, 0.9, 0.71),
    ]:
        p.box(x, y + height * h, z + deep * d * 0.48, w, height * r, deep * d, L, tone * t, "frltb")


def baluster(p, x, y, z, w, h=0.87, ornate=False):
    n = max(2, round(w / 0.45))
    p.front(x, y + h * 0.49, z, w, h * 0.94, "Rail", 1, (n, 1))
    for j in range(n + 1):
        a = x - w / 2 + w * j / n
        d = 0.033 if j % 3 or not ornate else 0.056
        p.box(a, y + h / 2, z + 0.012, d, h, d, I, 0.9)
        if ornate:
            for t in (0.12, 0.85):
                p.box(a, y + t * h, z + 0.012, d * 1.6, 0.052, d * 1.6, I)
    for t, d in [(0.055, 0.029), (0.935, 0.032), (1, 0.042)]:
        p.box(x, y + t * h, z + 0.008, w + 0.052, d, d * 1.33, I, 0.76)
    if ornate:
        p.box(x, y + h + 0.034, z + 0.006, w + 0.08, 0.027, 0.103, "Bark", 0.84)


def balcony(p, x, y, w, z, d, h=0.9, fancy=False, heavy=False, brackets=0):
    slab = 0.22 if heavy else 0.135
    p.box(x, y - slab / 2, z + d * 0.47, w, slab, d * 1.06, L, 0.86)
    p.box(x, y - 0.054, z + d * 0.498, w + 0.066, 0.079, d * 1.021, "Zinc", 0.54)
    p.box(x, y - slab - 0.043, z + d * 0.457, w + 0.038, 0.087, d * 0.97, L, 0.76)
    baluster(p, x, y, z + d - 0.072, w - 0.092, h, fancy)
    for sign in (-1, 1):
        q = p.at(x + sign * (w / 2 - 0.048), y, z + d * 0.49, sign * pi / 2)
        baluster(q, 0, 0, 0, d - 0.085, h)
    for j in range(brackets):
        u = x - w / 2 + w * (0.45 + j) / (brackets - 0.10)
        p.place(
            "Modillion",
            u,
            y - slab - 0.086,
            z,
            scale=(1.05 if heavy else 0.74, d * 0.84, d * 0.917),
        )
    p.anchor("slab", x, y, z + d * 0.5)


def flowerbox(p, x, y, z, w, seed):
    r = random.Random(seed)
    p.box(x, y + 0.102, z, w, 0.204, 0.247, "Clay", 0.62)
    p.box(x, y + 0.193, z, w + 0.032, 0.049, 0.256, "Clay", 0.89)
    for j in range(10):
        v = p.at(
            x + r.uniform(-0.48, 0.48) * w,
            y + 0.204,
            z + r.uniform(-0.117, 0.114),
            r.uniform(-1.6, 1.6),
        )
        size = r.uniform(0.31, 0.87)
        v.front(
            0,
            size * 0.4,
            0,
            size,
            size,
            "Leaf",
            (r.uniform(0.17, 0.51), r.uniform(0.28, 0.57), 0.16),
        )
    p.base("planter", x, y, z, w, 0.247)


def pipe(p, x, height, z=0.117, rad=0.077):
    p.rod((x, -0.11, z), (x, height, z), rad, "Freestone" if z > 0.4 else E, 0.98, 16)
    for j in range(ceil(height / 2.85)):
        y = 1.64 + 2.85 * j
        if y > height:
            break
        p.profile(
            x,
            y,
            z,
            [
                (0, rad),
                (0.037, rad * 1.19),
                (0.059, rad * 1.19),
                (0.073, rad * 1.08),
                (0.142, rad * 1.09),
                (0.165, rad),
            ],
            "Freestone" if z > 0.4 else E,
            0.95,
            12,
        )
        if z > 0.4:
            p.box(x, y - 0.089, z * 0.45, 0.109, 0.023, z * 0.911, E, 0.73)
        else:
            p.box(x, y - 0.089, z * 0.56, 0.135, 0.029, z * 1.3, I, 0.77)


def window(p, x, low, high, z, w, n, r, arch=False, rich=False, plain=False, street=False):
    """The surrounding bay is cut away by the caller. Recesses remain open."""
    h = high - low
    mid = (low + high) * 0.5
    depth = 0.41 if street else 0.285
    # Some casements have been pulled almost flush with the reveal or fully shuttered.
    shutter = n % 9 in (0, 1, 2, 5) and not street
    d = depth if not shutter else 0.106
    if plain and n % 4 == 1:
        d = 0.06
    light = r.choice([0.021, 0.044, 0.069, 0.158, 0.33, 0.56]) if not street else 0.011
    if street:
        light = 0.008 if n % 4 else 0.15
    if p.g == "Rue des Horloges":
        shutter = False
        light = 0.016 if n % 4 else 0.075
        d = 0.149
    if p.g == "Rue Blond" and 10 < low < 15 and n % 3 != 0:
        shutter = False
        d = 0.073
        light = 0.721
    if p.g == "Rotonde":
        shutter = n % 7 == 0
        d = 0.119
        light = 0.18 if n % 3 else 0.027
    if shutter:
        p.box(x, mid, z - d, w + 0.02, h + 0.01, 0.035, "Louver", r.uniform(0.52, 0.86), "f")
        p.box(x, mid, z - d + 0.033, 0.036, h, 0.059, E, 0.59)
    else:
        p.front(x, mid, z - d, w + 0.013, h + 0.014, "Glass", (light, light * 0.976, light * 0.975))
        tone = 0.38 if n % 3 else 0.95
        for dx in (-w * 0.467, 0, w * 0.467):
            p.box(x + dx, mid, z - d + 0.031, 0.054, h, 0.065, E, tone, "frltb")
        for dy in ([0.032, 0.645, 0.97] if not street else [0.68, 0.97]):
            p.box(x, low + dy * h, z - d + 0.034, w, 0.055, 0.071, E, tone, "frltb")
        if n % 4 == 3:
            for dx in (-0.235, 0.235):
                p.box(x + w * dx, mid, z - d + 0.034, 0.024, h, 0.072, E, 0.88, "frl")
    for sign in (-1, 1):
        u = x + sign * (w / 2 - 0.028)
        p.box(u, mid, z - d * 0.54, 0.049, h - 0.027, d * 0.87, "Louver", 0.64, "frl")
        if rich:
            p.box(
                x + sign * (w / 2 + 0.091), mid, z + 0.07, 0.155, h + 0.08, 0.152, L, 0.94, "frltb"
            )
            p.box(
                x + sign * (w / 2 + 0.19), mid, z + 0.058, 0.041, h + 0.092, 0.134, L, 0.81, "frltb"
            )
            p.box(x + sign * (w / 2 + 0.09), high - 0.14, z + 0.116, 0.277, 0.132, 0.237, L, 0.85)
        if street:
            for step in range(1, 7):
                sy = low + h * step / 7
                p.box(
                    x + sign * (w / 2 + 0.148),
                    sy,
                    z + 0.037,
                    0.298,
                    h / 7 - 0.031,
                    0.13,
                    L,
                    0.774,
                    "frltb",
                )
    p.box(x, low - 0.057, z + 0.075, w + 0.23, 0.12, 0.261, L, 0.91)
    if arch:
        rise = min(0.65, h * 0.262)
        # Spandrels close the corners above a semi-elliptical window head.
        for j in range(12):

            def a(k):
                angle = k * pi / 12
                return (x + w * 0.5 * cos(angle), high - rise + rise * sin(angle), z + 0.005)

            b, c = a(j), a(j + 1)
            p.face([b, (b[0], high + 0.031, b[2]), (c[0], high + 0.031, c[2]), c], L, 0.92)
        p.arch(x, high - rise, z + 0.132, w * 0.5, 0.133, 0.18, L, 0.92, 16, rise)
        p.arch(x, high - rise, z + 0.171, w * 0.5 + 0.093, 0.06, 0.074, L, 0.78, 16, rise + 0.092)
        p.box(x, high + 0.072, z + 0.109, 0.221, 0.33, 0.247, L, 0.86)
        if rich:
            p.place("Acanthus", x, high + 0.073, z + 0.222, scale=(0.82, 0.82, 1.1))
    elif rich:
        string(p, x, high + 0.137, z, w + 0.52, 0.283, 0.294)
        p.place("Acanthus", x, high + 0.138, z + 0.28, scale=(0.74, 0.74, 0.89))
    elif not plain:
        p.box(x, high + 0.028, z + 0.036, w + 0.164, 0.076, 0.088, L, 0.95)


def pediment(p, x, y, z, w, rise):
    p.face([(x - w / 2, y, z), (x + w / 2, y, z), (x, y + rise, z)], L, 0.72)
    string(p, x, y, z - 0.10, w + 0.19, 0.17, 0.29)
    for sign in (-1, 1):
        for t, d in ((0, 0.079), (0.096, 0.031)):
            p.rod(
                (x + sign * (w / 2 + 0.068), y + t, z + 0.087),
                (x, y + rise + 0.019 + t, z + 0.087),
                d,
                L,
                0.93,
                6,
            )
    p.place("Acanthus", x, y + rise * 0.354, z, scale=(0.8, 0.67, 1))
