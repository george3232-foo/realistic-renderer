"""Riad seen from the upper parapet. Local +Z points out of a wall and into the patio."""

from contextlib import contextmanager
from math import pi, sin, cos, hypot, atan2, sqrt
import numpy as np
from geometry import Build, unit
from patterns import finish

Y = np.array([0.0, 1.0, 0.0])


class Riad(Build):
    def __init__(self):
        super().__init__(True)
        self.origin = np.zeros(3)
        self.axes = np.eye(3)
        self.part = "house"
        self.j["asset"]["generator"] = "Canal Court / Balcony study"

    @contextmanager
    def frame(self, pos=(0, 0, 0), yaw=0, part=None):
        prev = self.origin, self.axes, self.part
        self.origin = self.world(pos)
        self.axes = self.axes @ np.array(
            [[cos(yaw), 0, sin(yaw)], [0, 1, 0], [-sin(yaw), 0, cos(yaw)]]
        )
        self.part = part or self.part
        try:
            yield
        finally:
            self.origin, self.axes, self.part = prev

    def world(self, a):
        return np.asarray(a) @ self.axes.T + self.origin

    def face(self, points, mat, group=None, scale=1, uv=None, normal=None, bake=False, color=1):
        pts = self.world(points)
        if normal is not None:
            normal = np.asarray(normal) @ self.axes.T
        group = self.part if group in ("court", None) else group
        super().face(pts, mat, group, scale, uv, normal, False, color)
        if bake:
            assert len(pts) == 4
            # Only rectangular surfaces go in UV1. Small profiles use vertex transfer.
            w, h = [np.linalg.norm(pts[i] - pts[0]) for i in (1, 3)]
            if min(w, h) > 0.035:
                res = 24 if bake is True else bake
                verts = self.group(group, mat)[0]
                self.charts.append(
                    (max(2, round(w * res)), max(2, round(h * res)), verts, len(verts) - 4)
                )

    def sphere(self, p, r, mat, n=10, stretch=(1, 1, 1), color=1):
        def pt(i, j):
            a = (i / n - 0.5) * (pi - 0.014)
            t = j * pi / n
            v = np.array([cos(a) * cos(t), sin(a), cos(a) * sin(t)])
            return p + np.array(stretch) * v * r, unit(v / stretch)

        for i in range(n):
            for j in range(n * 2):
                pts, norm = zip(
                    *[pt(ii, jj) for ii, jj in [(i, j + 1), (i, j), (i + 1, j), (i + 1, j + 1)]]
                )
                self.face(pts, mat, normal=norm, color=color)

    def rod(self, a, b, r, mat, n=7, r2=None):
        a = np.asarray(a)
        b = np.asarray(b)
        d = unit(b - a)
        t = unit(np.cross(d, Y if abs(d[1]) < 0.96 else [1, 0, 0]))
        u = np.cross(d, t)

        def v(i):
            return cos(2 * pi * i / n) * t + sin(2 * pi * i / n) * u

        for i in range(n):
            ax = v(i)
            bx = v(i + 1)
            rr = r if r2 is None else r2
            self.face(
                [a + r * ax, a + r * bx, b + rr * bx, b + rr * ax], mat, normal=[ax, bx, bx, ax]
            )

    def slab(self, x0, z0, x1, z1, y, mat, scale, rate=32, turn=False):
        points = [(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)]
        if turn:
            points = points[1:] + points[:1]
        self.face(
            points,
            mat,
            uv=[
                (
                    ((x - x0) / scale, (z1 - z) / scale)
                    if not turn
                    else ((z1 - z) / scale, (x1 - x) / scale)
                )
                for x, _, z in points
            ],
            bake=rate,
        )

    def panel(self, x0, x1, y0, y1, z, mat, scale, rate=24, dx=0.5, dy=0.5):
        pts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        self.face(
            pts,
            mat,
            uv=[
                ((x - (x0 + x1) * 0.5) / scale + dx, (y - (y0 + y1) * 0.5) / scale + dy)
                for x, y, _ in pts
            ],
            bake=rate,
        )

    def chart_start(self, mat):
        return len(self.group(self.part, mat)[0])

    def chart_end(self, mat, start, rate):
        verts = self.group(self.part, mat)[0]
        arr = np.asarray(verts[start:])
        coords = (arr[:, :3] - self.origin) @ self.axes[:, :2]
        coords -= coords.min(axis=0)
        extent = coords.max(axis=0)
        self.charts.append(
            (
                max(3, round(extent[0] * rate)),
                max(3, round(extent[1] * rate)),
                verts,
                start,
                coords / extent,
            )
        )

    def surround(self, x, y, z, w, h, t, thick, mat):
        def loop(s, k):
            return [
                (x + a * (w / 2 - s * t), y + c * (h / 2 - s * t), z + k * thick)
                for a, c in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]

        rings = [loop(*pair) for pair in [(0, 0), (0.22, 1), (0.64, 1), (1, 0.06)]]
        for a, b in zip(rings, rings[1:]):
            for i in range(4):
                self.face([a[i - 1], a[i], b[i], b[i - 1]], mat, scale=0.72)


