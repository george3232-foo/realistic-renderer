"""Hand-shaped furnishings and pierced lamps. Static world coordinates for the light transfer bake."""

from math import cos, sin, sqrt, pi, atan2
import numpy as np
from geometry import unit
from random import Random

Y = np.array([0.0, 1.0, 0.0])


def axis(t):
    return np.array([cos(t), 0.0, sin(t)])


def softbox(b, centre, half, mat, tilt=0, seed=0, seam=True):
    """Superellipsoid with a sewn perimeter, edge tension, wrinkles, and soft crown."""
    count = 36
    rx, ry, rz = half

    def sp(x):
        return np.sign(x) * abs(x) ** 0.418

    def pt(i, t):
        a = i * 2 * pi / count
        d = cos(t) ** 0.428
        x = sp(cos(a)) * d
        z = sp(sin(a)) * d
        y = sp(sin(t))
        wave = (
            sin(13 * a + seed + 1.9 * y) * cos(8 * a - 4 * y) * 0.013 + 0.008 * sin(5 * a + y)
        ) * d**1.35
        edge = 1 + wave * d**7
        xx = rx * x * edge
        zz = rz * z * edge
        yy = ry * (
            y + 0.052 * sin(a * 3) * d**2 * (1 - d) + wave * 0.63 - 0.044 * d**2 * sin(t) * cos(t)
        )
        # Depress the padding near the seam. Keep the fine folds short and
        # irregular and leave the central upholstery broad and unbroken.
        if mat in ("silk", "pillow"):
            pinched = np.exp(-(((d - 0.927) / 0.079) ** 2))
            pleats = sin(a * 19.0 + seed + 0.82 * sin(a * 9.0) + y * 4.0)
            yy -= ry * (0.054 + 0.021 * pleats) * pinched * y
            zz += 0.0029 * pleats * pinched * z
            xx += 0.0021 * pleats * pinched * x
        return np.asarray(centre) + [
            xx,
            cos(tilt) * yy - sin(tilt) * zz,
            sin(tilt) * yy + cos(tilt) * zz,
        ]

    th = [
        -pi * 0.499997,
        -1.27,
        -0.86,
        -0.38,
        -0.161,
        -0.059,
        0,
        0.048,
        0.115,
        0.23,
        0.46,
        0.72,
        0.98,
        1.253,
        1.46,
        pi * 0.499997,
    ]
    rows = [[pt(i, t) for i in range(count)] for t in th]
    normals = []
    for j, row in enumerate(rows):
        normals.append(
            [
                unit(
                    np.cross(
                        rows[min(j + 1, len(th) - 1)][i] - rows[max(j - 1, 0)][i],
                        row[(i + 1) % count] - row[i - 1],
                    )
                )
                for i in range(count)
            ]
        )
    for j in range(len(th) - 1):
        for i in range(count):
            ids = [(j, i), (j, i - 1), (j + 1, i - 1), (j + 1, i)]
            b.face(
                [rows[jj][ii] for jj, ii in ids],
                mat,
                normal=[normals[jj][ii] for jj, ii in ids],
                scale=0.313,
            )
    if seam:
        cord = rows[5] if abs(tilt) < 0.1 else rows[6]
        for i, p in enumerate(cord):
            b.rod(cord[i - 1], p, 0.0019, "braid", 5)


