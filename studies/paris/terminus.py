"""The terminal street, tapered clock pavilion, bowed corner and its roofscape."""

from math import pi, sin, cos, tan
import random
from kit import Part
from detail import string, window, baluster, pediment, pipe, L, I, E, flowerbox
from facades import block, chimney, lights, street, roof


def clock(b):
    p = Part(b, "Pavillon", (19.84, 3.632, -202), 0.715)
    p.box(0, 13.014, 0, 3.677, 33.292, 3.677, "Course", 0.97)
    p.box(0, 26.97, 0, 3.78, 2.29, 3.78, L, 0.83)
    for y, w, h, m, v in [
        (25.07, 4.12, 0.32, L, 0.99),
        (25.39, 4, 0.13, "Zinc", 0.64),
        (28.21, 4.01, 0.27, "Slate", 0.64),
        (28.44, 4.28, 0.33, L, 0.65),
        (29.26, 4.17, 1.11, L, 1),
        (29.78, 4.42, 0.21, "Zinc", 0.58),
        (29.95, 4.74, 0.19, L, 1),
        (30.12, 4.54, 0.26, "Slate", 0.55),
        (30.31, 4.79, 0.205, "Zinc", 0.71),
        (30.49, 4.58, 0.12, L, 0.97),
        (30.61, 4.78, 0.15, "Slate", 0.72),
    ]:
        p.box(0, y, 0, w, h, w, m, v)
    for j in range(4):
        q = p.at(0, 0, 0, j * pi / 2)
        q.box(0, 26.99, 1.91, 3.51, 2.1, 0.132, "Iron", 0.87)
        for sign in [-1, 1]:
            q.box(1.58 * sign, 26.93, 2.01, 0.233, 2.59, 0.26, L, 0.77)
            for t in [25.85, 27.99]:
                q.box(1.58 * sign, t, 2.045, 0.37, 0.2, 0.377, L, 0.98)
        for k in range(-4, 5):
            q.box(k * 0.468, 28.27, 2.1, 0.186, 0.32, 0.283, L, 0.78)
        q.rod((0, 26.98, 1.94), (0, 26.98, 2.127), 1.099, L, 0.91, 32, 1.064, True)
        q.front(0, 26.98, 2.143, 2.088, 2.088, "Clock")
        q.anchor("dial", 0, 26.98, 2.143)
        q.face(
            [
                (-2.037, 30.68, 2.037),
                (2.037, 30.68, 2.037),
                (0.502, 35.408, 0.502),
                (-0.502, 35.408, 0.502),
            ],
            "Slate",
            0.72,
            [(0, 0), (4.08, 0), (2.55, 8.5), (1.53, 8.5)],
        )
        q.rod((-2.037, 30.68, 2.037), (-0.502, 35.408, 0.502), 0.071, "Zinc", 1, 7)
        q.rod((0, 30.68, 2.044), (0, 35.408, 0.506), 0.037, "Zinc", 0.85, 5)
    p.box(0, 35.46, 0, 1.034, 0.116, 1.034, "Zinc", 0.72)
    p.anchor("cupola", 0, 35.518, 0)


