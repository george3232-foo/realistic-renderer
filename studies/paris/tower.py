"""A four-sided, open Eiffel lattice with nested leg trusses and lift towers."""

from math import pi, cos, sin, sqrt
from kit import Part, mix

# Outside chord radius from the centre, measured along a side of the square.
SECTIONS = [
    (0, 64.2),
    (18, 52),
    (40, 43),
    (57, 37),
    (74, 30.9),
    (95, 24),
    (115, 18.3),
    (135, 15.2),
    (158, 12.7),
    (181, 10.45),
    (200, 9.2),
    (240, 6.66),
    (264, 5.5),
    (276, 6.65),
]


def width(y):
    for (a, l), (b, r) in zip(SECTIONS, SECTIONS[1:]):
        if y <= b:
            return l + (r - l) * (y - a) / (b - a)
    return SECTIONS[-1][1]


def truss(b):
    g = Part(b, "Eiffel Trusses")

    def beam(a, c, r=0.22, tone=0.83, n=4):
        g.rod(a, c, r, "Tower", tone, n)

    def P(y, x):
        return (width(y) * x, y, width(y))

    rows = [
        0,
        14,
        28,
        42,
        57,
        69,
        81,
        93,
        104,
        115,
        126,
        137,
        148,
        159,
        170,
        181,
        192,
        202,
        212,
        222,
        232,
        242,
        251,
        259,
        267,
        276,
    ]
    for i, (a, c) in enumerate(zip(rows, rows[1:])):
        size = max(0.283, min(0.57, width(a) * 0.038))
        wa, wc = width(a), width(c)

        # Each quadrant has its own four-chord open girder, continuing past the decks.
        def corner(y, j, k):
            half = width(y)
            w = min(9.8, half * 0.37)
            return half - j * w, y, half - k * w

        for j, k in [(0, 0), (1, 0), (1, 1), (0, 1)]:
            rp = size * (1.35 if j == k == 0 else 0.85)
            beam(corner(a, j, k), corner(c, j, k), rp, 1 if j == 0 else 0.71, 5)
        for d in range(2):

            def limb(t, j):
                return mix(corner(a, j * (1 - d), j * d), corner(c, j * (1 - d), j * d), t)

            cnt = 2 if a < 72 else 3
            for k in range(cnt):
                beam(limb(k / cnt, k % 2), limb((k + 1) / cnt, 1 - k % 2), size * 0.51, 0.94, 3)
                beam(limb(k / cnt, 0), limb(k / cnt, 1), size * 0.36, 0.91, 3)
        if a < 57:
            continue
        beam(P(a, -1), P(a, 1), size * 0.93, 0.78)
        beam(P(a + 0.61, -1), P(a + 0.61, 1), size * 0.37, 0.64, 3)
        # Large and small X-braces on the external faces. Openings widen at the haunches.
        for sign in (-1, 1):
            A = P(a, sign * 0.94)
            B = P(a, 0)
            C = P(c, -0.015 * sign)
            D = P(c, 0.94 * sign)
            beam(A, C, size * 0.89, 0.96)
            beam(B, D, size * 0.73, 0.65)
            for j in range(3):
                u = j / 3
                v = (j + 1) / 3
                beam(
                    mix(A, C, u),
                    mix(A, D, (u + v) * 0.5) if j < 2 else mix(B, C, v),
                    size * 0.32,
                    0.97,
                    3,
                )
                beam(mix(B, D, u), mix(B, C, (u + v) * 0.5), size * 0.36, 0.95, 3)
        beam(P(a, 0), P(c, 0), size * 0.64, 0.76)
        if a >= 115:
            for j in range(7):
                beam(P(a, j / 3.5 - 1), P(a + 0.61, (j + 1) / 3.5 - 1), 0.081, 0.84, 3)
    # Curving lower decorative arch; near its spring line the feet have separate foundations.
    for i in range(25):

        def arch(t, h):
            a = t * pi / 25
            return 49 * cos(a), 12 + 39 * sin(a) + h, 50 - 14 * sin(a)

        for h in (0, 2.15):
            beam(arch(i, h), arch(i + 1, h), 0.55, 1)
        beam(arch(i, 0), arch(i + 1, 2.15), 0.23)
        u = arch(i, 2.15)
        beam(u, (u[0] * 0.77, 56, 37), 0.18, 0.82)
    for y, h, w in ((57, 3.9, 38.2), (115, 5.35, 19.65), (276, 3.58, 7.79)):
        # Box girders with a continuous lip, repeating brackets and handrails.
        g.box(0, y - 1.94, w - 0.73, w * 2, h, 1.52, "Tower", 0.77)
        for k, d, col in (
            (-h * 0.5 - 1.97, 0.41, 0.65),
            (-0.1, 0.73, 1),
            (0.62, 0.51, 0.98),
            (2.9, 0.31, 0.83),
        ):
            g.box(0, y + k, w, w * 2 + 0.66, d, 0.62, "Tower", col)
        n = max(10, round(w * 1.23))
        for j in range(n):
            x = -w + 2 * w * (j + 0.5) / n
            g.box(x, y - 1.96, w + 0.11, 0.19, h + 0.21, 0.31, "Tower", 0.97)
            beam((x, y + 0.65, w), (x, y + 3, w), 0.106, 0.81)
            if y != 276:
                beam((x, y - 5, w - 1.58), (x, y - 0.2, w), 0.38, 0.83)
    # Horizontal lace and lightweight walkways at the neck and summit.
    for y, w, h in ((103, 21.7, 3.74), (194, 8.96, 1.34), (270, 6.07, 1.3), (280, 7.32, 1.6)):
        for j in (0, h):
            g.box(0, y + j, w, 2 * w, 0.35, 0.45, "Tower", 0.99)
        n = round(w * 1.1)
        for j in range(n):
            a = -w + j * 2 * w / n
            c = a + 2 * w / n
            beam((a, y, w), (c, y + h, w), 0.19, 1)
            beam((a, y + h, w), (c, y, w), 0.19, 0.99)
    g.box(59.928, 3, 59.928, 14.99, 6, 14.99, "Limestone", 0.63)
    # Oblique elevator structure and the round steel columns behind the lower platform.
    for y, y1 in [(0, 57), (57, 115)]:
        beam((width(y) - 5, y, width(y) - 5), (width(y1) - 5, y1, width(y1) - 5), 1.18, 0.53, 6)
    for k in range(4):
        b.instance(g.g, (14.85, 0, -780), 0.52 + k * pi * 0.5, (0.927, 1, 0.927))