def chair(b, seed):
    # Four turned legs, timber seat rails and a welt at the lower edge of a curved tub.
    for x in (-0.253, 0.253):
        for z in (-0.234, 0.234):
            b.lathe(
                [(0.024, 0), (0.028, 0.016), (0.025, 0.027), (0.036, 0.094), (0.036, 0.176)],
                "oak",
                n=8,
                offset=(x, 0, z),
            )
    softbox(b, (0, 0.206, 0.002), (0.369, 0.076, 0.351), "honey", seed=seed, seam=False)
    softbox(b, (0, 0.336, 0.044), (0.322, 0.079, 0.322), "silk", seed=seed)

    # Sweep an armrest profile around a U. The springing height falls towards the seat front.
    def rim(t):
        # clockwise when viewed from above; inside of the back is on the +Z side
        if t <= 0:
            return (
                np.array([-0.345, 0.0, 0.308 - (t + 1) * 0.434]),
                np.array([-1.0, 0.0, 0.0]),
                0.55 + 0.082 * (t + 1) - 0.037 * (-t) ** 8,
            )
        if t >= 1:
            return (
                np.array([0.345, 0.0, -0.126 + (t - 1) * 0.434]),
                np.array([1.0, 0.0, 0.0]),
                0.632 - 0.082 * (t - 1) - 0.037 * (t - 1) ** 8,
            )
        a = pi * (1 + t)
        return (
            np.array([0.345 * cos(a), 0.0, -0.126 + 0.251 * sin(a)]),
            axis(a),
            0.632 + 0.163 * sin(pi * t) ** 1.48,
        )

    path = np.concatenate([np.linspace(-1, 0, 9), np.linspace(0, 1, 19)[1:-1], np.linspace(1, 2, 9)])
    sections = []
    for t in path:
        p, side, h = rim(t)
        small = 1.0 - 0.235 * max((abs(t - 0.5) - 1.283) * 4.6, 0.0) ** 2
        sections.append(
            [
                p + side * d * small + Y * y
                for d, y in [
                    (0.023, 0.172),
                    (0.038, 0.199),
                    (0.043, 0.31),
                    (0.048, h - 0.045),
                    (0.045, h - 0.029),
                    (0.038, h - 0.017),
                    (0.009, h - 0.005),
                    (-0.019, h - 0.005),
                    (-0.04, h - 0.016),
                    (-0.05, h - 0.028),
                    (-0.052, h - 0.038),
                    (-0.047, 0.328),
                    (-0.038, 0.226),
                ]
            ]
        )
    for a, c in zip(sections, sections[1:]):
        for j in range(1, len(a)):
            mat = "apricot" if j in (4, 5, 6, 7, 8, 9) else "honey" if j < 4 else "silk"
            b.face([c[j - 1], a[j - 1], a[j], c[j]], mat, scale=0.53)
        for j, r, m in [(1, 0.008, "oak"), (4, 0.0044, "braid"), (9, 0.004, "braid")]:
            b.rod(a[j], c[j], r, m, 5)
    for q in [sections[0], sections[-1][::-1]]:
        centre = np.mean(q, axis=0) + np.array([0, 0, 0.018])
        for j in range(len(q)):
            b.face([q[j], q[j - 1], centre], "apricot", scale=0.484)
    # Angled loose lumbar pillow just inside the rounded back.
    with b.frame((0.014 * cos(seed), 0.536, -0.198), sin(seed) * 0.068):
        softbox(b, (0, 0, 0), (0.214, 0.125, 0.073), "pillow", -0.35 - 0.037 * cos(seed), seed)