def lastrow(b):
    p = Part(b, "Rue des Horloges", (17.2, 0, -174), 0.018)
    levels = (0, 3.65, 6.54, 9.84, 13.62, 16.75, 19.49)
    block(p, 32.0, 11, levels, "cross", 65, 2.146)
    p.face(
        [(-15, 21.633, -1.56), (15, 21.633, -1.56), (14, 23.51, -5.6), (-14, 23.51, -5.6)],
        "Zinc",
        1,
    )
    for i in range(31):
        x = -15 + i
        p.rod((x, 21.667, -1.56), (x, 23.523, -5.6), 0.047, "Zinc", 0.32, 5)
    # Zinc attic extension, skylight, parapet and terracotta pots.
    p.box(0.378, 22.69, -3.52, 5.55, 3.72, 3.23, "Course", 0.92)
    p.box(0.378, 24.56, -3.52, 5.74, 0.117, 3.44, "Slate", 0.76)
    for j in range(4):
        p.front(-1.27 + 1.127 * j, 23.879, -1.89, 0.87, 0.952, "Glass", 0.29 if j != 2 else 0.083)
    baluster(p, 0.378, 24.6185, -2.06, 5.38, 0.671)
    for j, x in enumerate((-12.92, -9.81, -6.35, -4.14, -2.31, 0.766, 1.46, 3.95, 6.47, 11.18)):
        chimney(
            p,
            x,
            20.026,
            -0.81 - j % 2,
            1.94 + 2.866 * ((j * 5 + 2) % 7) / 6,
            0.81 if j % 4 else 1.25,
            1 if j % 3 else 3,
        )
    for i in range(3):
        p.box(-0.17 + i * 1.86, 1.32, 0.041, 1.7, 2.45, 0.111, "Glass", (0.82, 0.59, 0.21))
    for j, x in enumerate((-8.6, 2.94, -5.77, -0.16, -8.4)):
        flowerbox(p, x, levels[[4, 2, 2, 4, 2][j]] + 0.093, 0.33, 1.22, 50 + j)
    p.anchor("rear eave", 0, 19.49, 0)


def corner(b):
    # Five curved segments. The tangent widths coincide at the outside arris.
    p = Part(b, "Rotonde", (-0.35, 0, -140))
    angle = pi / 5
    radius = 4.01
    w = 2 * radius * tan(angle / 2)
    r = random.Random(76)
    levels = [0, 3.48, 7.15, 10.86, 14.44, 17.32, 19.97]
    for i in range(-2, 3):
        radial = p.at(0, 0, 0, i * angle)
        a = radial.at(0, 0, radius)
        a.box(0, 9.94, -1.17, w, 19.88, 1.295, "Course", 0.81)
        for j, (low, high) in enumerate(zip(levels, levels[1:])):
            W = 1.33 if j in (2, 3) else 1.122
            x = (w + W) / 4
            h = high - low
            mid = (low + high) / 2
            for k in (-x, x):
                a.box(k, mid, -0.268, (w - W) * 0.5, h, 0.536, "Course", 1, "frl")
            a.box(0, low + 0.202, -0.25, W, 0.404, 0.5, L, 1, "ft")
            a.box(0, high - 0.298, -0.25, W, 0.596, 0.5, L, 0.986, "fb")
            window(a, 0, low + 0.404, high - 0.596, 0, W, j * 5 + i, r, False, True, False, j == 0)
            if j in (2, 3, 4):
                baluster(a, 0, low + 0.374, 0.204, W + 0.27, 0.684, False)
            if j == 2:
                pediment(a, 0, high - 0.485, 0.146, 1.696, 0.443)
            if j == 3:
                for sign in (-1, 1):
                    a.place("Modillion", sign * 0.767, high - 0.162, 0, scale=(0.79, 0.68, 0.44))
            if j in (2, 5):
                d = 0.651 if j != 5 else 0.42
                width = 2 * (radius + d) * tan(angle / 2)
                string(a, 0, low + 0.109, 0, width, 0.369, d, 0.938)
                baluster(a, 0, low + 0.2935, d - 0.06, width - 0.026, 0.89, True)
                for sign in (-1, 1):
                    a.place("Modillion", sign * 0.801, low - 0.032, 0, scale=(0.74, 0.66, d * 0.85))
        string(a, 0, 19.91, 0, w + 0.18, 0.27, 0.304)
        a.box(0, 20.34, -0.016, w, 0.633, 0.26, L, 1)
        for j in range(-4, 5):
            a.box(j * 0.288, 20.32, 0.134, 0.119, 0.562, 0.126, L, 0.91)
        string(a, 0, 20.71, 0, w + 0.213, 0.159, 0.412)
        radial.face(
            [
                (-w / 2, 20.73, radius),
                (w / 2, 20.73, radius),
                (0.82, 23.27, 2.52),
                (-0.82, 23.27, 2.52),
            ],
            "Slate",
        )
        if i == 1:
            a.box(0, 21.356, -0.721, 1.304, 1.461, 1.51, L, 0.974)
            a.front(0, 21.312, 0.045, 0.744, 1.22, "Glass", 0.051)
            a.arch(0, 21.911, 0.138, 0.646, 0.175, 0.343, L, 0.924, 16, 0.594)
            pediment(a, 0, 22.284, 0.096, 1.49, 0.438)
        if i == 0:
            for j in range(12):
                y = 4.22 + j * 0.502
                a.box(1.11, y, 0.047, 0.304, 0.457, 0.104, L, 0.973)
        if i in (0, 1):
            a.box(0, 19.941, -0.105, w + 0.046, 1.143, 0.606, L, 0.96)
        if i in (-1, 1):
            pipe(a, -w / 2 + 0.063, 20.84)
        if i == 0:
            lights(a, -0.726, 11.022)
            a.box(-0.437, 4.01, 0.081, 0.563, 0.451, 0.161, "Iron", (0.36, 0.41, 0.98))
            a.front(0, 3.01, 0.055, 0.36, 0.71, "Glass", (0.84, 0.63, 0.19))
        if i == 2:
            flowerbox(a, 0.33, 17.6135, 0.155, 1.288, 231)
    p.box(0, 11.23, -2.561, 6.546, 22.46, 5.45, "Course", 0.98)
    p.box(0, 23.28, 0, 5.16, 0.137, 5.19, "Zinc", 0.82)
    chimney(p, 0.823, 23.348, 1.1, 2.348, 1.532, 3)
    p.anchor("corner eave", 0, 19.91, radius)