def model(b):
    truss(b)
    g = Part(b, "Eiffel Summit", (14.85, 0, -780), 0.52)
    for x in (-1.53, 1.53):
        for z in (-1.74, 1.74):
            g.box(x, 195, z, 0.93, 160, 0.86, "Tower", 0.61)
            g.box(x * 0.57, 195, z, 0.17, 160, 0.24, "Tower", 0.98)
    for j in range(55):
        h = 116 + j * 2.86
        g.rod((-1.53, h, 1.64), (1.53, h + 2.86, 1.64), 0.18, "Tower", 0.6)
        g.box(0, h, 0, 3.5, 0.2, 3.87, "Tower", 0.82)
    for y, w, h in [
        (57, 37.2, 2.5),
        (115, 18.2, 2.65),
        (193, 4.8, 4.55),
        (276, 7.16, 2.28),
        (280, 6.76, 2.75),
        (284, 5.22, 2.85),
    ]:
        g.box(0, y - 1.2, 0, w * 2, h, w * 2, "Tower", 0.56)
        g.box(0, y + 0.3, 0, w * 2.05, 0.61, w * 2.05, "Tower", 0.98)

    def mast(y, h, r, r2, col=0.81):
        g.rod((0, y, 0), (0, y + h, 0), r, "Tower", col, 12, r2, True)

    mast(282, 10, 5.6, 1.63, 0.67)
    mast(292, 9, 1.76, 1.22)
    mast(301, 17, 0.86, 0.56, 0.47)
    mast(318, 6, 0.32, 0.075)
    for i in range(4):
        p = g.at(0, 0, 0, i * pi / 2)
        for k in range(-3, 4):
            p.rod((k * 2.29, 278, 7.12), (k * 0.56, 293, 1.21), 0.21, "Tower", 0.95)
            p.rod(
                (k * 2.29, 281, 7.12), (k * 2.29, 285 + abs(k) * 0.35, 7.12), 0.135, "Tower", 0.64
            )
        p.box(0, 283, 6.99, 13.98, 0.44, 0.61, "Tower", 0.78)
        p.rod((0, 319, 0.52), (0, 317, 2.38), 0.123, "Tower", 0.6)
    for y, w in [
        (286, 4.41),
        (290, 2.87),
        (293, 2.1),
        (296, 1.94),
        (300, 1.82),
        (302, 1.36),
        (317.2, 1.97),
        (318.3, 1.37),
        (321, 0.49),
    ]:
        mast(y, 0.45, w, w, 0.66)
        for i in range(8):
            x, z = cos(i * pi / 4) * w, sin(i * pi / 4) * w
            g.rod((x, y - 0.27, z), (x, y + 1, z), 0.1, "Tower", 0.7)
    for a in range(4):
        p = g.at(0, 0, 0, pi * a / 2)
        p.base("tower foot", 59.928 * 0.927, 0, 59.928 * 0.927, 14.99 * 0.927, 14.99 * 0.927)
    g.anchor("mast", 0, 324, 0)
    g.anchor("summit", 0, 276, 0)
    g.anchor("second floor", 0, 115, 0)