def table(b):
    for i in range(6):
        a = i * pi / 3
        p = 0.468 * axis(a)
        b.lathe(
            [
                (0.032, 0),
                (0.045, 0.022),
                (0.04, 0.035),
                (0.036, 0.042),
                (0.029, 0.09),
                (0.031, 0.21),
                (0.047, 0.282),
                (0.042, 0.302),
                (0.056, 0.344),
                (0.055, 0.401),
            ],
            "darkwood",
            n=10,
            offset=p,
        )
        for h in [0.048, 0.299]:
            b.lathe([(0.043, h), (0.045, h + 0.012)], "oldgold", n=10, offset=p)
        q = 0.468 * axis(a + pi / 3)
        b.rod(p + Y * 0.312, q + Y * 0.312, 0.029, "honey")
        b.rod(p + Y * 0.14, q + Y * 0.14, 0.014, "darkwood")
    bands = [
        (0.426, 0.345),
        (0.524, 0.383),
        (0.545, 0.393),
        (0.551, 0.408),
        (0.574, 0.423),
        (0.586, 0.428),
        (0.604, 0.437),
        (0.611, 0.451),
        (0.611, 0.471),
        (0.604, 0.486),
        (0.596, 0.49),
    ]
    start = b.chart_start("mop")
    for i in range(6):
        a = i * pi / 3
        c = (i + 1) * pi / 3
        for j, ((r, h), (s, k)) in enumerate(zip(bands, bands[1:])):
            b.face(
                [r * axis(c) + h * Y, r * axis(a) + h * Y, s * axis(a) + k * Y, s * axis(c) + k * Y],
                "brass" if j in (2, 5, 8) else "cherry",
                scale=0.521,
            )
        # UV radius drives the inlay on the table top, seamless across spokes.
        pts = [Y * 0.49, axis(c) * 0.596 + Y * 0.49, axis(a) * 0.596 + Y * 0.49]
        b.face(pts, "mop", uv=[(0.5 + x / 1.278, 0.5 + z / 1.278) for x, y, z in pts])
        b.face([Y * 0.345, axis(a) * 0.426 + Y * 0.345, axis(c) * 0.426 + Y * 0.345], "darkwood")
    verts = b.group(b.part, "mop")[0]
    b.charts.append((86, 77, verts, start, [(v[10], v[11]) for v in verts[start:]]))
    b.lathe(
        [(0.083, 0.49), (0.091, 0.508), (0.089, 0.515), (0.083, 0.505), (0.015, 0.504)],
        "oldgold",
        n=24,
    )
    b.lathe(
        [
            (0.047, 0.50447),
            (0.061, 0.534),
            (0.062, 0.615),
            (0.038, 0.658),
            (0.036, 0.703),
            (0.043, 0.71),
        ],
        "jade",
        n=18,
    )
    for h, r in [(0.528, 0.061), (0.625, 0.058), (0.69, 0.038)]:
        b.lathe([(r, h), (r, h + 0.007)], "brass", n=18)
    # Flowers and fine pinnae, irregular visible profile.
    rng = Random(105)
    for k in range(25):
        t = k * 2.39996
        q = axis(t) * rng.uniform(0.008, 0.102) + Y * rng.uniform(0.706, 0.831)
        b.rod([0, 0.647, 0], q, 0.002, "foliage", 4)
        for i in [0, 1]:
            a = t + (-1 if i else 1) * 0.59
            d = axis(a)
            v = axis(a + pi * 0.5)
            p = q - Y * 0.041
            tip = p + 0.04 * d + 0.037 * Y
            for s in [-1, 1]:
                pts = [p, p + 0.041 * d + v * 0.013 * s, tip, p + 0.038 * d + Y * 0.024]
                b.face(pts if s == 1 else pts[::-1], "foliage" if k % 4 else "sage")
        if k % 3 == 0:
            for j in range(5):
                b.sphere(
                    q + 0.016 * axis(j * 1.256),
                    0.015,
                    "bougainvillea" if k % 2 == 0 else "ivory",
                    3,
                    (1, 0.84, 1),
                )


def pendant(b, x, y, z):
    with b.frame((x, y, z)):
        b.lathe(
            [(0.012, -0.198), (0.054, -0.18), (0.086, -0.118), (0.088, -0.105), (0.061, -0.1)],
            "iron",
            n=10,
        )
        b.lathe(
            [
                (0.025, 0.098),
                (0.091, 0.103),
                (0.089, 0.119),
                (0.061, 0.166),
                (0.042, 0.181),
                (0.022, 0.238),
                (0.013, 0.254),
            ],
            "iron",
            n=10,
        )
        b.sphere((0, 0, 0), 0.050, "lamp", 7, (1, 1.233, 1))
        for i in range(10):
            t = i * 2 * pi / 10
            d = axis(t)
            q = axis(t + pi / 5)
            b.rod(0.085 * d + 0.113 * Y, 0.085 * d - 0.111 * Y, 0.0063, "iron", 5)
            for a in [-0.085, 0.069]:
                b.rod(0.085 * d + Y * a, 0.086 * q + Y * (a + 0.022), 0.0037, "oldgold", 4)
                b.rod(0.085 * d + Y * (a + 0.022), 0.086 * q + Y * a, 0.0037, "iron", 4)
            # Twin rings and a flared pierced skirt under the amber pane.
            for lo, hi in [(-0.278, -0.25), (-0.224, -0.216), (-0.116, -0.101)]:
                b.face(
                    [d * 0.083 + Y * lo, q * 0.083 + Y * lo, q * 0.083 + Y * hi, d * 0.083 + Y * hi][
                        ::-1
                    ],
                    "iron",
                )
            b.rod(0.084 * d - Y * 0.119, 0.083 * q - Y * 0.248, 0.0041, "iron", 4)
            b.rod(0.084 * q - Y * 0.119, 0.083 * d - Y * 0.248, 0.0038, "oldgold", 4)
            if i % 2 == 0:
                end = 0.061 * d - Y * (0.554 + 0.059 * cos(i))
                b.rod(0.076 * d - Y * 0.24, end, 0.0037, "iron", 4)
                for k in [0.27, 0.319, 0.394, 0.469]:
                    b.sphere(
                        0.069 * d - Y * k, 0.009, "oldgold" if i % 4 else "iron", 3, (1.0, 1.8, 1.0)
                    )
                b.sphere(end, 0.012, "oldgold", 3)
        b.rod([0, -0.14, 0], [0, -0.54, 0], 0.008, "iron")
        b.sphere((0, -0.548, 0), 0.016, "oldgold", 4)
        b.rod([0, 0.201, 0], [0, 6.408 - y, 0], 0.004, "iron")
        for i in range(6):
            b.sphere((0, 0.243 + i * 0.055, 0), 0.012, "oldgold", 4, (1, 1.3, 1))