def ground(b):
    p = Part(b, "Chaussee")
    p.box(0, -0.33, -372, 428, 0.42, 900, "Asphalt", 0.885)
    for right in (False, True):
        g, w = street(
            b, "Pavement East" if right else "Pavement West", -26, 137 if right else 117, right
        )
        g.box(0, -0.06, 0.953, w, 0.12, 2.78, "Limestone", 0.481)
        g.box(0, -0.112, 2.43, w, 0.105, 0.167, "Course", 0.71)
        g.box(0, -0.115, 2.664, w, 0.015, 0.289, "Zinc", 0.48)
        # Use deeper muter masonry on the far side of the camera. This is the
        # street approach; no walkable interiors behind the shutters.
        g, w = street(
            b, "Return East" if right else "Return West", -29, 12.5 if right else 30.5, right
        )
        g.box(0, 10.53, -5.011, w, 21.06, 10.022, "Course", 0.72)
        count = round(w / 3.16)
        for j in range(count):
            x = w * ((j + 0.5) / count - 0.5)
            for k in range(6):
                y = 1.76 + k * 3.52
                g.front(x, y, 0.018, 1.636, 2.451, "Glass", 0.038 if (k + j) % 4 else 0.27)
                g.box(x, y, 0.063, 0.061, 2.51, 0.108, E, 0.72)
                g.box(x, y + 0.454, 0.057, 1.642, 0.063, 0.089, E, 0.79)
                g.box(x, y - 1.279, 0.071, 1.914, 0.102, 0.274, L, 0.961)
                if k in (2, 4):
                    baluster(g, x, y - 1.218, 0.193, 1.822, 0.823)
        for k in [1, 2, 4, 5, 6]:
            string(g, 0, k * 3.51, 0, w, 0.31, 0.326)
        roof(g, w, 21.06, 2.78, count // 2, "plain", random.Random(18))
    p.box(0, -0.06, -780, 201, 0.12, 213, "Course", 0.54)
    p.box(3.6, -0.06, -164, 54, 0.12, 22, "Course", 0.538)
    p.box(-5, -0.06, -135.62, 18.76, 0.12, 35.24, "Limestone", 0.52)
    for k in range(20):
        u = -13.89 + k * 0.93
        p.box(u, -0.114, -121, 0.31, 0.012, 4.2, E, 0.855)


def model(b):
    ground(b)
    corner(b)
    lastrow(b)
    clock(b)
