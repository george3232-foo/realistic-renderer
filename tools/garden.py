"""Branch, frond and trailing-bloom geometry for the court. All coordinates in metres."""

from math import sin, cos, pi
from random import Random
import numpy as np
from geometry import unit

Y = np.array([0.0, 1.0, 0.0])


def radial(a):
    return np.array([cos(a), 0.0, sin(a)])


def stem(b, p, q, r0, r1, group, mat="bark", steps=6):
    p = np.array(p)
    q = np.array(q)
    d = unit(q - p)
    s = unit(np.cross(d, Y if abs(d[1]) < 0.9 else [1, 0, 0]))
    t = np.cross(d, s)

    def circle(k):
        a = k * 2 * pi / steps
        return s * cos(a) + t * sin(a)

    for i in range(steps):
        u = circle(i)
        v = circle(i + 1)
        a = i / steps
        c = (i + 1) / steps
        h = np.linalg.norm(q - p) / max(r0 * 6, 0.26)
        b.face(
            [p + u * r0, p + v * r0, q + v * r1, q + u * r1],
            mat,
            group,
            uv=[(a, 0), (c, 0), (c, h), (a, h)],
            normal=[u, v, v, u],
        )


def card(b, p, u, v, mat, group, uv=(0, 0, 1, 1), tint=1.0, curve=0.0):
    x1, y1, x2, y2 = uv
    a, bottom, c, top = p - u - v, p + u - v, p + u + v, p - u + v
    b.face(
        [a, bottom, c + curve * Y, top - curve * Y],
        mat,
        group,
        uv=[(x1, y2), (x2, y2), (x2, y1), (x1, y1)],
        color=tint,
    )


