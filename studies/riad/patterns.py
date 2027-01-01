"""Riad surfaces. Draw periodic fields in UV space, with separate recessed joints and bevels."""

from math import pi, cos, sin
from pathlib import Path
from functools import lru_cache
from io import BytesIO
import hashlib
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as blur, zoom
from materials import scan, luminance, bounded, normalmap
from finishes import srgb, png

CACHE = Path(__file__).resolve().parents[2] / "runs/riad/materials"
CACHE.mkdir(exist_ok=True, parents=True)


# This design uses its own petal contours, lobed stems and eight-sided knots.
def stucco_field(variant, N):
    S = 2 * N
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)

    def xy(x, y):
        return (round(S * x), round(S * y))

    def polar(o, a, u, v=0):
        return o[0] + u * cos(a) - v * sin(a), o[1] + u * sin(a) + v * cos(a)

    def path(seq, w, val, loop=False):
        seq = [xy(*p) for p in seq]
        d.line(seq + seq[: int(loop)], fill=val, width=max(1, round(w * S)), joint="curve")

    def ring(o, r, w, val):
        d.ellipse(
            [*xy(o[0] - r, o[1] - r), *xy(o[0] + r, o[1] + r)],
            outline=val,
            width=max(1, round(w * S)),
        )

    def bud(o, a, length, radius, level):
        # Two lancet outlines drawn around a midrib. Offset quills follow each side.
        ts = np.linspace(0, pi, 17)
        edge = [(length * t / pi, radius * (sin(t) ** 0.83) * (0.79 + 0.21 * cos(t))) for t in ts]
        poly = [polar(o, a, u, v) for u, v in edge] + [polar(o, a, u, -v) for u, v in edge[::-1]]
        d.polygon([xy(*p) for p in poly], fill=level)
        path(poly, 0.0035, 247, True)
        path([polar(o, a, length * t) for t in [0.02, 0.79]], 0.0033, 87)
        for s in [-1, 1]:
            path(
                [
                    polar(o, a, length * t, 0.54 * radius * s * sin(pi * t))
                    for t in (0.24, 0.36, 0.49, 0.61, 0.74)
                ],
                0.0021,
                240,
            )

    def rosette(o, r, count, full=False):
        for k in range(count):
            a = k * 2 * pi / count
            if full:
                bud(polar(o, a + pi / count, r * 0.35), a + pi / count, 0.61 * r, r * 0.123, 131)
            bud(polar(o, a, 0.14 * r), a, r * 0.72, 1.97 * r / count, 195)
        for t, c in [(0.2, 205), (0.133, 106), (0.083, 247)]:
            ring(o, r * t, r * 0.061, c)
        if full:
            star = [
                polar(o, (k + 0.5) * pi / count, r * (0.79 if k % 2 == 0 else 1.0))
                for k in range(2 * count)
            ]
            path(star, 0.008, 49, True)
            path(star, 0.0043, 240, True)

    def vine(o, a, hand):
        # Counter-wound volutes; the shape is seamless across all four tile edges.
        def pt(u, v):
            return polar(o, a, u, v * hand)

        seq = []
        for t in np.linspace(0, pi * 3.17, 96):
            r = 0.122 * (1.0 - 0.091 * t)
            seq.append(pt(0.31 + r * cos(t - 2.34), 0.112 + r * sin(t - 2.34)))
        path(seq, 0.018, 109)
        path(seq, 0.011, 241)
        path(seq, 0.0025, 157)
        rosette(pt(0.312, 0.112), 0.037, 6)
        for u, v, ang, l in [
            (0.239, 0.028, -0.36, 0.128),
            (0.35, 0.034, -0.28, 0.126),
            (0.393, 0.086, 0.49, 0.083),
            (0.349, 0.181, 1.78, 0.085),
            (0.202, 0.09, 2.12, 0.086),
            (0.313, 0.193, 2.84, 0.113),
        ]:
            bud(pt(u, v), a + ang * hand, l, 0.019, 198)

    o = (0.5, 0.5)
    if variant == "arabesque":
        for i in range(4):
            a = pi * i / 2
            for hand in [-1, 1]:
                vine(o, a, hand)
            bud(polar(o, a + pi / 4, 0.246), a + pi / 4, 0.186, 0.047, 195)
        for x in [0, 1]:
            for y in [0, 1]:
                rosette((x, y), 0.237, 12, True)
        rosette(o, 0.236, 12, True)
        for x, y in [(0, 0.5), (0.5, 0), (0.5, 1), (1, 0.5)]:
            rosette((x, y), 0.114, 8, True)
        # Twin ribbons form a lattice around each blossom.
        for a in np.arange(4) * pi / 2:
            for sign in [-1, 1]:
                seq = [
                    polar(o, a, u, v * sign)
                    for u, v in [
                        (0, 0.259),
                        (0.14, 0.263),
                        (0.178, 0.218),
                        (0.22, 0.192),
                        (0.233, 0.221),
                        (0.211, 0.257),
                        (0.269, 0.312),
                        (0.341, 0.293),
                        (0.398, 0.237),
                        (0.452, 0.207),
                        (0.5, 0.159),
                    ]
                ]
                path(seq, 0.017, 22)
                path(seq, 0.011, 253)
                path(seq, 0.003, 107)
        # Small irregular hand-cut secondary tangencies give the plaster a stippled surface
        # and keep the incised work legible along oblique gallery returns.
        for i in range(24):
            t = pi * (i + 0.5) / 12
            ring(polar(o, t, 0.238), 0.012, 0.003, 54)
            ring(polar(o, t, 0.238), 0.007, 0.002, 216)
        for i in range(4):
            t = i * pi / 2
            for j in [-1, 1]:
                for a in np.arange(1, 6) * 0.022:
                    path(
                        [
                            polar(o, t, u, j * v)
                            for u, v in [
                                (0.039 + a, 0.212),
                                (0.086 + a, 0.263),
                                (0.09 + a, 0.308),
                                (0.153 + a, 0.362),
                                (0.173 + a, 0.429),
                                (0.151 + a, 0.486),
                            ]
                        ],
                        0.005,
                        176,
                    )
    else:
        rosette(o, 0.216, 16, True)
        for a in np.arange(8) * pi / 4:
            bud(polar(o, a, 0.244), a, 0.163, 0.039, 132)
            rosette(polar(o, a + pi / 8, 0.325), 0.048, 8)
        for x in [0, 1]:
            for y in [0, 1]:
                rosette((x, y), 0.148, 8, True)
        # Fine incised geometry between the roundels.
        for step, w in [(0, 0.006), (0.013, 0.003)]:
            for t in [0, pi / 4]:
                path([polar(o, t + (k + 0.5) * pi / 2, 0.497 - step) for k in range(4)], w, 163, True)
            path(
                [polar(o, k * pi / 8, (0.471 if k % 2 == 0 else 0.325) - step) for k in range(16)],
                w,
                155,
                True,
            )
        for a in np.arange(4) * pi / 2:
            path(
                [
                    polar(o, a, 0.5, 0.5),
                    polar(o, a, 0.352, 0.352),
                    polar(o, a, 0.172, 0.352),
                    polar(o, a, 0, 0.5),
                ],
                0.004,
                195,
            )
        for r in [0.209, 0.219, 0.251, 0.257]:
            ring(o, r, 0.004, 179)
    # Angular guilloche and minute flecks cut through the broad hand-pressed forms.
    if variant == "arabesque":
        for k in range(8):
            a = k * pi / 4
            p = polar(o, a, 0.342)
            for j in range(2):
                seq = [
                    polar(p, t * pi / 8 + a, 0.068 * ((0.68 if t % 2 else 1.0) - 0.15 * j))
                    for t in range(16)
                ]
                path(seq, 0.0061, 247 if not j else 47, True)
            for j in range(4):
                ring(polar(p, a + j * pi / 2, 0.024), 0.008, 0.004, 231)
            for j in range(9):
                q = polar(o, a + (0.11 + j * 0.07), 0.27 + 0.017 * cos(j * pi / 4))
                ring(q, 0.012, 0.005, 210)
                ring(q, 0.006, 0.003, 67)
        for r in [0.15, 0.163, 0.183, 0.19]:
            path(
                [polar(o, t * pi / 16, r * (0.73 if t % 2 else 1.0)) for t in range(32)],
                0.005,
                223 if r == 0.163 or r == 0.19 else 77,
                True,
            )
    return np.asarray(im.resize((N, N), Image.Resampling.LANCZOS), dtype="f") / 255