def planter(b):
    b.lathe(
        [
            (0.126, 0),
            (0.143, 0.029),
            (0.133, 0.071),
            (0.201, 0.343),
            (0.196, 0.367),
            (0.218, 0.394),
            (0.217, 0.431),
            (0.178, 0.435),
            (0.171, 0.394),
        ],
        "jade",
        n=18,
    )
    b.lathe([(0.185, 0.281), (0.199, 0.335)], "oldgold", n=18)
    b.lathe([(0.191, 0.392), (0.002, 0.395)], "soot", n=16)
    rng = Random(905)
    for j in range(24):
        a = j * 2.399
        d = axis(a)
        u = axis(a + pi / 2)
        l = rng.uniform(0.10, 0.24)
        h = rng.uniform(0.31, 0.659)

        def arc(t):
            return d * (0.056 + t * l) + Y * (0.382 + h * t - 0.42 * t * t)

        for i in range(5):
            lo = i / 5
            hi = lo + 0.2
            p, q = arc(lo), arc(hi)
            b.rod(p, q, 0.005, "foliage", 4)
            for s in [-1, 1]:
                a = u * s * sin(pi * lo) ** 0.6 * 0.044
                b1 = u * s * sin(pi * hi) ** 0.6 * 0.044
                pts = [p, p + a + 0.005 * Y, q + b1 + 0.005 * Y, q]
                b.face(
                    pts if s == 1 else pts[::-1],
                    "foliage" if j % 4 else "sage",
                    color=0.74 + 0.19 * sin(j),
                )


def furnish(b):
    with b.frame((0.046, 0, -0.014), 0.042, "salontable"):
        table(b)
    for i, (x, z, jitter) in enumerate(
        [
            (-0.682, -0.721, -0.018),
            (0.723, -0.839, 0.121),
            (-0.61, 0.776, 0.075),
            (0.862, 0.684, -0.044),
        ]
    ):
        with b.frame((x, 0, z), atan2(0.046 - x, -0.014 - z) + jitter, "chair" + str(i)):
            chair(b, i + 1)
    with b.frame(part="lantern"):
        pendant(b, -1.756, 5.269, -1.893)
        pendant(b, 1.495, 5.450, -1.988)
        # Contact plate terminates on the left face of the corner pier (x=1.8655).
        b.box((1.8545, 2.017, -2.157), (0.022, 0.066, 0.057), "iron")
        b.rod((1.849, 2.013, -2.156), (1.688, 1.881, -2.097), 0.013, "oldgold")
        b.sphere((1.688, 1.881, -2.097), 0.041, "lamp", 7, (1, 1.472, 1))
        for k in range(8):
            d = axis(pi * k / 4)
            p = np.array([1.688, 1.881, -2.097])
            b.rod(p + 0.048 * d - Y * 0.058, p + 0.048 * d + Y * 0.059, 0.003, "iron", 4)
    with b.frame((-1.399, 0, -2.353), 0, "fern"):
        planter(b)
    with b.frame((1.528, 0, -1.963), -0.036, "teastand"):
        for x in [-0.204, 0.204]:
            for z in [-0.178, 0.178]:
                b.lathe(
                    [(0.024, 0), (0.026, 0.037), (0.021, 0.337), (0.029, 0.426)],
                    "darkwood",
                    n=8,
                    offset=(x, 0, z),
                )
        b.box((0, 0.416, 0), (0.484, 0.083, 0.463), "oak")
        b.box((0, 0.468, 0), (0.52, 0.025, 0.5), "darkwood", bake=46)
        b.lathe(
            [(0.067, 0.4805), (0.115, 0.49), (0.117, 0.512), (0.104, 0.51), (0.018, 0.5)],
            "oldgold",
            n=18,
        )
        b.lathe(
            [
                (0.059, 0.501),
                (0.084, 0.538),
                (0.082, 0.59),
                (0.061, 0.617),
                (0.043, 0.62),
                (0.018, 0.641),
            ],
            "celadon",
            n=16,
        )
        b.sphere((0, 0.655, 0), 0.024, "brass", 5)