def arch(b, w, spring, tip, ceiling, depth, style, full=True):
    """Extrude the inner vault around an actual opening. Front ribbons follow each cusp."""
    high = style == "crown"
    roundArch = style == "round"
    d = depth * 0.5
    half = w * 0.5
    count = 72 if high else 48 if not roundArch else 28
    lobes = 8 if style == "swag" else 12 if high else 6

    def xy(t):
        if roundArch:
            return (-half * cos(t * pi), spring + (tip - spring) * sin(pi * t))
        a = 2 * t - 1
        u = abs(a)
        phase = abs(sin(lobes * t * pi))
        # Concave shoulders and a pendant transition between each shallow lobe.
        height = (
            1.0
            - u**0.763
            + 0.029 * sin(pi * u)
            + (0.054 if high else 0.077) * phase**0.824
            + 0.016 * sin(2 * lobes * pi * t) ** 2
        )
        height -= (0.046 if high else 0.069) * (1.0 - phase) ** 3 * sin(pi * u) ** 0.24
        return a * half, spring + (tip - spring) * height

    path = [xy(i / count) for i in range(count + 1)]

    def archface(seq, mat, step):
        b.face(seq, mat, uv=[(x / step + 0.5, y / step + 0.27) for x, y, _ in seq])

    mat = "lace" if not roundArch else "gypsum"
    first = b.chart_start(mat)
    for i in range(count):
        x, y = path[i]
        X, Y = path[i + 1]
        archface(
            [(x, y, d), (X, Y, d), (X, ceiling, d), (x, ceiling, d)], mat, 0.449 if high else 0.299
        )
    b.chart_end(mat, first, 48 if high else 38)
    for i in range(count):
        x, y = path[i]
        X, Y = path[i + 1]
        lo = (x, y, d)
        hi = (X, Y, d)
        top = ceiling
        b.face([(X, Y, -d), (x, y, -d), (x, top, -d), (X, top, -d)], "gypsum")
        if high:
            # Step the inner soffit down from the decorated face. The deep pocket
            # receives less light than the arris that faces into the well.
            profile = [(d, 0.0), (0.086, -0.007), (0.069, -0.019), (-0.067, -0.019), (-d, 0)]
            for (da, ha), (db, hb), ma in zip(
                profile, profile[1:], ["pink", "gypsum", "pink", "gypsum"]
            ):
                b.face(
                    [(x, y + hb, db), (X, Y + hb, db), (X, Y + ha, da), (x, y + ha, da)],
                    ma,
                    scale=0.52,
                )
        else:
            b.face([(x, y, -d), (X, Y, -d), hi, lo], "pink", scale=0.48)
        layers = [(0, 0), (0.009, 0.011), (0.021, 0.011), (0.026, 0.004)]
        if high:
            layers += [(0.046, 0.005), (0.059, 0.016), (0.079, 0.015), (0.088, 0.003)]
        for j, ((dh, dd), (hh, ee)) in enumerate(zip(layers, layers[1:])):
            b.face(
                [(x, y + dh, d + dd), (X, Y + dh, d + dd), (X, Y + hh, d + ee), (x, y + hh, d + ee)],
                "pink" if j == 0 else "gypsum" if j in (2, 4) else "lace",
                scale=0.36,
            )
        if high:
            # Tiny scalloped corbels on the lower edge of each arch; rake their
            # facets independently so that a bright silhouette breaks over shadow.
            r = (i + 0.5) / count
            s = sin(pi * r) * 0.35 + 0.65
            mx = (x + X) * 0.5
            my = (y + Y) * 0.5
            front = 0.5 * depth + 0.027
            a = (x, y + 0.015, d + 0.006)
            c = (X, Y + 0.015, d + 0.006)
            tip = (mx, my - 0.018 * s, front - 0.004)
            spine = (mx, my + 0.038, front + 0.012)
            b.face([a, tip, spine], "milk", scale=0.42)
            b.face([tip, c, spine], "lace", scale=0.235)
            b.face([tip, a, (mx, my + 0.012, d - 0.043), c], "gypsum")
            # Triangular pocket facets alternate above the plaster arch ribbons.
            # Work in the plane of the arch so the painted pattern follows each band.
            if i % 2 == 0:
                bx, by = path[i + 2]
                apex = (X, Y + (0.094 + 0.039 * sin(7 * r)), d + 0.023)
                p0 = (x, y + 0.069, d + 0.006)
                p1 = (bx, by + 0.069, d + 0.006)
                base = (X, Y + 0.041, d + 0.014)
                b.face([p0, base, apex], "lace", scale=0.193)
                b.face([base, p1, apex], "milk", scale=0.229)
                b.face([p1, (X, Y + 0.15, d + 0.002), apex], "lace", scale=0.206)
                b.face([apex, (X, Y + 0.15, d + 0.002), p0], "gypsum", scale=0.361)
            if i % 4 == 0:
                # Alternating raised lozenges above the scalloped edge.
                sx, sy = path[i + 4]
                cx, cy = path[i + 2]
                low = (cx, cy + 0.11, d + 0.019)
                centre = (cx, cy + 0.198, d + 0.035)
                crown = (cx, cy + 0.239, d + 0.003)
                ring = [(x, y + 0.163, d + 0.002), low, (sx, sy + 0.163, d + 0.002), crown]
                if max(p[1] for p in ring) < ceiling - 0.005:
                    for rr, ss in zip(ring, ring[1:] + ring[:1]):
                        b.face([rr, ss, centre], "lace", scale=0.292)
    if full:
        for x, dir in [(-half, -1), (half, 1)]:
            b.face(
                [
                    (x, spring, d * dir),
                    (x, spring, -d * dir),
                    (x, ceiling, -d * dir),
                    (x, ceiling, d * dir),
                ],
                "gypsum",
            )


