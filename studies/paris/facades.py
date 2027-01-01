"""Street elevations: punched ashlar, French windows, oriels, mansards and stacks."""

from math import pi, atan, sin, cos, sqrt
import random
from kit import Part
from detail import L, E, I, fittings, string, balcony, baluster, pipe, pediment, window, flowerbox

WEST = atan(1 / 0.131)
EAST = atan(1 / 0.121) - pi


def street(b, name, start, end, right=False):
    d = (start + end) * 0.5
    a = EAST if right else WEST
    x = 1.72 + 0.121 * d if right else -16.15 + 0.131 * d
    return Part(b, name, (x, 0, -d), a), (end - start) / abs(sin(a))


def chimney(p, x, y, z, h, w=1.23, n=3):
    p.box(x, y + h * 0.5, z, w, h, 0.68, "Course", 0.89)
    p.box(x, y + h, z, w + 0.153, 0.147, 0.85, L, 0.53)
    p.box(x, y + h + 0.101, z, w + 0.18, 0.056, 0.87, "Slate", 0.57)
    for k in range(n):
        u = x + (k - (n - 1) * 0.5) * 0.313
        size = 0.237 + 0.119 * ((k + int(x)) % 3)
        p.rod(
            (u, y + h + 0.129, z), (u, y + h + 0.129 + size, z), 0.111, "Clay", 0.81, 8, 0.093, True
        )
        p.rod(
            (u, y + h + 0.084 + size, z),
            (u, y + h + 0.135 + size, z),
            0.116,
            "Clay",
            0.56,
            8,
            0.116,
            True,
        )


def roof(p, w, y, h, count, style, r):
    slate = "Zinc" if style == "cross" else "Slate"
    # A steep lower pitch followed by a shallow zinc back pitch. Hip the ends.
    inset = min(1.21, w * 0.1)
    for side in [0, pi]:
        g = p.at(0, y, -5.0, side)
        g.face(
            [(-w / 2, 0, 5), (w / 2, 0, 5), (w / 2 - inset, h, 3.46), (-w / 2 + inset, h, 3.46)],
            slate,
            0.85,
        )
        g.face(
            [
                (-w / 2 + inset, h, 3.46),
                (w / 2 - inset, h, 3.46),
                (w / 2 - 2, h + 0.65, 0),
                (-w / 2 + 2, h + 0.65, 0),
            ],
            "Zinc",
            0.64,
        )
        g.box(0, h, 3.47, w - 2 * inset + 0.103, 0.093, 0.109, "Zinc", 0.72)
        q = g.at(w / 2, 0, 0, pi / 2)
        q.face([(-5, 0, 0), (5, 0, 0), (3.46, h, -inset), (-3.46, h, -inset)], slate, 0.79)
        q.face([(-3.46, h, -inset), (3.46, h, -inset), (0, h + 0.65, -2)], "Zinc", 0.68)
        for sign in [-1, 1]:
            q.rod((sign * 5, 0, 0), (sign * 3.46, h, -inset), 0.074, "Zinc", 0.94, 6)
    p.box(0, y, -0.041, w + 0.14, 0.12, 0.212, "Zinc", 0.67)
    for j in range(count):
        x = -w * 0.5 + w * (j + 0.5) / count
        rise = 1.70 if style != "grand" else 1.94
        a = p.at(x, y, -0.22)
        a.box(0, 0.5 * rise, -0.612, 1.35, rise, 1.13, "Slate", 0.81)
        a.front(0, 0.85, 0.009, 0.92, 1.26, "Glass", 0.064)
        for dx in [-0.58, 0.58]:
            a.box(dx, 0.825, 0.027, 0.189, rise, 0.217, E, 0.83)
        a.box(0, 0.85, 0.053, 0.06, 1.38, 0.06, E, 0.8)
        string(a, 0, rise - 0.074, -0.17, 1.482, 0.22, 0.379, 0.76)
        if j % 3 == 0 and style != "cross":
            pediment(a, 0, rise + 0.05, 0, 1.487, 0.39)
        else:
            a.box(0, rise + 0.07, -0.51, 1.535, 0.146, 1.47, "Zinc", 0.62)
    if style != "cross":
        for j in range(1, count, 2):
            chimney(
                p,
                -w / 2 + j * w / count,
                y + 0.92,
                -r.uniform(1.2, 1.74),
                r.uniform(1.45, h - 0.37),
                1.34,
                r.randrange(1, 4),
            )


