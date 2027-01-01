"""Rennie's five spans, the old navigation arch and a distant iron crossing."""

from kit import *

XPIER = (26.5176, 76.2)
END = 119.1768
ROAD = 15.0
# The deck and caisson elevations are estimates at the represented tide.


def arch(
    g, x, z, r, rise, spring, top, depth, old=False, point=False, band=1.02, n=46, marker=False
):
    # Dress the curved reveal separately from the spandrels. Ring courses use
    # a parametric joint layout that follows the arc around the soffit.
    mat = "Ochre" if old else "Granite"
    col = AGE if old else CLEAN
    vault = "OldVault" if old else "Vault"
    front = z + depth / 2
    back = z - depth / 2

    def pt(i, w=0):
        a = (i / n - 0.5) * pi
        if point:
            s = i * 2 / n - 1
            return x + (r + w) * s, spring + (rise + w) * sqrt(
                max(0, 1 - abs(s) * 0.68 - s * s * 0.32)
            )
        return x + (r + w) * sin(a), spring + (rise + w) * cos(a)

    for i in range(n):
        l, b = pt(i)
        h, c = pt(i + 1)
        ll, bb = pt(i, band)
        hh, cc = pt(i + 1, band)
        # Break up depth for the ambient term while sharing the same course coordinates.
        for j in range(6):
            u0 = j / 6.0
            u1 = (j + 1) / 6.0
            z0 = back + depth * u0
            z1 = back + depth * u1
            q = [(l, b, z0), (h, c, z0), (h, c, z1), (l, b, z1)]
            uv = [(z0 / 1.73, i), (z0 / 1.73, i + 1), (z1 / 1.73, i + 1), (z1 / 1.73, i)]
            g.face(q, vault, tone(col, 0.88), uv, extra=(u0, 0))
            v = B.group(g.name, vault)[0]
            for k in (-2, -1):
                v[k] = (*v[k][:12], u1, *v[k][13:])
        hue = tone(col, R.uniform(0.87, 1.09))
        cap = band * 0.032 * (1.72 if i in (n // 2, n // 2 - 1) else 1)
        for sign in (1, -1):
            zz = z + sign * depth / 2
            out = zz + cap * sign
            g.face(
                [(ll, bb, zz), (hh, cc, zz), (hh, top, zz), (ll, top, zz)], mat, col, flip=sign < 0
            )
            g.face(
                [(l, b, out), (h, c, out), (hh, cc, out), (ll, bb, out)],
                "Stone",
                hue,
                flip=sign < 0,
            )
            g.face([(l, b, zz), (h, c, zz), (h, c, out), (l, b, out)], "Stone", hue, flip=sign < 0)
            g.face(
                [(hh, cc, zz), (ll, bb, zz), (ll, bb, out), (hh, cc, out)],
                "Stone",
                hue,
                flip=sign < 0,
            )
    if marker:
        # A cut mark inset on the east spring of the navigation arch.
        for k in range(4):

            def p(u, v):
                a = 0.184 + 0.201 * (1 - v)
                return (x + r * cos(a) - 0.083, spring + rise * sin(a), z - 2.1 + 1.62 * (u - 0.5))

            a = k * 0.25
            b = a + 0.25
            g.face(
                [p(0, a), p(1, a), p(1, b), p(0, b)],
                "Dial",
                (0.62, 0.515, 0.371),
                [(0, a), (1, a), (1, b), (0, b)],
            )
    for side in (1, -1):
        g.box(
            x + side * (r + band * 0.5), spring / 2 - 0.58, z, band, spring + 1.16, depth, mat, col
        )


def new_bridge():
    g = G("Crossing")
    t = 14.26
    arch(g, 0, 0, 22.86, 11.45, 1.31, t, 16.46, band=1.041, n=78)
    for s in (-1, 1):
        for a, b, h in [(30.1752, 72.8472, 10.86), (79.5528, END, 10.15)]:
            arch(g, s * (a + b) * 0.5, 0, (b - a) * 0.5, h, 1.31, t, 16.46, band=1.041, n=64)
        for x, r in zip(XPIER, (3.6576, 3.3528)):
            g.box(x * s, 6.4, 0, 2 * r - 2.082, 15.72, 16.46, "Granite", CLEAN)
            g.box(x * s, 6.4, 0, 2 * r - 0.15, 15.72, 16.495, "Granite", CLEAN, sides=(4, 5))
            for side in (-1, 1):
                z = 8.24 * side
                g.box(
                    x * s, 8.56, z + side * 0.481, 4.51, 11.43, 1.01, "Granite", tone(CLEAN, 1.02)
                )
                g.box(x * s, 13.96, z + side * 0.476, 4.76, 0.36, 1.18, "Coping", CLEAN)
                g.turn(
                    x * s,
                    z,
                    [
                        (r, -1.22),
                        (r, 2.48),
                        (r + 0.061, 2.57),
                        (r + 0.061, 2.74),
                        (r - 0.15, 2.881),
                        (r - 0.46, 3.4),
                        (r - 1.5, 4.29),
                        (0.25, 5.28),
                    ],
                    "Granite",
                    CLEAN,
                    n=32,
                    ratio=1.19,
                )
                g.turn(
                    x * s,
                    z,
                    [(r + 0.114, -0.79), (r + 0.114, 0.72), (r + 0.062, 0.79)],
                    "Basalt",
                    GREY,
                    n=28,
                    ratio=1.19,
                )
        g.box(s * (END + 4.1), 6.32, 0, 8.2, 15.88, 17.91, "Granite", CLEAN)
        g.box(s * (END + 4.1), 14.56, 0, 8.2, 0.88, 18.22, "Coping", CLEAN)
    for s in (-1, 1):
        for y, w, h, d, m in [
            (14.09, 0.232, 0.25, 8.25, "Stone"),
            (14.38, 0.601, 0.24, 8.28, "Coping"),
            (14.54, 0.75, 0.112, 8.28, "Coping"),
            (14.66, 0.69, 0.129, 8.28, "Coping"),
        ]:
            g.box(0, y, s * d, 238.38, h, w, m, CLEAN)
        for x in np.arange(-118.8, 119, 0.991):
            if min(abs(abs(x) - k) for k in XPIER) < 2.31:
                continue
            g.box(x, 13.996, s * 8.44, 0.342, 0.529, 0.459, "Stone", GREY)
        for x in [-76.2, -26.5176, 26.5176, 76.2]:
            g.box(x, 14.609, s * 8.594, 4.865, 0.775, 1.53, "Coping", CLEAN)
    g.box(0, 14.629, 0, 238.355, 0.742, 17.022, "Basalt", (0.19, 0.162, 0.138))
    for s in (-1, 1):
        g.box(0, 14.871, 7.09 * s, 238.23, 0.258, 2.987, "Coping", LIME, sides=(0, 1, 4, 5))
    complete = G("new.Parapet")
    lamp = G("new.Gaslight")
    lamp.turn(
        0,
        0,
        [
            (0.158, 0),
            (0.158, 0.32),
            (0.119, 0.38),
            (0.083, 0.82),
            (0.06, 3.04),
            (0.154, 3.15),
            (0.176, 3.24),
            (0.062, 3.32),
        ],
        "Iron",
        FE,
        9,
    )
    for i in [-1, 1]:
        lamp.beam((0, 2.59, 0), (0.535 * i, 3.074, 0), 0.073, "Iron", FE)
        lamp.beam((0, 3.051, 0), (0.535 * i, 3.051, 0), 0.073, "Iron", FE)
        lamp.turn(0.535 * i, 0, [(0.096, 3.0), (0.165, 3.176), (0.214, 3.544)], "Pane", WHITE, 6)
        lamp.turn(0.535 * i, 0, [(0.251, 3.544), (0.095, 3.754), (0.038, 3.85)], "Iron", FE, 6)
    for s in (-1, 1):
        complete.box(0, 15.483, 8.26 * s, 240, 0.966, 0.604, "Coping", CLEAN)
        complete.box(0, 16.052, 8.26 * s, 240, 0.172, 0.723, "Coping", WHITE)
        complete.box(0, 15.093, 8.26 * s, 240, 0.186, 0.712, "Stone", GREY)
        for x in (-106, -76.2, -51, -26.5176, 0, 26.5176, 51, 76.2, 106):
            complete.box(x, 15.628, 8.26 * s, 1.23, 1.256, 0.88, "Coping", WHITE)
            lamp.place((x, 16.256, 8.26 * s))


def old_bridge():
    g = G("old.Bridge")
    z = 54.0
    d = 12.8
    t = 10.99
    arch(g, 0, z, 13.5, 8.29, 1.09, t, d, True, band=0.84, n=54, marker=True)
    for s in (1, -1):
        a = 13.5
        for j, w in enumerate([10.65, 13.81, 10.75, 19.25, 11.01, 13.63, 10.23, 10.75]):
            pw = 5.36 if j == 0 else 4.64
            x = s * (a + pw / 2)
            g.box(x, 4.97, z, pw - 1.68, 12.04, d, "Ochre", AGE)
            for sign in [-1, 1]:
                zz = z + sign * (d / 2)
                g.box(x, 5.11, zz + sign * 0.189, pw - 0.22, 11.76, 0.416, "Ochre", AGE)
                # Cutwaters and the piles that protected the old bridge from scour.
                g.box(x, 1.12, zz + sign * 0.98, pw + 0.032, 4.36, 2.07, "Basalt", WET)
                g.turn(
                    x,
                    zz + sign * 1.67,
                    [(pw * 0.48, -1.0), (pw * 0.474, 2.94), (pw * 0.48, 3.03), (pw * 0.409, 3.375)],
                    "Basalt",
                    GREY,
                    9,
                    1.24,
                    True,
                    False,
                )
                g.box(x, 0.173, zz + sign * 2.0, pw + 1.69, 0.673, 9.8, "Timber", DARK)
                for side in (-1, 1):
                    g.beam(
                        (x + side * (pw / 2 + 0.65), 0.582, zz - sign * 3),
                        (x + side * (pw / 2 + 0.65), 0.582, zz + sign * 6.89),
                        0.278,
                        "Timber",
                        OAK,
                    )
                    for k in range(-2, 7, 2):
                        g.post(
                            x + side * (pw / 2 + 0.806),
                            -0.75,
                            zz + sign * k,
                            0.16,
                            1.47,
                            "Timber",
                            DARK,
                            7,
                        )
                for k in range(12):
                    g.box(
                        x,
                        0.57,
                        zz + sign * (k * 0.698 - 1.02),
                        pw + 1.341,
                        0.151,
                        0.255,
                        "Timber",
                        tone(OAK, R.uniform(0.68, 1.19)),
                    )
                if j in (1, 4, 6):
                    g.turn(
                        x,
                        zz + sign * 0.112,
                        [
                            (1.781, 3.12),
                            (1.782, 10.79),
                            (1.888, 10.94),
                            (1.888, 11.161),
                            (1.7, 11.24),
                            (1.672, 12.419),
                            (1.329, 13.021),
                            (0.781, 13.437),
                            (0.168, 13.78),
                            (0.082, 14.097),
                        ],
                        "Ochre",
                        AGE,
                        16,
                    )
                else:
                    g.box(x, 7.086, zz + sign * 0.728, pw * 0.653, 7.939, 0.798, "Ochre", AGE)
                    for k in [-1, 1]:
                        q = x + k * 0.706
                        zp = zz + sign * 1.15
                        g.box(q, 6.76, zp, 1.129, 6.78, 0.072, "Basalt", (0.205, 0.146, 0.085))
                        for side in (-1, 1):
                            g.box(
                                q + side * 0.607,
                                6.81,
                                zp + 0.08 * sign,
                                0.122,
                                6.799,
                                0.21,
                                "Stone",
                                AGE,
                            )
                            g.beam(
                                (q + side * 0.607, 10.18, zp + 0.08 * sign),
                                (q, 10.876, zp + 0.08 * sign),
                                0.139,
                                "Stone",
                                AGE,
                            )
                    g.box(x, 11.153, zz + sign * 0.623, pw * 0.736, 0.361, 1.572, "Stone", LIME)
                    g.box(x, 11.961, zz + sign * 0.59, pw * 0.691, 1.3, 1.51, "Ochre", AGE)
            a += pw
            if j == 3:
                for side in (-1, 1):
                    zz = z + side * 6.13
                    cx = s * (a + w / 2)
                    g.box(cx, 10.68, zz, w, 1.061, 0.591, "Timber", OAK)
                    for k in range(17):
                        g.box(
                            s * (a + (k + 0.5) * w / 17),
                            11.65,
                            zz,
                            w / 17 - 0.046,
                            1.19,
                            0.26,
                            "Timber",
                            PINE,
                        )
                    for v in [0, 1]:
                        for level in [0, 1, 2]:
                            g.beam(
                                (s * (a + w * v), 3.22, zz),
                                (s * (a + w * v + (1 - 2 * v) * (9.61 - level * 2.2)), 10.33, zz),
                                0.32,
                                "Timber",
                                PINE,
                            )
            else:
                arch(
                    g,
                    s * (a + w / 2),
                    z,
                    w / 2,
                    5.7 + (w - 10) * 0.281,
                    1.09,
                    t,
                    d,
                    True,
                    True,
                    0.84,
                    26,
                )
            a += w
            if a > 120:
                break
    g.box(0, 11.198, z, 252, 0.416, d + 0.4, "Coping", AGE)
    rail = G("old.Spindle")
    rail.turn(
        0,
        0,
        [
            (0.118, 0),
            (0.118, 0.171),
            (0.077, 0.254),
            (0.126, 0.425),
            (0.113, 0.556),
            (0.067, 0.75),
            (0.11, 0.825),
            (0.108, 0.91),
        ],
        "Stone",
        LIME,
        6,
    )
    for sign in [-1, 1]:
        zz = z + sign * 6.378
        g.box(0, 12.421, zz, 250, 0.21, 0.522, "Coping", WHITE)
        for j in range(-265, 266):
            if j % 11:
                rail.place((0.464 * j, 11.406, zz))
            else:
                g.box(j * 0.464, 11.981, zz, 0.695, 1.15, 0.673, "Coping", LIME)
        for j in range(-190, 191):
            g.box(j * 0.653, 10.941, zz + sign * 0.13, 0.336, 0.34, 0.584, "Stone", AGE)
        for x in range(-112, 113, 16):
            g.post(x, 12.526, zz, 0.057, 1.421, "Iron", FE, 7)
            g.turn(
                x,
                zz,
                [(0.084, 13.93), (0.211, 14.087), (0.21, 14.421), (0.07, 14.597)],
                "Iron",
                FE,
                6,
            )


def distant():
    g = G("Upstream")
    z = -484
    for i in range(-3, 4):
        x = i * 56
        g.box(x, 6.5, z, 3.018, 16.22, 12, "Granite", GREY)
        for f in (-1, 1):
            g.turn(x, z + 6 * f, [(2.91, -1), (2.77, 2.91), (1.5, 4.49)], "Basalt", GREY, 8)
        if i < 3:
            arch(g, x + 28, z, 26.21, 10.19, 2.94, 14.7, 10, band=0.62, n=18)
    g.box(0, 15.18, z, 354, 0.96, 12, "Coping", GREY)


def river():
    # Fine displaced grid in navigable water. Matching edges on the coarser
    # downstream sheets are well beyond the paths and the piers.
    for step, grid in [(0.55, 40), (2.2, 10)]:
        g = G("Tide " + str(grid))
        verts, idx = B.group(g.name, "water")
        for j in range(grid + 1):
            for i in range(grid + 1):
                verts.append(
                    (
                        i * step,
                        0.0,
                        j * step,
                        0,
                        1,
                        0,
                        1,
                        0,
                        0,
                        1,
                        i / grid,
                        j / grid,
                        0,
                        0,
                        1,
                        1,
                        1,
                        1,
                    )
                )
                if i * j:
                    k = j * (grid + 1) + i
                    idx.extend([k - grid - 2, k - 1, k, k - grid - 2, k, k - grid - 1])
        for j in range(-32, 14):
            for i in range(-6, 6):
                if (-5 <= j < 7 and -3 <= i < 5) == (grid == 40):
                    g.place((i * 22, 0, j * 22))