def rail(b, x, z, w):
    # Low cedar gallery balustrade: housed panels, mitred millwork and a handrail.
    y = 3.806
    h = 0.597
    y += 0.042
    b.box((x, y, z), (w, h, 0.083), "cherry", scale=1.34, bake=26)
    for yy, s in [(3.571, 0.044), (3.608, 0.021), (3.82, 0.033), (4.096, 0.044), (4.121, 0.051)]:
        b.box(
            (x, yy, z + 0.016),
            (w + 0.021, s, 0.071 if yy != 4.121 else 0.083),
            "teak" if yy != 3.608 else "darkwood",
            scale=0.79,
        )
    # Slim inset backing for the chamfered end of the panel.
    b.box((x, y, z + 0.044), (w - 0.014, h - 0.034, 0.012), "cherry", scale=1.17, bake=28)
    n = 3 if w > 1.15 else 2
    for i in range(n):
        c = x + w * ((i + 0.5) / n - 0.5)
        for yy, ph in [(3.722, 0.185), (3.959, 0.21)]:
            b.surround(c, yy, z + 0.053, w / n - 0.025, ph, 0.041, 0.019, "teak")
            b.surround(c, yy, z + 0.054, w / n - 0.12, ph - 0.093, 0.008, 0.009, "darkwood")
            b.box((c, yy, z + 0.061), (w / n - 0.151, ph - 0.117, 0.017), "cherry", scale=0.61)
        if i < n - 1:
            b.box((c + 0.5 * w / n, y, z + 0.065), (0.039, 0.569, 0.063), "teak")
            b.sphere((c + 0.5 * w / n, 3.813, z + 0.094), 0.014, "oldgold", 4)


def pier(b, x, z, corner=False):
    w = 0.277 if not corner else 0.315

    def block(y0, y1, size, mat, step=0.47):
        b.box(
            (x, (y1 + y0) / 2, z),
            (size, y1 - y0, size),
            mat,
            scale=step,
            bake=24 if y1 - y0 > 0.11 else False,
        )

    block(0, 0.088, w + 0.081, "walk")
    block(0.088, 0.544, w + 0.023, "walk", 0.74)
    block(0.544, 0.611, w + 0.025, "frame", 0.134)
    block(0.611, 0.665, w + 0.059, "ledge")
    block(0.665, 0.701, w + 0.024, "pink")
    block(0.701, 1.836, w, "gypsum", 1.17)
    block(1.836, 1.877, w + 0.043, "ledge")
    block(1.877, 1.919, w + 0.023, "milk")
    block(1.919, 2.063, w + 0.034, "lace")
    block(2.063, 2.107, w + 0.065, "ledge")
    block(2.107, 2.141, w + 0.093, "gypsum")
    block(2.141, 2.756, w + 0.012, "milk")
    block(2.756, 2.814, w + 0.086, "ledge")
    block(2.814, 3.358, w + 0.021, "lace", 0.337)
    if not corner:
        if abs(x) > 1.99:
            x += 0.084 if x > 0 else -0.231
            z += 0.126 if z > 0 else -0.017
            # The pier sits on a corbel which spans the inward offset between storeys.
            b.box(
                (x - (0.042 if x > 0 else -0.116), 3.45, z - (0.095 if z > 0 else -0.0085)),
                (0.416, 0.081, 0.464),
                "milk",
                bake=27,
            )
        block(3.452, 3.542, w + 0.047, "ledge")
        block(3.542, 3.608, w + 0.026, "lace")
        block(3.608, 4.83, w - 0.006, "milk", 1.25)
        block(4.83, 4.867, w + 0.018, "ledge")
        block(4.867, 5.022, w + 0.021, "lace")
        block(5.022, 5.069, w + 0.042, "ledge")
        block(5.069, 5.114, w + 0.058, "gypsum")
        block(5.114, 5.205, w + 0.071, "lace")
        block(5.205, 5.271, w + 0.128, "milk")
        block(5.271, 6.592, w + 0.053, "lace", 0.333)