def bay(p, x, w, levels, style, idx, r):
    grand = style == "grand"
    cross = style == "cross"
    right = style == "east"
    projecting = grand and idx % 5 == 0
    tone = r.uniform(0.86, 1)
    for k, (bottom, top) in enumerate(zip(levels, levels[1:])):
        floor = bottom + 0.06 if k > 0 else 0.17
        street = k == 0
        h = top - bottom
        wide = (1.72 if not grand else 1.66) if k != 5 else 1.32
        if street:
            wide = 1.554
        if cross:
            wide = 1.194 if k < 5 else 1.018
        if right:
            wide = 1.62
        if projecting and k >= 2:
            wide = 1.845
        low = floor + (0.065 if street else 0.18 if k <= 2 or k == 5 else 0.46)
        high = top - (0.44 if k < 2 else 0.63 if k < 5 else 0.32)
        thickness = 0.47
        mat = "Course" if (not grand or k < 2) else L
        # A single uninterrupted reveal per jamb. The adjoining bays share a pier.
        for sign in [-1, 1]:
            u = x + sign * (w + wide) * 0.25
            p.box(
                u,
                (top + bottom) / 2,
                -thickness / 2,
                (w - wide) / 2,
                h,
                thickness,
                mat,
                tone,
                "fl" if sign > 0 else "fr",
            )
        p.box(
            x, 0.5 * (low + bottom), -thickness / 2, wide, low - bottom, thickness, mat, tone, "ft"
        )
        p.box(x, (high + top) / 2, -thickness / 2, wide, top - high, thickness, mat, tone, "fb")
        if k <= 1 and not cross:
            # Individual projecting rusticated blocks. Real shaded beds sit
            # between the courses on both jambs of the lower gallery.
            courses = round(h / 0.492)
            for sign in [-1, 1]:
                u = x + sign * (w + wide) * 0.25
                for i in range(courses):
                    center = bottom + (i + 0.5) * h / courses
                    p.box(
                        u,
                        center,
                        0.025,
                        (w - wide) / 2 - 0.012,
                        h / courses - 0.038,
                        0.083,
                        mat,
                        0.86 * tone,
                        "frltb",
                    )
        arched = street or (grand and (k in (2, 4) or projecting))
        window(
            p,
            x,
            low,
            high,
            0,
            wide,
            idx + 11 * k + int(p.p[2]),
            r,
            arched,
            grand and k >= 2,
            k == 5,
            street,
        )
        if street:
            continue
        if cross and k in (2, 4):
            continue
        if k == 5 and not right:
            continue
        if grand and k == 2:
            continue
        if right:
            continue
        if grand and k >= 3 and projecting:
            balcony(p, x, low + 0.017, wide + 0.43, 0, 0.51, 0.83, False, False)
        else:
            p.box(x, low - 0.025, 0.132, wide + 0.164, 0.094, 0.34, L, 0.84)
            baluster(p, x, low + 0.022, 0.29, wide + 0.11, 0.794, k == 2 and grand)
            for sign in [-1, 1]:
                p.box(x + sign * (wide / 2 + 0.035), low + 0.82, 0.132, 0.049, 0.049, 0.28, I, 0.82)
        if (k == 1 and idx % 5 == 2) or (k == 2 and idx % 6 == 1) or (k == 3 and idx % 11 == 7):
            flowerbox(p, x, low + 0.022, 0.14, wide * 0.76, idx + k * 21)
        if k == 4 and style == "plain":
            for dx in [-0.51, 0.51]:
                p.place("Acanthus", x + dx, low - 0.28, 0.023, scale=(0.91, 0.81, 0.86))
    if projecting:
        for sign in [-1, 1]:
            u = x + sign * (w / 2 - 0.276)
            for y, h in [(levels[2], levels[4] - levels[2]), (levels[4], levels[5] - levels[4])]:
                p.place("Reeded order", u, y, 0.274, scale=(1.29, h / 3.885, 1.24))
            p.place("Modillion", u, levels[2] - 0.22, 0, scale=(1.39, 1.54, 0.924))
            p.place("Acanthus", u, levels[5] + 0.48, 0.431, scale=(1.53, 1.89, 1.6))
        for k in (2, 4, 5):
            string(p, x, levels[k] - 0.02, 0, w, 0.42, 0.881, 0.97)
        # Rounded projecting courses and a shadowed elliptical opening below.
        for y, h, dep in [
            (levels[2], 0.35, 0.935),
            (levels[4], 0.276, 0.817),
            (levels[5], 0.403, 0.921),
        ]:
            for j in range(12):

                def pt(k, off, lift):
                    t = k * pi / 12
                    return x + 1.583 * cos(t), y + lift, off + dep * sin(t)

                for ly, top, off in [
                    (-h, -0.175, 0.091),
                    (-0.175, 0.086, 0.179),
                    (0.086, 0.188, 0.115),
                ]:
                    p.face(
                        [pt(j + 1, off, ly), pt(j, off, ly), pt(j, off, top), pt(j + 1, off, top)],
                        L,
                        0.96,
                    )
                p.face([pt(j + 1, 0.091, -h), pt(j, 0.091, -h), (x, y - h, 0.09)], L, 0.61)
        p.arch(x, levels[2] - 1.14, 0.616, 1.326, 0.186, 0.662, L, 0.69, 18, 0.802)
        for sign in (-1, 1):
            p.box(x + sign * 1.33, levels[2] - 1.95, 0.221, 0.274, 1.72, 0.511, L, 0.91)
            p.place("Acanthus", x + sign * 1.33, levels[2] - 1.152, 0.521, scale=(1.4, 1.51, 1.45))
        y = levels[-1] - 0.12
        p.arch(x, y, 0.472, 1.30, 0.226, 0.48, L, 0.99, 20, 1.32)
        p.arch(x, y, 0.507, 1.49, 0.12, 0.47, L, 0.84, 20, 1.49)
        p.front(x, y + 0.28, 0.076, 1.019, 1.23, "Glass", 0.091)
        for side in (-1, 1):
            p.box(x + side * 0.69, y + 0.28, 0.153, 0.33, 1.48, 0.41, L, 0.92)
        p.arch(x, y + 0.56, 0.287, 0.535, 0.18, 0.358, L, 0.94, 12, 0.55)
        for j in range(18):

            def f(t):
                return (x + 1.32 * cos(t), y + 1.32 * sin(t), 0.042)

            p.face([(x, y - 0.06, 0.042), f(j * pi / 18), f((j + 1) * pi / 18)], L, 0.89)
    elif grand:
        for sign in (-1, 1):
            p.place(
                "Modillion", x + sign * 0.993, levels[5] - 0.258, 0.018, scale=(0.79, 0.82, 0.62)
            )