def maps(name, N):
    rng = np.random.default_rng(819 + sum(map(ord, name)))

    def noise(n, m=None):
        m = n if m is None else m
        a = rng.standard_normal((n, m), dtype="f")
        return zoom(a, (N / n, N / m), mode="grid-wrap", grid_mode=True, order=3)

    y, x = np.mgrid[:N, :N].astype("f") / N
    fine = rng.standard_normal(x.shape, dtype="f")
    grain = 0.5 * noise(67) + 0.31 * noise(182) + 0.12 * fine
    cloud = 0.5 * noise(6) + 0.32 * noise(15) + 0.21 * noise(31) + 0.23 * grain
    flat = np.ones_like(x)
    ao = flat
    nx = ny = 0.0
    h = 0.067 * grain
    if name in ("arabesque", "cartouche", "lime", "marble"):
        marble = name == "marble"
        src = "marble_01" if marble else "plastered_wall_04"
        plaster = luminance(scan(src, size=N))
        weather = luminance(scan("rough_plaster_03", size=N)) - 0.51
        norm = scan(src, "nor_gl", N) * 2 - 1
        nx = norm[:, :, 0] - norm[:, :, 0].mean()
        ny = norm[:, :, 1].mean() - norm[:, :, 1]
        stain = bounded(0.26 + cloud * 0.17 - 0.41 * weather)
        val = (
            0.932
            + 0.022 * cloud
            + 0.023 * grain
            + 0.017 * fine
            + (0.13 + 0.263 * stain) * weather
            + (plaster - plaster.mean()) * 0.912
        )
        h += 0.36 * weather
        if marble:
            val = 0.888 + 0.037 * cloud + 0.022 * grain + (plaster - plaster.mean()) * 1.91
            h *= 0.24
        if name in ["arabesque", "cartouche"]:
            motif = stucco_field(name, N)
            # Compose negative and positive cuts at several sizes. A second sheet of
            # smaller rosettes fills the pockets between the principal medallions.
            if name == "arabesque":
                second = motif[(np.arange(N) * 3 + 151) % N][:, (np.arange(N) * 3 + 137) % N]
                second = blur(second, 0.68, mode="wrap")
                stamp = bounded(0.55 + 0.32 * motif - 0.174 * cloud)
                motif = bounded(0.642 * motif + 0.346 * second + 0.086 * stamp + 0.033 * fine)
            soft = blur(motif, 1.35, mode="wrap")
            broad = blur(motif, 5.9, mode="wrap")
            if name == "arabesque":
                cavity = bounded(0.422 - 0.34 * soft + 4.64 * (broad - soft) + 0.065 * grain)
                val *= 1.0 - 0.388 * cavity + 0.043 * soft
                h += 3.68 * soft + 1.57 * motif - 1.87 * broad
                ao = 1.0 - 0.30 * cavity
            else:
                val *= 1.0 - 0.147 * motif - 0.066 * soft + 0.082 * broad
                h += 0.48 * soft + 0.25 * motif - 0.453 * broad
                ao = 1.0 - 0.052 * motif
        color = np.stack((val, val * 0.99, val * (0.975 + 0.022 * cloud)), 2)
        rough = (0.5 if marble else 0.87) + 0.065 * cloud
    elif name == "walnut":
        src = "wood_table_001"
        wood = luminance(scan(src, size=N))
        edge = noise(8, 162)
        b = 0.68 * (wood / wood.mean()) ** 2.5 + 0.049 * edge + 0.061 * cloud + 0.027 * fine
        color = np.stack((b, b * (0.94 + 0.10 * cloud), b * 0.87), 2)
        rough = 0.77 - 0.14 * b + 0.058 * grain
        h = 0.12 * edge + 0.62 * wood + 0.16 * grain
    elif name == "linen":
        weave = np.sin(x * N * pi * 0.5) * np.sin(y * N * pi * 0.5)
        nap = (
            0.909
            + 0.014 * cloud
            + 0.017 * grain
            + 0.017 * noise(213, 9)
            + 0.09 * weave
            + 0.049 * fine
        )
        color = np.dstack([nap] * 3)
        h = 0.21 * weave + 0.17 * grain + 0.1 * fine
        rough = 1 + grain * 0.055
    elif name == "marquetry":
        u = x - 0.5
        v = y - 0.5
        theta = np.arctan2(v, u)
        r = np.hypot(u, v)
        a = ((theta + pi / 6) % (pi / 3)) - pi / 6
        dist = r * np.cos(pi / 6 - np.abs(a))
        ivory = [0.853, 0.774, 0.666]
        pink = [0.298, 0.18, 0.188]
        walnut = [0.205, 0.082, 0.066]
        cedar = [0.398, 0.182, 0.181]
        brass = [0.74, 0.43, 0.121]
        black = [0.066, 0.043, 0.046]
        color = np.full((N, N, 3), pink, dtype="f")
        color[dist > 0.335] = walnut
        color[dist > 0.35] = ivory
        color[dist > 0.36] = cedar
        color[dist > 0.382] = brass
        color[dist > 0.386] = black
        color[dist > 0.391] = walnut
        zig = (np.floor((r * np.sin(a)) / 0.009) + np.floor((dist - 0.34) / 0.009)) % 2
        color[(dist > 0.362) & (dist < 0.38) & (zig == 0)] = ivory
        color[(dist > 0.342) & (dist < 0.347)] = black
        # Six satellite blossoms around a twelve-rayed central star, each cut in mother of pearl.
        for i in range(7):
            ang = pi * i / 3
            rad = 0.24 if i < 6 else 0
            size = 0.131 if i < 6 else 0.179
            rx = u - rad * cos(ang)
            ry = v - rad * sin(ang)
            d = np.hypot(rx, ry) / size
            t = np.arctan2(ry, rx)
            m = np.cos((8 if i < 6 else 12) * t)
            jag = 0.78 + 0.22 * m
            color[d < jag * 1.06] = walnut
            color[d < jag] = ivory
            color[d < jag * 0.74] = pink
            color[d < 0.48 + 0.12 * m] = ivory
            color[d < 0.29] = brass
            color[d < 0.16] = black
            color[(abs(np.sin(t * (4 if i < 6 else 6))) < 0.045) & (d < jag)] = cedar
        # Small pierced inset crosses in each polygon. The ivory ribbons are cut
        # back into a dark underlayer instead of repeating an even flower disk.
        for i in range(12):
            angle = i * pi / 6 + pi / 12
            ex = u - 0.232 * cos(angle)
            ez = v - 0.232 * sin(angle)
            dr = np.hypot(ex, ez)
            phi = np.arctan2(ez, ex)
            petal = 0.035 + 0.011 * np.cos(phi * 8)
            color[dr < petal] = walnut
            color[dr < petal * 0.81] = ivory
            color[dr < 0.011] = black
        filigree = (np.abs(np.sin(24 * theta + 4 * np.sin(r * 52))) < 0.24) & (r < 0.376) & (r > 0.28)
        color[filigree] = ivory
        color[(dist > 0.334) & (dist < 0.361) & (np.sin(93 * a) < 0.0)] = cedar
        color[abs(dist - 0.361) < 0.002] = ivory
        color *= bounded(0.852 + cloud * 0.197 + grain * 0.142 + fine * 0.059)[:, :, None]
        h += luminance(color) * 0.42
        rough = 0.43 + 0.115 * cloud
    elif name == "frame":
        u = np.abs(x - 0.5)
        v = np.abs(y - 0.5)
        checker = ((x * 2).astype(int) + (y * 2).astype(int)) % 2
        idx = np.where(checker, 0, 1)
        idx[np.minimum(np.minimum(u, v), 0.5 - np.maximum(u, v)) < 0.026] = 2
        idx[(u > 0.345) & (u < 0.422)] = 1
        idx[(u > 0.372) & (u < 0.416)] = 0
        idx[u > 0.44] = 0
        color = np.array([[0.021, 0.029, 0.04], [0.733, 0.681, 0.564], [0.246, 0.175, 0.136]])[idx]
        rough = 0.6 + 0.033 * grain
        h += (idx != 2) * 1.1
    else:
        # Four repeating units per image. Apply variation separately to each tessera.
        palette = np.array(
            [
                [0.046, 0.077, 0.074],
                [0.038, 0.052, 0.07],
                [0.84, 0.775, 0.633],
                [0.086, 0.185, 0.172],
                [0.292, 0.162, 0.123],
                [0.255, 0.138, 0.117],
                [0.391, 0.407, 0.399],
                [0.664, 0.649, 0.582],
            ]
        )
        u = x * 4 + 0.003 * grain
        v = y * 4 + 0.003 * cloud
        a = (u + 0.5) % 1 - 0.5
        b = (v + 0.5) % 1 - 0.5
        c = u % 1 - 0.5
        d = v % 1 - 0.5

        def chevron(a, b):
            p = np.maximum(abs(a), abs(b))
            q = (abs(a) + abs(b)) * 0.707107
            return np.minimum(p, q), np.maximum(p, q)

        star, octagon = chevron(a, b)
        corner, outer = chevron(c, d)
        idx = np.zeros_like(u, dtype="i")
        idx[star < 0.343] = 2
        idx[star < 0.311] = 1
        idx[star < 0.252] = 2
        idx[octagon < 0.205] = 3
        idx[star < 0.131] = 1
        idx[octagon < 0.083] = 4
        idx[corner < 0.306] = 1
        idx[corner < 0.27] = 7
        idx[corner < 0.201] = 3
        idx[outer < 0.148] = 5
        idx[outer < 0.093] = 2
        idx[(star > 0.309) & (corner > 0.31) & (np.minimum(abs(a), abs(b)) < 0.073)] = 4
        if name == "salon":
            idx[(octagon < 0.205)] = 1
            idx[(star < 0.128)] = 2
            idx[outer < 0.148] = 2
            idx[outer < 0.091] = 0
            palette[0] = [0.103, 0.093, 0.093]
            palette[1] = [0.014, 0.019, 0.026]
            palette[3] = [0.019, 0.051, 0.045]
        if name == "walk":
            palette *= np.array([0.81, 0.84, 0.89])
            palette[3] = [0.077, 0.096, 0.11]
            palette[4] = [0.182, 0.168, 0.135]
            idx[(star < 0.343) & (star > 0.314)] = 6
            idx[(corner < 0.276) & (corner > 0.227)] = 0
        if name == "landing":
            palette[0] = [0.714, 0.606, 0.51]
            palette[3] = [0.268, 0.072, 0.04]
            palette[1] = [0.19, 0.124, 0.09]
            palette[4] = [0.067, 0.14, 0.121]
        if name == "walk":
            # Scissored eightfold rosettes with a charcoal ground and ivory outlines.
            # Split each broad octagon into fine laths so there is detail between roundels.
            t = np.arctan2(b, a)
            r = np.hypot(a, b)
            s = np.arctan2(d, c)
            rr = np.hypot(c, d)
            petals = 0.311 + 0.069 * np.cos(t * 8)
            outerpetals = 0.175 + 0.033 * np.cos(s * 8)
            idx[:] = 1
            idx[abs(octagon - 0.414) < 0.016] = 7
            idx[abs(star - 0.318) < 0.015] = 6
            idx[abs(r - petals) < 0.024] = 2
            idx[abs(r - petals) < 0.008] = 0
            idx[(r < petals - 0.035) & (r > 0.102)] = 3
            idx[(r < petals - 0.03) & (r > 0.093) & (np.cos(8 * t) > 0.46)] = 1
            idx[abs(r - (0.164 + 0.049 * np.cos(8 * t))) < 0.024] = 2
            idx[abs(r - 0.083) < 0.021] = 4
            idx[r < 0.052] = 7
            idx[abs(rr - outerpetals) < 0.022] = 7
            idx[abs(outer - 0.243) < 0.014] = 2
            idx[abs(corner - 0.084) < 0.021] = 2
            idx[(np.minimum(abs(a), abs(b)) < 0.032) & (r > 0.421)] = 3
            palette[1] = [0.011, 0.013, 0.017]
            palette[0] = [0.062, 0.048, 0.035]
            palette[3] = [0.162, 0.166, 0.166]
            palette[4] = [0.555, 0.337, 0.213]
            palette[7] = [0.82, 0.739, 0.601]
            palette[2] = [0.952, 0.907, 0.841]
        if name == "landing":
            idx[:] = 2
            idx[abs(octagon - 0.38) < 0.038] = 1
            idx[abs(star - 0.24) < 0.029] = 5
            idx[abs(a * b) < 0.004] = 1
            idx[star < 0.091] = 0
            idx[abs(corner - 0.211) < 0.042] = 1
            idx[abs(outer - 0.122) < 0.034] = 0
            palette[1] = [0.016, 0.018, 0.017]
            palette[0] = [0.18, 0.061, 0.037]
            palette[2] = [0.779, 0.619, 0.582]
        seam = np.zeros_like(x)
        for axis in (0, 1):
            seam = np.maximum(seam, (np.roll(idx, 1, axis) != idx).astype("f"))
        seam = bounded(1.39 * blur(seam, 0.631, mode="wrap"))
        h += 1.29 * (1 - seam) + 0.09 * cloud
        grainTint = rng.uniform(-1, 1, (4, 4))[(y * 4).astype(int), (x * 4).astype(int)]
        color = (
            palette[idx]
            * (0.908 + 0.197 * grainTint + 0.074 * cloud + 0.046 * grain + 0.038 * fine)[:, :, None]
        )
        color = color * (1.0 - seam[:, :, None]) + 0.165 * seam[:, :, None]
        rough = 0.60 + 0.119 * cloud + 0.24 * seam
        ao = 1.0 - 0.42 * seam
    return (
        png(srgb(bounded(color))),
        png(normalmap(h, nx, ny)),
        png(np.stack((ao, bounded(rough), flat), axis=2)),
    )