def lower_arcade(b, coords, edge, kind):
    width = coords[-1] - coords[0]
    cx = 0.5 * (coords[-1] + coords[0])
    z = 0
    for i, (x1, x2) in enumerate(zip(coords, coords[1:])):
        x = (x1 + x2) * 0.5
        w = x2 - x1 - 0.27
        with b.frame((x, 0, z)):
            arch(
                b,
                w,
                1.79 if i == 1 else 1.768,
                2.643 if i == 1 else 2.491,
                2.81,
                0.235,
                "lower",
                False,
            )
            b.box((0, 2.995, -0.032), (w, 0.388, 0.203), "pink", scale=0.516, bake=True)
            # A second, shallow festoon between the belt courses.
            arch(b, w, 2.802, 3.166, 3.273, 0.207, "swag", False)
        rail(b, x, -0.029 if kind == "rear" else 0.126, w + 0.032)
        b.box(
            (x, 3.491, 0.0 if kind == "rear" else 0.091),
            (w + 0.054, 0.122, 0.239),
            "gypsum",
            scale=0.821,
            bake=36,
        )
    for y, h, dep, mat in [
        (2.788, 0.029, 0.263, "ledge"),
        (2.839, 0.022, 0.253, "milk"),
        (3.24, 0.079, 0.285, "lace"),
        (3.3, 0.043, 0.307, "ledge"),
        (3.37, 0.118, 0.342, "gypsum"),
        (3.441, 0.017, 0.347, "ledge"),
    ]:
        b.box(
            (cx, y, -0.004),
            (width + 0.09, h, dep),
            mat,
            scale=0.491 if mat == "lace" else 1.26,
            bake=True,
        )
    if kind in ("east", "open"):
        # Recessed cedar screens have a plaster jamb on either side. The dark backing
        # sits behind the tops of the rails rather than extending into the side wall.
        for end in coords[1:3]:
            b.box((end, 3.816, -0.103), (0.212, 0.764, 0.301), "gypsum", scale=0.914, bake=34)
            b.box((end, 4.227, -0.089), (0.212, 0.043, 0.317), "milk", scale=0.634, bake=32)
        if kind == "open":
            for u in [-0.802, 0.974]:
                b.box((u, 3.819, -0.164), (0.179, 0.747, 0.249), "gypsum", scale=0.765, bake=28)
            b.box((cx, 3.455, -0.161), (width, 0.058, 0.293), "gypsum", scale=0.873, bake=33)
            b.box((cx, 5.178, -2.185), (width, 0.275, 0.12), "darkwood", scale=1.211)
    # Pale stone threshold underneath each upright.
    b.box((cx, 3.437, -0.062), (width + 0.208, 0.034, 0.366), "milk", bake=24)
    # Behind the balustrade, the left return opens onto a darker tiled loggia.
    if kind != "open":
        b.box(
            (cx, 5.15, -0.325),
            (width + 0.275, 3.41, 0.17),
            "gypsum",
            scale=1.119,
            bake=True,
            faces=[0, 1, 2, 3, 5],
        )
        b.panel(
            coords[0] - 0.1375,
            coords[-1] + 0.1375,
            3.445,
            6.855,
            -0.24,
            "panel",
            0.746,
            38,
            dx=0 if kind == "rear" else 0.47,
            dy=0.9,
        )
    else:
        b.box((cx, 5.458, -2.38), (width + 0.28, 4.18, 0.19), "recess", scale=1.225, bake=18)
        b.box((cx, 6.063, -1.487), (width + 0.20, 0.194, 2.078), "darkwood")
        for x in np.arange(coords[0], coords[-1], 0.24):
            b.box((x, 5.927, -1.462), (0.073, 0.124, 2.033), "teak")
        for i in range(8):
            b.box((cx + 0.15, 3.465 + i * 0.093, -1.394 - 0.107 * i), (0.986, 0.105, 0.123), "cherry")
        for x in [coords[0] + 0.05, coords[-1] - 0.05]:
            b.box((x, 4.75, -1.241), (0.13, 2.7, 2.333), "gypsum", bake=16)
        # Shadowed return at the head of the shaded west landing. This also
        # frames the first strip of the geometric wall dado from above.
        b.box((1.797, 4.314, -1.46), (0.188, 1.733, 1.847), "darkwood", scale=1.37, bake=26)
        b.box((1.685, 3.784, -1.46), (0.048, 0.669, 1.807), "walk", scale=1.021, bake=27)
        b.box((1.693, 4.148, -1.461), (0.089, 0.081, 1.873), "oak", scale=0.8, bake=28)
    # End posts are dowelled into the lime curb.
    if kind != "open":
        for u in [-1, 1]:
            b.box(
                (cx + u * (width / 2 - 0.003), 4.973, -0.127), (0.155, 1.797, 0.239), "milk", bake=31
            )

    if kind == "rear":
        # A deeper moulded intrados behind the pointed outline goes into a horseshoe reveal.
        for i, (x1, x2) in enumerate(zip(coords, coords[1:])):
            mid = (x1 + x2) * 0.5
            span = x2 - x1
            w = span - (0.691 if i == 1 else 0.59)
            with b.frame((mid, 0, -0.159)):
                arch(b, w, 1.273, 1.802 if i == 1 else 1.749, 2.983, 0.141, "round", False)
                for s in [-1, 1]:
                    xx = s * (span + w) / 4
                    b.box(
                        (xx, 1.49, 0.005),
                        ((span - w) / 2, 2.98, 0.142),
                        "gypsum",
                        bake=30,
                        scale=0.877,
                    )
                    b.box(
                        (xx, 0.28, 0.035),
                        ((span - w) / 2 + 0.008, 0.56, 0.115),
                        "walk",
                        bake=27,
                        scale=0.596,
                    )
                    b.box((xx, 1.41, 0.012), ((span - w) / 2 + 0.043, 0.054, 0.168), "ledge")
                    b.box((s * (w * 0.5 + 0.016), 0.98, 0.075), (0.026, 0.844, 0.047), "pietra")
                # Layer the shadow line and beaded spandrel inside the round door.
                for j in range(22):
                    a = j * pi / 22
                    c = (j + 1) * pi / 22

                    def outline(t, offset):
                        return (
                            (w * 0.50 + offset) * cos(t),
                            1.273 + ((0.529 if i == 1 else 0.476) + offset) * sin(t),
                            0.075,
                        )

                    b.face(
                        [outline(a, 0), outline(a, 0.015), outline(c, 0.015), outline(c, 0)],
                        "pink",
                        scale=0.867,
                    )
                if i != 1:
                    # Deep cedar threshold; the stair to the salon appears in the centre only.
                    b.box(
                        (0, 0.918, -0.427), (w + 0.008, 1.836, 0.064), "darkwood", scale=1.55, bake=26
                    )
                    for sign in [-1, 1]:
                        b.surround(0.193 * sign, 0.738, -0.389, 0.313, 1.232, 0.02, 0.021, "oak")
                    b.box((0, 0.015, -0.33), (w, 0.03, 0.239), "darkwood", scale=0.811)
    # Deep returns are needed between the end of the railing and its corner post.
    for end in (coords[0], coords[-1]):
        b.box((end, 3.801, -0.046), (0.222, 0.705, 0.156), "cherry", scale=0.663, bake=26)
    # Ground-floor return, including the central corridor beyond the row of arches.
    wall = -0.447
    b.box((cx, 3.139, -1.03), (width + 0.41, 0.331, 1.646), "pink", bake=12)
    for i, (x1, x2) in enumerate(zip(coords, coords[1:])):
        x = (x1 + x2) / 2
        extent = x2 - x1
        w = extent - 0.327
        main = kind == "rear" and i == 1
        with b.frame((x, 0, wall)):
            arch(
                b, w, 1.664 if main else 1.537, 2.258 if main else 2.126, 3.174, 0.172, "round", False
            )
            for sign in [-1, 1]:
                b.box((sign * (w / 2 + 0.081), 1.548, 0), (0.163, 3.096, 0.174), "gypsum", bake=21)
                b.box(
                    (sign * (w / 2 + 0.082), 0.293, 0.04),
                    (0.162, 0.586, 0.129),
                    "walk",
                    scale=0.782,
                    bake=18,
                )
                b.box((sign * (w / 2 + 0.082), 1.612, 0.006), (0.162, 0.065, 0.219), "ledge")
                b.box(
                    (sign * extent * 0.5, 1.47, -0.921),
                    (0.117, 2.94, 1.662),
                    "recess",
                    scale=1.13,
                    bake=14,
                )
            b.box((0, 1.53, -1.659), (extent, 3.071, 0.086), "soot")
            if main:
                for k in range(5):
                    b.box(
                        (0, 0.044 + k * 0.087, -0.242 - k * 0.269),
                        (w + 0.045, 0.099, 0.274),
                        "pietra",
                        scale=0.64,
                        bake=32,
                    )
                for k in range(5):
                    b.box(
                        (0, 0.043 + k * 0.087, -0.098 - k * 0.269),
                        (w + 0.039, 0.073, 0.014),
                        "landing",
                        scale=0.237,
                    )
                    b.box(
                        (0, 0.093 + k * 0.087, -0.095 - k * 0.269),
                        (w + 0.042, 0.011, 0.039),
                        "darkwood",
                        scale=0.512,
                    )
                b.slab(-0.444, -0.355, 0.444, -0.107, 0.104, "landing", 0.921, 37)
                for k in range(8):
                    b.box(((k - 3.5) * w / 8, 1.274, -1.541), (w / 8 - 0.007, 1.79, 0.08), "teak")
            else:
                for k in range(4):
                    b.box(((k - 1.5) * w / 4, 1.22, -0.68), (w / 4 - 0.008, 2.422, 0.048), "darkwood")
                b.surround(0, 1.21, -0.654, w - 0.06, 1.994, 0.039, 0.024, "teak")
                for end in [-0.041, 0.041]:
                    b.sphere((end, 1.12, -0.631), 0.019, "brass", 4)