def block(p, w, num, levels, style, seed, attic):
    r = random.Random(seed)
    y = levels[-1]
    p.box(0, y / 2, -5.24, w, y, 9.52, "Course", 0.78)
    for sign in (-1, 1):
        p.box(sign * (w / 2 - 0.023), y / 2, -0.255, 0.044, y, 0.508, "Course", 0.83, "lr")
    for j in range(num):
        bay(p, -w * 0.5 + w * (j + 0.5) / num, w / num, levels, style, j, r)
    for k in (1, 2, 3, 5, 6):
        if style == "east" and k in (3, 5, 6):
            continue
        ht = 0.17 if k in (1, 3) else 0.37 if k != 6 else 0.21
        deep = 0.29 if k not in (2, 5) else 0.382
        string(p, 0, levels[k] - 0.054, 0, w + 0.027, ht, deep)
    if style != "east":
        balcony(p, 0, levels[5] + 0.131, w - 0.047, 0, 0.644, 0.984, style == "grand", False)
        for k in range(2 * num):
            x = -w * 0.5 + w * (k + 0.5) / (num * 2)
            p.place("Modillion", x, levels[5] - 0.092, 0.03, scale=(0.71, 0.49, 0.633))
        if style == "grand":
            for j in range(num // 5):
                x = -w * 0.5 + w * (j * 5 + 3) / num
                width = w / num * 3.55
                balcony(p, x, levels[2] + 0.127, width, 0, 1.17, 0.964, True, True, 4)
                flowerbox(p, x - 0.78, levels[2] + 0.127, 0.893, 1.64, seed + j)
                if j % 2:
                    flowerbox(p, x + 3.21, levels[2] + 0.127, 0.84, 1.35, seed - j)
        if style == "cross":
            for k in (2, 4):
                balcony(p, 0, levels[k] + 0.093, w, 0, 0.66, 0.85, False, False, num)
        for x in (-w / 2 + 0.123, w / 2 - 0.125):
            pipe(p, x, y)
    if style == "grand":
        for k in range(3):
            a = p.at((k - 1) * w / 3, 0, 0)
            roof(a, w / 3, y, attic + (0, 0.42, 0.77)[k], 4, style, r)
            # Each pavilion has an independent slate cap on its leading bay.
            q = a.at(-w / 6 + 2.77, y, 0)
            W = 3.28
            H = attic + 0.14 + 0.19 * k
            q.face(
                [(-W, 0, 0), (W, 0, 0), (W - 0.59, H, -0.748), (-W + 0.68, H, -0.748)],
                "Slate",
                0.91,
            )
            q.face(
                [(-W, 0, -4.74), (-W, 0, 0), (-W + 0.68, H, -0.748), (-W + 0.68, H, -3.42)],
                "Slate",
                0.84,
            )
            q.face(
                [(W, 0, 0), (W, 0, -4.74), (W - 0.59, H, -3.42), (W - 0.59, H, -0.748)],
                "Slate",
                0.72,
            )
            q.box(0, H, -2.11, W * 2 - 1.136, 0.111, 2.798, "Zinc", 0.75)
            for j in (-1, 1):
                q.rod((W * j, 0, 0.033), ((W - 0.61) * j, H, -0.746), 0.072, "Zinc", 0.91, 5)
            chimney(a, 1.81, y + 0.584, -1.22, 2.52, 1.333, 3)
            flowerbox(a, -w / 6 + 1.607, levels[3] + 0.537, 0.296, 1.31, 87 + k)
    else:
        roof(p, w, y, attic, max(3, round(num * 0.79)), style, r)
    if style == "plain" and seed == 26:
        chimney(p, -3.72, y - 0.24, -0.314, 2.491, 1.173, 3)
        chimney(p, 0.33, y - 0.24, -1.027, 2.304, 1.651, 2)
        for i in range(3):
            x = -0.85 + i * 0.52
            p.rod((x, y + 0.373, -0.316), (x, y + 2.772, -0.316), 0.017, I)
            for j in range(4):
                p.rod(
                    (x - 0.351, y + 2.101 + j * 0.13, -0.316),
                    (x + 0.359, y + 2.101 + j * 0.13, -0.316),
                    0.014,
                    I,
                )
        for j in (1, 2):
            x = -w * 0.5 + j * w / 6
            p.box(x, 14.876, 0.038, 0.148, 8.022, 0.192, L, 0.873)


def east(b):
    # Depth markers follow the street. Looking down the facade the cornice at the
    # near corner silhouettes against the sky; the planter is two storeys below.
    levels = (0, 4.1, 7.73, 11.48, 15.14, 18.91, 21.85)
    for k, (start, end, n) in enumerate(
        [(12.5, 29.8, 5), (29.8, 49.4, 6), (49.4, 72.3, 7), (72.3, 102.5, 9), (102.5, 139, 11)]
    ):
        p, w = street(b, "Quai " + str(k), start, end, True)
        block(p, w, n, levels, "east", k + 95, 2.95)
        for u in (-w / 2 + 0.2, w / 2 - 0.198):
            pipe(p, u, levels[-1], 0.178, 0.1)
        if k == 0:
            # Near rusticated return: a projecting pier and four deep bands span
            # the end of the building, cropping the next balcony in the distance.
            for x in (-6.62, -3.13, 0.38, 3.89, 7.23):
                for i in range(10):
                    p.box(x, 0.266 + i * 0.504, 0.294, 0.722, 0.473, 0.617, "Course", 0.974)
                string(p, x, 5.082, 0, 0.893, 0.236, 0.76)
            string(p, 0, 4.685, 0, w, 0.524, 0.784)
            string(p, 0, 7.54, 0, w, 0.748, 0.802)
            for x in (-7.85, -4.45, -1.05, 2.35, 5.75):
                p.box(x, 6.21, 0.178, 0.521, 2.85, 0.563, "Course", 0.988)
                p.place("Modillion", x, 7.19, 0.22, scale=(1.72, 0.84, 0.62))
                p.box(x, 9.378, 0.146, 0.574, 3.29, 0.52, "Course", 0.987)
                p.place("Reeded order", x, 7.914, 0.32, scale=(1.3, 0.832, 1.17))
                p.place("Modillion", x, 11.14, 0.116, scale=(2.12, 1.31, 1.05))
                if x > 4:
                    p.place("Acanthus", x, 10.631, 0.654, scale=(1.6, 1.83, 1.8))
            # Broad rusticated corner on the approach. Carry the bright cast
            # stone returns to the cornice, with a recessed shadow line at each bed.
            q = p.at(7.186, 0, 0)
            for i in range(10):
                y = 0.235 + i * 0.451
                q.box(0, y, 0.336, 2.825, 0.422, 0.736, "Freestone", 0.998)
                q.box(-1.279, y, 0.49, 0.316, 0.432, 0.484, "Freestone", 0.89)
            for dx in (-1.173, 1.081):
                q.box(dx, 6.099, 0.182, 0.436, 2.43, 0.643, "Freestone", 0.97)
            q.box(0, 6.182, 0.316, 1.95, 2.338, 0.141, "Freestone", 0.926)
            q.box(0, 9.348, 0.174, 2.843, 3.035, 0.536, "Freestone", 0.988)
            q.box(-1.15, 9.366, 0.388, 0.448, 3.226, 0.444, "Freestone", 0.73)
            # Cast foliage around the upper boss. Five small lobes and the
            # scroll cast into the dressed return instead of a square cap.
            q = p.at(7.895, 10.755, 0.731)
            q.place("Modillion", 0, 0.566, -0.577, scale=(1.82, 1.02, 0.894))
            q.place("Acanthus", 0.297, 0.301, 0.063, pi / 2, scale=(1.53, 1.62, 1.42))
            for i in range(6):
                r = q.at(0, 0, 0, i * pi / 3)
                r.rod((0, -0.128, 0.095), (0, 0.224, 0.238), 0.055, L, 0.85, 7, 0.105, True)
                r.rod((0, 0.216, 0.245), (0, 0.099, 0.29), 0.108, L, 0.88, 9, 0.053, True)
            string(p, 0, 7.638, 0, w, 0.395, 0.891)
            p.box(0, 7.436, 0.443, w, 0.08, 0.914, "Zinc", 0.29)
            pipe(p, 7.895, 11.107, 0.885, 0.087)
            pipe(p, -7.85, 20.76, 0.516, 0.086)
            string(p, 0, 11.51, 0, w, 0.732, 1.08)
            p.rod((6.54, 4.69, 0.763), (5.11, 4.928, 1.153), 0.011, E)
            p.rod((6.54, 4.69, 0.763), (5.11, 4.514, 1.153), 0.009, E)
            continue
        for j, (floor, depth) in enumerate(
            ((7.73, 1.819), (11.48, 1.16), (15.14, 1.20), (18.91, 1.293))
        ):
            if k == 1 and j in (1, 2, 3):
                cut = (6.43, 4.84, 2.71)[j - 1]
            else:
                cut = 0
            d = depth if k < 2 else depth - (0.38 if k % 2 == 0 else 0.66)
            count = 4 if k < 2 else n // 2 + 1
            balcony(p, -cut * 0.5, floor, w - cut - 0.029, 0, d, 1.03, True, True, count)
            flowerbox(p, w * 0.5 - cut - 1.03, floor, d - 0.216, 1.45, 173 + j * 13 + k)
            # Stagger the narrow wrought-iron returns. The cutout carries the
            # flat curls; top rail and balusters remain solid in silhouette.
            if k == 1 and j == 0:
                a = p.at(w * 0.5 - 0.294, 7.43, 0.125)
                a.place("Modillion", 0, 0, 0, scale=(1.647, 1.249, 1.54))
                a.place("Acanthus", 0.116, -0.415, 1.128, pi / 2, scale=(1.447, 1.56, 1.4))
            if k == 1 and j == 0:
                for dx in (0.427, 0.88, 1.92):
                    flowerbox(p, w * 0.5 - dx, floor, d - 0.57, 0.45, 57 + int(dx * 43))
        string(p, 0, 21.71, 0, w + 0.015, 0.66, 1.489)
        for j in range(n * 3):
            p.box(-w * 0.5 + (j + 0.5) * w / (n * 3), 21.372, 0.596, 0.452, 0.195, 1.212, L, 0.73)
        if k == 1:
            x = w * 0.5 - 5.05
            a = p.at(x, 19.982, 1.112)
            a.rod((0, 0, -1.11), (0, -0.735, 0.762), 0.016, I)
            a.rod((0, -0.735, 0.762), (0, -1.865, 0.762), 0.016, I)
            a.rod((0, -1.865, 0.762), (0, -1.43, -1.117), 0.017, I)
            a.box(0, -1.925, 0.762, 0.081, 0.163, 0.092, "Clay")
            for j in range(3):
                p.box(w * 0.5 - 0.84 - j * 3.31, 13.981, 0.329, 0.437, 12.25, 0.662, L, 0.924)


def lights(p, x, y):
    q = p.at(x, y, 0)
    q.rod((0, 0, 0), (0, 0.25, 0.88), 0.036, I)
    q.rod((0, -0.113, 0), (0, 0.16, 0.61), 0.028, I)
    q.rod((0, 0.25, 0.88), (0, 0.047, 0.88), 0.034, I)
    q.rod((0, -0.146, 0.88), (0, 0.081, 0.88), 0.26, I, 0.89, 14, 0.061, True)
    q.rod((0, -0.237, 0.88), (0, -0.127, 0.88), 0.112, E, 0.82, 11, 0.213, True)


def model(b):
    fittings(b)
    p, w = street(b, "Rue Casements", 30.5, 49.65)
    block(p, w, 6, (0, 3.8, 7.23, 10.93, 14.76, 18.67, 20.78), "plain", 148, 1.58)
    p, w = street(b, "Rue Blond", 49.65, 68.18)
    block(p, w, 6, (0, 3.65, 7.09, 10.913, 14.43, 18.412, 21.39), "plain", 26, 1.56)
    p, w = street(b, "Rue Pavillons", 68.18, 117.1)
    block(p, w, 15, (0, 4.35, 8.05, 11.86, 15.67, 19.51, 22.04), "grand", 72, 4.161)
    for j in range(3):
        lights(p, (j * 5 + 1) * w / 15 - w / 2, 10.31)
    east(b)