def finish(b):
    # Local cache keeps composition passes cheap; changes to this file invalidate it.
    stamp = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]
    for k in [
        "lime",
        "arabesque",
        "cartouche",
        "marble",
        "salon",
        "walk",
        "landing",
        "frame",
        "walnut",
        "linen",
        "marquetry",
    ]:
        files = [CACHE / f"{k}-{stamp}-{i}.png" for i in range(3)]
        if not all(p.exists() for p in files):
            size = {
                "arabesque": 1024,
                "cartouche": 768,
                "marquetry": 768,
                "frame": 128,
                "lime": 768,
            }.get(k, 512)
            for p, v in zip(files, maps(k, size)):
                p.write_bytes(v)
        b.finishes[k] = [b.texture(p.read_bytes()) for p in files]

    def m(name, col, rough=0.83, tex=None, metal=0, emission=None):
        b.mat(name, col, rough, metal, tex, emission)

    m("gypsum", [0.88, 0.856, 0.836], 0.86, "lime")
    m("sill", [0.857, 0.861, 0.881], 0.68, "marble")
    m("milk", [0.997, 0.993, 0.99], 0.805, "lime")
    m("pink", [0.79, 0.70, 0.633], 0.85, "lime")
    m("recess", [0.48, 0.394, 0.353], 0.9, "lime")
    m("lace", [0.995, 0.976, 0.968], 0.80, "arabesque")
    m("panel", [0.949, 0.938, 0.93], 0.82, "cartouche")
    m("ledge", [0.97, 0.957, 0.945], 0.7, "marble")
    m("pietra", [0.61, 0.439, 0.29], 0.77, "marble")
    m("salon", [0.945, 0.911, 0.912], 0.59, "salon")
    m("walk", [0.879, 0.908, 0.935], 0.72, "walk")
    m("landing", [1, 0.97, 0.93], 0.7, "landing")
    m("frame", [0.91, 0.967, 0.984], 0.62, "frame")
    m("teak", [0.362, 0.078, 0.035], 0.70, "walnut")
    m("cherry", [0.334, 0.054, 0.026], 0.75, "walnut")
    m("darkwood", [0.092, 0.023, 0.007], 0.79, "walnut")
    m("honey", [0.588, 0.314, 0.168], 0.67, "walnut")
    m("mop", [0.896, 0.897, 0.919], 0.52, "marquetry")
    m("oak", [0.171, 0.069, 0.029], 0.66, "walnut")
    m("silk", [0.754, 0.559, 0.479], 0.824, "linen")
    m("braid", [0.469, 0.232, 0.133], 0.81, "linen")
    m("pillow", [0.813, 0.661, 0.593], 0.86, "linen")
    m("apricot", [0.616, 0.361, 0.198], 0.85, "linen")
    m("iron", [0.042, 0.025, 0.017], 0.41, None, 0.654)
    m("oldgold", [0.416, 0.192, 0.055], 0.318, None, 0.856)
    m("brass", [0.868, 0.455, 0.122], 0.26, None, 0.89)
    m("soot", [0.009, 0.005, 0.003])
    m("lamp", [1, 0.63, 0.238], 0.245, None, 0.01, [1, 0.76, 0.397])
    m("glass", [0.142, 0.045, 0.021], 0.108, None, 0.238)
    m("celadon", [0.524, 0.577, 0.612], 0.224)
    m("jade", [0.036, 0.105, 0.065], 0.207)
    m("ivory", [0.89, 0.77, 0.61], 0.31)
    m("foliage", [0.043, 0.129, 0.032], 0.63)
    m("sage", [0.143, 0.252, 0.047], 0.78)
    m("bougainvillea", [0.258, 0.061, 0.033], 0.68)