def floors(b):
    b.slab(-1.475, -2.046, 1.475, 2.046, 0, "salon", 0.72, 66)
    for s in [-1, 1]:
        with b.frame(yaw=pi if s > 0 else 0):
            b.slab(-1.597, -2.168, 1.597, -2.046, 0, "frame", 0.122, 38, True)
            b.slab(-1.597, -2.046, -1.475, 2.046, 0, "frame", 0.122, 38)
            b.slab(-5, -5, 5, -2.168, 0, "walk", 1.302, 35)
            b.slab(-5, -2.168, -1.597, 2.168, 0, "walk", 1.302, 43)
            b.slab(-4.55, -4.49, 4.55, -2.295, 3.447, "landing", 0.642, 22)
            b.slab(-4.55, -2.295, -2.194, 2.295, 3.447, "landing", 0.598, 33)
            b.box((0, 3.385, -3.39), (9.1, 0.119, 2.19), "gypsum", bake=13, faces=[3, 4, 5])
            b.box((-3.371, 3.385, 0), (2.355, 0.119, 4.59), "gypsum", bake=13, faces=[0, 1, 3])


def upper(b):
    # Eight-sided lantern above a rectangular lower storey. Chamfered corner
    # arches tie adjacent walls together without blocking the upper balcony.
    octagon = [
        (-0.777, -2.216),
        (0.777, -2.216),
        (2.183, -0.987),
        (2.156, 0.832),
        (0.777, 2.401),
        (-0.777, 2.404),
        (-2.334, 0.956),
        (-2.342, -0.947),
    ]
    for i, ((x, z), (u, v)) in enumerate(zip(octagon, octagon[1:] + octagon[:1])):
        L = hypot(u - x, v - z)
        yaw = atan2(z - v, u - x)
        with b.frame(((x + u) / 2, 0, (z + v) / 2), yaw, "canopy"):
            peak = [6.424, 6.342, 6.441, 6.284, 6.362, 6.248, 6.427, 6.333][i]
            arch(b, L - 0.241, 5.309, peak, 6.595, 0.205, "crown")
            for end in [-1.0, 1.0]:
                mid = end * (L * 0.5 - 0.062)
                b.box((mid, 5.952, -0.006), (0.139, 1.289, 0.224), "lace", scale=0.232, bake=36)
            b.box((0, 7.013, -0.025), (L + 0.158, 0.835, 0.28), "gypsum", faces=[0, 1, 3, 5])
            b.panel(-L / 2 - 0.038, L / 2 + 0.038, 6.596, 7.448, 0.116, "lace", 0.59, 32)
            for y, t, dep, mat in [
                (6.604, 0.022, 0.129, "ledge"),
                (6.642, 0.022, 0.131, "milk"),
                (7.111, 0.047, 0.131, "lace"),
            ]:
                b.panel(
                    -L * 0.5 - 0.012,
                    L * 0.5 + 0.012,
                    y - 0.5 * t,
                    y + 0.5 * t,
                    0.1221,
                    mat,
                    0.167,
                    31,
                )
            for j in [-1, 0, 1]:
                cx = L * j / 3
                b.surround(cx, 6.887, 0.117, L / 3 - 0.024, 0.343, 0.031, 0.006, "milk")
                b.panel(cx - L / 6 + 0.037, cx + L / 6 - 0.037, 6.746, 7.029, 0.118, "lace", 0.57, 35)
    # Close the upper corners beneath the roof. Each end of a suspension crossbar
    # is housed in the masonry behind it; the chain meets the underside at 6.408 m.
    for lx, lz in [(-1.756, -1.893), (1.495, -1.988)]:
        b.box((lx, 6.438, (-2.507 + lz + 0.046) * 0.5), (0.074, 0.06, 2.507 + lz + 0.046), "oak")
    for sign in [-1, 1]:
        with b.frame((sign * 2.483, 0, 1.766), -pi * 0.5 * sign, "soffit"):
            b.box((0, 6.03, -0.053), (1.912, 3.85, 0.144), "milk", faces=[0, 1, 2, 3, 5])
            b.panel(-0.956, 0.956, 4.105, 7.955, 0.019, "panel", 0.802, 32)
            for u in [-0.79, -0.284, 0.284, 0.79]:
                b.surround(u, 6.166, 0.02, 0.476, 2.38, 0.041, 0.018, "gypsum")
                b.panel(u - 0.177, u + 0.177, 5.11, 7.222, 0.023, "lace", 0.342, 39)
        # A broad sloping parapet return above the near side of the well.
        with b.frame((sign * 1.655, 0, 1.864), pi + sign * 0.81, "frieze"):
            b.box((0, 6.521, -0.072), (2.456, 1.696, 0.135), "gypsum", faces=[0, 1, 2, 3, 5])
            b.panel(-1.228, 1.228, 5.673, 7.369, -0.0045, "lace", 0.263, 47)
            for j in range(-3, 4):
                cx = j * 0.339
                b.surround(cx, 6.911, -0.004, 0.311, 0.68, 0.017, 0.012, "milk")
                b.panel(cx - 0.133, cx + 0.133, 6.601, 7.222, -0.002, "panel", 0.329, 48)
            for yy, t in [(6.504, 0.058), (6.536, 0.017), (7.298, 0.059), (7.354, 0.052)]:
                b.box((0, yy, 0.009), (2.482, t, 0.06), "milk", bake=28)
    # Extra depth between the near reveals and the rear gallery.
    for s in [-1, 1]:
        b.box((s * 1.716, 5.976, -2.29), (0.218, 0.215, 0.266), "milk", scale=0.641, bake=27)
    # Three-sided envelope at the parapet. Roll the returns at the intersections so
    # there are no visible open ends of the gallery in the upper storey.
    for s in [-1, 1]:
        with b.frame((s * 1.74, 0, 1.863), pi + s * 0.816, "return"):
            b.box((0, 6.903, -0.22), (2.317, 1.354, 0.234), "milk", faces=[0, 1, 2, 3, 5], bake=23)
            b.panel(-1.164, 1.164, 6.23, 7.58, -0.103, "lace", 0.265, 32)
        # The projected post is a solid wedge with its top pitched slightly towards the court.
        cx = s * 0.817 - 0.117
        with b.frame((cx, 0, 2.125), pi + s * 0.678, "sill_detail"):
            b.box((0, 6.96, -0.095), (0.172, 0.894, 0.191), "milk", scale=0.804, bake=33)
            b.box((0, 7.381, -0.159), (0.195, 0.128, 0.311), "milk", scale=0.901, bake=36)
            b.lathe(
                [
                    (0.079, 6.98),
                    (0.095, 7.194),
                    (0.094, 7.339),
                    (0.089, 7.362),
                    (0.094, 7.409),
                    (0.083, 7.435),
                    (0.062, 7.44),
                    (0.021, 7.44),
                    (0.003, 7.435),
                ],
                "milk",
                n=24,
            )
            b.lathe([(0.064, 7.439), (0.056, 7.449), (0.029, 7.45), (0.022, 7.438)], "sill", n=24)
            b.lathe([(0.027, 7.438), (0.026, 7.447), (0.003, 7.448)], "pietra", n=20)
        # Raised balustrade and carved side cheeks over the join between the returns.
        with b.frame((s * 1.165 - 0.124, 0, 1.996), pi + s * 0.72, "sill_wing"):
            b.box((0, 6.999, -0.144), (1.11, 0.82, 0.352), "milk", scale=0.924, bake=32)
            b.panel(-0.552, 0.552, 6.59, 7.344, 0.033, "lace", 0.345, 36)
            b.box((0, 7.34, -0.119), (1.14, 0.117, 0.312), "milk", scale=1.021, bake=33)
            b.box((0, 7.289, 0.047), (1.103, 0.045, 0.056), "ledge", scale=1.025, bake=32)
        b.box((2.702 * s, 6.86, 1.917), (1.055, 1.687, 1.636), "milk", bake=27, scale=1.268)
        b.box((1.429 * s, 6.967, 2.475), (2.161, 0.981, 0.45), "milk", bake=23)
        # Fillet the deep gallery return at the joint between the two parapets.
        with b.frame((s * 1.552, 0, 1.571), pi + s * 0.684, "return"):
            b.box((0, 7.098, -0.083), (1.902, 0.605, 0.133), "milk", scale=1.029, bake=31)
            b.panel(-0.951, 0.951, 6.80, 7.396, -0.020, "lace", 0.301, 37)
    # Far ledge on top of the wall and the projecting near parapet.
    for x in [-1, 1]:
        b.box((x * 2.427, 7.35, -0.056), (0.311, 0.735, 4.971), "milk", scale=1.311, bake=19)
    b.box((0, 7.283, -2.40), (4.587, 0.786, 0.381), "milk", scale=1.3, bake=17)
    b.box((0, 7.035, 2.386), (4.682, 0.897, 0.333), "milk", scale=0.882, bake=27)
    b.box((0, 7.486, 2.405), (4.65, 0.085, 0.423), "sill", scale=0.851, bake=48)
    b.box((0, 7.431, 2.192), (4.677, 0.044, 0.028), "milk", scale=0.759)