def garden(b):
    rng = Random(2615)
    uni = rng.uniform
    # Bent trunk and asymmetric forks, each ending in several smaller leafy sprays.
    root = np.array([0.0, 0.0, 0.0])
    knee = np.array([0.05, 1.05, -0.046])
    split = np.array([-0.03, 1.64, 0.05])
    stem(b, root, knee, 0.152, 0.113, "orange", steps=10)
    stem(b, knee, split, 0.115, 0.094, "orange", steps=9)
    for i in range(9):
        a = i * 2.4
        d = radial(a)
        q = split + uni(0.36, 0.82) * d + Y * uni(0.52, 1.36)
        stem(b, split, q, 0.069, 0.037, "orange")
        for k in range(5):
            angle = a + uni(-1.48, 1.48)
            end = q + radial(angle) * uni(0.31, 0.80) + Y * uni(-0.04, 1.05)
            stem(b, q, end, 0.037, 0.009, "orange", steps=5)
            for j in range(6):
                t = angle + uni(-1.4, 1.4)
                dd = radial(t)
                side = radial(t + pi / 2)
                point = end + dd * uni(-0.28, 0.27) + Y * uni(-0.18, 0.23)
                card(
                    b,
                    point,
                    side * uni(0.22, 0.39),
                    dd * uni(0.12, 0.35) + Y * uni(0.13, 0.41),
                    "spray",
                    "orange",
                    tint=uni(0.74, 1),
                    curve=uni(-0.10, 0.10),
                )
            if rng.random() < 0.54:
                o = end - Y * 0.119
                b.ball(o, 0.046, "fruit", "orange", 5)
    for i, (x, z) in enumerate([(-6.55, 4.69), (6.55, 4.69), (-6.55, -1.1), (6.55, -1.1)]):
        b.instance("orange", (x, 0, z), i * 1.57, (uni(0.9, 1.08), uni(0.89, 1.11), uni(0.89, 1.12)))
    # Background trees share a layered crown with translucent outer leaves, crossed central cards and arching trunk.
    for i in range(13):
        a = i * 2.4
        d = radial(a)
        u = radial(a + pi / 2)
        f = uni(0.23, 0.87)
        card(
            b,
            d * (0.79 - f * 0.69) + Y * (0.67 + f * 0.55),
            u * uni(0.48, 0.88),
            Y * uni(0.49, 0.88) + d * uni(-0.35, 0.35),
            "green",
            "crown",
            tint=uni(0.58, 0.99),
            curve=uni(-0.12, 0.12),
        )
    b.lathe([(0.129, 0), (0.068, 2.2), (0.018, 4.5)], "bark", "trunk", 9)
    for i in range(120):
        s = (-1) ** i
        if i < 4:
            x = s * 6.55
            z = 4.69 if i < 2 else -1.1
            wide = 1.55
            high = 1.29
            lift = 1.96
        elif i < 8:
            x = s * 10.16
            z = 6 if i < 6 else -5
            wide = 0.84
            high = 0.76
            lift = 1.41
            b.objects.append(dict(name="trunk", x=x, z=z, w=0.36, d=0.36))
        else:
            if i < 57:
                x = uni(-17, 17)
                z = uni(10.5, 16)
            elif i < 92:
                x = uni(-18, 18)
                z = uni(-21, -14.5)
            else:
                x = s * uni(14, 20)
                z = uni(-10, 9)
            size = uni(1.11, 2.83)
            high = uni(0.91, 1.4) * size
            wide = size * uni(0.83, 1.5)
            lift = size * uni(0.5, 1.02)
        b.instance("crown", (x, lift, z), uni(0, pi * 2), (wide, high, wide))
        if i >= 4:
            b.instance("trunk", (x, 0, z), uni(0, pi), (1.0, (lift + high) / 4.5, 1.0))
    for s in [-1, 1]:
        for z in (4.69, -1.1):
            b.objects.append(dict(name="trunk", x=s * 6.55, z=z, w=0.44, d=0.44))
    # Dense individual leaf blades and five-petal blossoms. UV bounds from the periwinkle scan.
    leaf = [
        (0.56, 0.644, 0.75, 0.766),
        (0.625, 0.817, 0.874, 0.997),
        (0.317, 0.783, 0.62, 0.994),
        (0.596, 0.053, 0.758, 0.155),
        (0.197, 0.105, 0.373, 0.2),
    ]
    petal = [(0.285, 0.228, 0.537, 0.506), (0.78, 0.567, 0.981, 0.798)]

    def spray(p, q, g, count):
        p = np.asarray(p)
        q = np.asarray(q)
        v = q - p
        stem(b, p, q, 0.006, 0.002, g, "stalk", 4)
        for j in range(count):
            k = (j + 1.0) / count
            a = j * 2.43 + q[0] + q[2]
            vec = radial(a)
            side = radial(a + pi / 2)
            l = uni(0.041, 0.085)
            tip = p + v * k
            u = (vec + Y * uni(-0.44, 0.74)) * l
            card(
                b,
                tip + u * 0.75,
                u,
                (side + Y * uni(-1, 1)) * l * 0.59,
                "flower",
                g,
                rng.choice(leaf),
                uni(0.58, 0.96),
                curve=uni(-0.018, 0.018),
            )
        for j in range(rng.randint(1, 4)):
            a = uni(0, pi * 2)
            l = uni(0.028, 0.05)
            vec = radial(a)
            side = radial(a + pi / 2)
            card(
                b,
                q + vec * uni(0.0, 0.058) + Y * uni(-0.012, 0.031),
                side * l,
                (Y + vec * uni(0.03, 1.31)) * l,
                "flower",
                g,
                rng.choice(petal),
                uni(0.83, 1),
            )

    # Irregular pot crowns, no rectangular blocked silhouettes.
    for k in range(20):
        a = uni(0, 2 * pi)
        p = Y * 0.492 + radial(a) * 0.061
        tip = Y * uni(0.71, 1.35) + radial(a) * uni(0.1, 0.47)
        spray(p, tip, "bloom", 10)
    # Vines grow around the tiled parapet from rooted pots. Vary the termination of each tendril.
    for k in range(18):
        p = np.array([uni(-0.47, 0.47), 0.02, uni(-0.12, 0.02)])
        q = p + np.array([uni(-0.19, 0.19), uni(0.09, 0.32), uni(0.10, 0.21)])
        spray(p, q, "trailing", 7)
        for j in range(rng.randint(1, 4)):
            end = q + np.array([uni(-0.122, 0.112), uni(-0.33, -0.12), uni(0.005, 0.083)])
            spray(q, end, "trailing", 8)
            q = end
    for i, x in enumerate([-7.1, -6.27, -5.3, -4.9, -3.42, 2.71, 3.49, 5.75, 6.39, 7.15]):
        b.box((x, 4.095, -4.571), (0.68, 0.167, 0.255), "clay", scale=1.5)
        b.instance(
            "trailing",
            (x, 4.166, -4.457),
            uni(-0.15, 0.15),
            (uni(0.85, 1.39), uni(0.77, 1.57), uni(0.88, 1.03)),
        )
    # Feather palms standing outside the courtyard, with slender segmented arching fronds.
    stem(b, (0, 0, 0), (0.16, 3, -0.17), 0.209, 0.147, "palm", steps=10)
    stem(b, (0.16, 3, -0.17), (0.41, 6.62, 0), 0.155, 0.168, "palm", steps=10)
    for j in range(19):
        angle = j * 2.409
        d = radial(angle)
        u = radial(angle + pi / 2)
        o = np.array([0.41, 6.55, 0])
        size = uni(2.3, 3.57)
        slope = uni(-0.62, 0.85)

        def frond(t):
            return o + size * (
                t * d * (1 - 0.34 * abs(slope)) + Y * ((0.72 + slope) * t - 0.95 * t * t)
            )

        for i in range(6):
            stem(
                b,
                frond(i / 6),
                frond((i + 1) / 6),
                0.031 - 0.004 * i,
                0.027 - 0.004 * i,
                "palm",
                "stalk",
                4,
            )
        for i in range(26):
            t = 0.098 + 0.89 * i / 26
            p = frond(t)
            q = frond(t + 0.028)
            for sign in [-1, 1]:
                span = uni(0.75, 1.07) * sin(t * pi) ** 0.65
                end = p + span * (u * sign * 0.49 + d * 0.39 - Y * uni(0.39, 0.74))
                b.face([p, q, end + 0.024 * d, end], "leaf", "palm", color=uni(0.60, 1))
    for x, z, s in [
        (-4.33, 10.3, 1.19),
        (6.15, 10.36, 0.95),
        (-9, 12, 1.33),
        (-9.5, -13.5, 1.33),
        (3.92, -14.5, 1.23),
        (10.2, -12.9, 1.4),
    ]:
        b.instance("palm", (x, 0, z), uni(0, 6), (s, s, s))
