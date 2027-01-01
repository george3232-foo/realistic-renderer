"""Small-scale wood, tile and metalwork for Canal Court. Positive Z is the face of the door."""

from geometry import unit
from garden import stem
from math import cos, sin, pi
import numpy as np


def detail(b):
    def box(p, s, mat, **kw):
        b.box(p, s, mat, **kw)

    def mould(x, y, z, w, h, width, depth, mat="oak", group="door"):
        # Mitred inner/outer reveal and raised flat between them. Inner loop uses a 45° back bevel.
        def loop(d, dz):
            return [
                np.array([x + (w / 2 - d) * s, y + (h / 2 - d) * t, z + dz])
                for s, t in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]

        rings = [
            loop(0, 0),
            loop(width * 0.24, depth),
            loop(width * 0.69, depth),
            loop(width, depth * 0.07),
        ]
        for a, c in zip(rings, rings[1:]):
            for j in range(4):
                b.face([a[j - 1], a[j], c[j], c[j - 1]], mat, group, 1.23)

    def ring(x, y, profile, mat="brass", n=48, waves=0):
        def pt(r, z, t):
            rr = r + (sin(t * waves) * 0.004 if waves else 0)
            return (x + rr * cos(t), y + rr * sin(t), z)

        for i in range(n):
            a = 2 * pi * i / n
            c = a + 2 * pi / n
            for (low, z0), (high, z1) in zip(profile, profile[1:]):
                b.face(
                    [pt(low, z0, a), pt(high, z1, a), pt(high, z1, c), pt(low, z0, c)],
                    mat,
                    "door",
                    0.46,
                )

    # Four repoussée rosettes: backed, dished, chased and held by cut nails.
    for x in [-0.443, 0.443]:
        for y in [0.66, 1.739]:
            mould(x, y, -7.892, 0.697, 0.813, 0.043, 0.031)
            mould(x, y, -7.886, 0.585, 0.7, 0.022, 0.013, "cedar")
            mould(x, y, -7.884, 0.532, 0.647, 0.008, 0.011, "brass")
            ring(
                x,
                y,
                [
                    (0.015, -7.849),
                    (0.03, -7.843),
                    (0.047, -7.862),
                    (0.058, -7.861),
                    (0.068, -7.849),
                    (0.082, -7.852),
                    (0.085, -7.866),
                    (0.105, -7.876),
                    (0.116, -7.873),
                    (0.129, -7.887),
                ],
                n=40,
            )
            ring(
                x,
                y,
                [(0.092, -7.879), (0.095, -7.871), (0.099, -7.871), (0.101, -7.878)],
                "bronze",
                64,
                16,
            )
            for i in range(12):
                a = i * pi / 6

                def v(r, d, z):
                    return (x + r * cos(a + d), y + r * sin(a + d), z)

                # Faceted metal petals taper into a narrow upturned edge.
                outer = [
                    v(0.10, 0, -7.862),
                    v(0.142, -0.224, -7.872),
                    v(0.207, 0, -7.877),
                    v(0.142, 0.224, -7.872),
                ]
                ridge = v(0.149, 0, -7.85)
                for j in range(4):
                    p, q = outer[j - 1], outer[j]
                    b.face([p, q, ridge], "brass", "door", 0.29)
                b.ball(v(0.223, 0, -7.881), 0.008, "brass", "door", 4)
                b.ball(v(0.147, pi / 12, -7.884), 0.011, "bronze", "door", 5)
            for sx in [-1, 1]:
                for sy in [-1, 1]:
                    p = (x + 0.225 * sx, y + 0.262 * sy, -7.877)
                    ring(
                        *p[:2],
                        [(0.006, -7.868), (0.022, -7.87), (0.034, -7.878), (0.042, -7.885)],
                        "bronze",
                        18
                    )
    # Hinges and strapwork attached directly to the leaf.
    for y in [0.126, 1.2, 2.266]:
        for offset in [-0.042, 0.042]:
            box((0, y + offset, -7.878), (1.89, 0.005, 0.012), "bronze", group="door")
        for i in range(23):
            b.ball(((i - 11) * 0.081, y, -7.875), 0.008, "bronze", "door", 4)
    for x in [-0.861, 0, 0.86]:
        for sign in [-1, 1]:
            box((x + 0.03 * sign, 1.19, -7.889), (0.009, 2.26, 0.015), "cedar", group="door")
    ring(
        0.71,
        1.113,
        [(0.016, -7.825), (0.022, -7.83), (0.03, -7.857), (0.042, -7.857), (0.053, -7.869)],
        "brass",
        24,
    )
    ring(0.71, 1.018, [(0.002, -7.845), (0.012, -7.845), (0.021, -7.858)], "iron", 20)
    # Ribbed lamps with sloping roof, glazed body and projecting finials.
    for side in [-1, 1]:
        x = side * 1.51
        for i in range(7):
            a = i * pi * 2 / 7
            stem(
                b,
                (x + 0.128 * cos(a), 2.158, -7.28 + 0.127 * sin(a)),
                (x, 2.322, -7.28),
                0.022,
                0.009,
                "court",
                "bronze",
                4,
            )
            stem(
                b,
                (x + 0.116 * cos(a), 1.705, -7.28 + 0.116 * sin(a)),
                (x, 1.581, -7.28),
                0.021,
                0.008,
                "court",
                "bronze",
                4,
            )
        for y in [1.573, 2.34]:
            b.ball((x, y, -7.28), 0.032, "brass", n=6)
        for q in [-0.063, 0, 0.063]:
            box((x + q, 1.936, -7.185), (0.006, 0.34, 0.013), "bronze")
        for y in [1.81, 1.85, 2.02, 2.06]:
            box((x, y, -7.18), (0.181, 0.009, 0.012), "bronze")
        # Raking and nested reveals at the portal.
        for p, w, z, mat in [
            (1.01, 0.024, -7.537, "cedar"),
            (1.151, 0.035, -7.536, "stone"),
            (1.272, 0.047, -7.517, "ivory"),
        ]:
            box((side * p, 1.21, z), (w, 2.415, 0.054), mat)
    box((0, 2.536, -7.489), (2.48, 0.11, 0.05), "relief", scale=0.44)
    for x in np.arange(-1.13, 1.15, 0.108):
        box((x, 2.803, -7.479), (0.072, 0.117, 0.143), "cedar")
    # Aged stone headers, narrow mouldings and incised capitals.
    for x in [-7, -4.4, -1.8, 1.8, 4.4, 7]:
        for y, w, h, mat in [
            (0.116, 0.511, 0.022, "ivory"),
            (0.248, 0.446, 0.019, "ivory"),
            (0.396, 0.435, 0.029, "stone"),
            (0.428, 0.415, 0.016, "ivory"),
            (2.512, 0.414, 0.029, "stone"),
            (2.55, 0.437, 0.041, "ivory"),
            (2.652, 0.433, 0.17, "relief"),
            (2.756, 0.443, 0.04, "ivory"),
            (2.818, 0.462, 0.052, "stone"),
            (2.891, 0.49, 0.049, "ivory"),
        ]:
            box((x, y, -4.8), (w, h, w), mat, scale=0.464)
        for k in range(8):
            box((x + (k - 3.5) * 0.0575, 2.951, -4.569), (0.039, 0.076, 0.048), "ivory", scale=0.74)
    for y, z, h, depth, m in [
        (3.437, -4.565, 0.083, 0.17, "stone"),
        (3.525, -4.487, 0.099, 0.149, "relief"),
        (3.603, -4.467, 0.055, 0.153, "ivory"),
        (3.84, -4.46, 0.033, 0.103, "oak"),
        (3.887, -4.426, 0.041, 0.163, "cedar"),
    ]:
        box((0, y, z), (15.99, h, depth), m, scale=0.615 if m == "relief" else 1.11)
    # Tiled coping, louvred shutters and raised upper-story sills.
    for i in range(96):
        x = (i - 47.5) / 6
        for k in range(6):
            t = pi * k / 6
            v = pi * (k + 1) / 6

            def pt(a, z):
                return (x + 0.083 * cos(a), 4.046 + 0.058 * sin(a) + (z + 4.34) * -0.19, z)

            b.face(
                [pt(t, -4.3), pt(v, -4.3), pt(v, -4.754), pt(t, -4.754)],
                "clay",
                color=0.84 + 0.14 * cos(i * 121.1),
            )
    for x, z, w, top in [
        (-6.45, -10, 6.1, 7.35),
        (6.8, -10.8, 5.35, 6.85),
        (-10.7, 3.8, 2.25, 5.7),
        (10.5, 5, 2.6, 6.1),
    ]:
        box((x, top - 0.157, z + 1.08), (w + 0.18, 0.116, 0.172), "cedar")
        for a in np.arange(x - w / 2 + 0.68, x + w / 2 - 0.33, 1.32):
            mould(a, top - 1, z + 1.074, 0.814, 1.21, 0.081, 0.052, "ivory", "court")
            box((a, top - 1.605, z + 1.132), (0.9, 0.091, 0.273), "ivory")
            for sx in [-1, 1]:
                u = a + sx * 0.503
                box((u, top - 1, z + 1.076), (0.151, 1.144, 0.105), "cedar")
                for j in range(14):
                    box((u, top - 1.489 + j * 0.075, z + 1.142), (0.136, 0.038, 0.044), "oak")
    # Terracotta collars and isolated leaves around the vessel bases.
    b.lathe([(0.236, 0.253), (0.269, 0.296), (0.267, 0.309), (0.258, 0.311)], "stone", "potrim", 28)
    b.lathe([(0.312, 0.47), (0.325, 0.48), (0.326, 0.497), (0.314, 0.501)], "glaze", "potrim", 28)
    b.instances["potrim"] = b.instances["pot"].copy()
    rng = np.random.default_rng(435)
    for o in b.objects:
        if o["name"] not in ("trunk", "pot"):
            continue
        for _ in range(int(rng.integers(5, 14))):
            a = rng.uniform(0, 2 * pi)
            d = rng.uniform(0.34, 1.24)
            p = np.array([o["x"] + d * cos(a), 0.0021 + rng.uniform(0, 0.002), o["z"] + d * sin(a)])
            if abs(p[0]) > 10.8 or abs(p[2]) > 7.26 or max(abs(p[0]), abs(p[2])) < 3.4:
                continue
            t = rng.uniform(0, 2 * pi)
            u = np.array([cos(t), 0, sin(t)]) * rng.uniform(0.034, 0.076)
            v = np.array([-sin(t), 0, cos(t)]) * rng.uniform(0.012, 0.025)
            b.face([p - u, p + v, p + u + [0, 0.007, 0], p - v], "litter", color=rng.uniform(0.54, 1))