def build(b):
    floors(b)
    back = [-2.04, -0.777, 0.777, 2.04]
    side = [-2.216, -0.93, 0.69, 2.203]
    for x in back:
        for z in (-2.216, 2.203):
            pier(b, x, z, abs(x) > 1)
    for x in (-2.04, 2.04):
        for z in side[1:3]:
            pier(b, x, z)
    for pos, angle, posts, kind in [
        ((0, 0, -2.216), 0, back, "rear"),
        ((2.04, 0, 0), -pi / 2, side, "east"),
        ((0, 0, 2.203), pi, back, "south"),
        ((-2.04, 0, 0), pi / 2, [-z for z in side[::-1]], "open"),
    ]:
        with b.frame(pos, angle, kind):
            lower_arcade(b, posts, pos, kind)
    # Close the outer corners of the circulation gallery and the backs of its recesses.
    for sx in [-1, 1]:
        for sz in [-1, 1]:
            b.box(
                (sx * 2.98, 1.498, sz * 2.76 - 0.006),
                (0.19, 3.0, 1.31),
                "gypsum",
                bake=17,
                scale=0.88,
            )
            b.box(
                (sx * 2.503, 1.497, sz * 3.171 - 0.007),
                (1.01, 3.0, 0.214),
                "gypsum",
                bake=17,
                scale=0.95,
            )
            b.box(
                (sx * 2.31, 5.02, sz * 2.559 - 0.006),
                (0.547, 3.298, 0.405),
                "pink",
                bake=18,
                scale=1.03,
            )
            b.box(
                (sx * 2.259, 5.024, sz * 2.28 - 0.006),
                (0.254, 3.3, 0.556),
                "panel",
                bake=20,
                scale=0.683,
            )
            b.box((sx * 2.066, 3.578, sz * 2.175 - 0.006), (0.27, 0.257, 0.282), "ledge", bake=21)
            b.box((sx * 2.071, 3.844, sz * 2.172 - 0.006), (0.239, 0.617, 0.244), "gypsum", bake=22)
            b.box((sx * 2.071, 4.133, sz * 2.172 - 0.006), (0.233, 0.073, 0.23), "teak")
    for sx in [-1, 1]:
        b.box((sx * 4.79, 1.7, 0), (0.24, 3.43, 9.8), "recess")
        b.box((0, 1.7, sx * 4.901), (9.8, 3.43, 0.154), "recess")
        b.box((sx * 4.37, 5.34, 0), (0.26, 4.03, 8.7), "gypsum")
        b.box((0, 5.34, sx * 4.29), (8.78, 4.03, 0.155), "gypsum")
        b.box((0, 6.766, sx * 3.225), (8.47, 0.167, 1.748), "gypsum")
        b.box((sx * 3.189, 6.766, 0), (1.755, 0.167, 5.164), "gypsum")
    upper(b)


if __name__ == "__main__":
    import sys

    b = Riad()
    finish(b)
    build(b)
    if "--shell" not in sys.argv:
        from furnishing import furnish

        furnish(b)
    b.export("riad")
