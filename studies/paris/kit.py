"""Small rigid primitives for the Paris set. Y is up; +Z faces the observer.

A Part is a building-local orthonormal frame: U to the right along its elevation,
Y in metres, D out of the stonework. It can place whole reusable meshes, or
emit a transformed detail into the current static mesh for unique visibility.
"""

from array import array
from math import cos, sin, pi, sqrt
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from geometry import Build


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, t):
    return (a[0] * t, a[1] * t, a[2] * t)


def unit(a):
    return mul(a, 1 / max(1e-14, sqrt(sum(t * t for t in a))))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def mix(a, b, t):
    return add(mul(a, 1 - t), mul(b, t))


class Set(Build):
    def __init__(self):
        super().__init__()
        self.j["asset"]["generator"] = "Canal Court / Paris"
        self.support = []
        self.tiles = []

    def group(self, name, mat):
        key = (name, mat)
        if key not in self.groups:
            self.groups[key] = [array("f"), array("I")]
        return self.groups[key]

    def finish(self):
        for key, (v, i) in self.groups.items():
            self.groups[key] = [np.frombuffer(v, "<f4").reshape(-1, 18), np.frombuffer(i, "<u4")]
        print(
            "unique vertices",
            sum(len(v) for v, i in self.groups.values()),
            "triangles",
            sum(len(i) // 3 for v, i in self.groups.values()),
        )
        # Use the shared 2k packer. Most receivers are window reveals and wall
        # piers; reserve the vertex stream for small cornice elements and curves.
        for name, mat, k, width, height in self.tiles:
            v = self.groups[name, mat][0]
            density = (
                10 if name in ("Rue Blond", "Rue Pavillons", "Quai 0", "Quai 1", "Rotonde") else 6
            )
            self.charts.append(
                (max(2, round(density * width)), max(2, round(density * height)), v, k)
            )
        print("light tiles", len(self.tiles), sum((w + 6) * (h + 6) for w, h, _, _ in self.charts))
        self.objects = self.support
        self.export("paris")


class Part:
    def __init__(self, b, name, p=(0, 0, 0), a=0):
        self.b, self.g, self.p, self.a = b, name, p, a
        self.c, self.s = cos(a), sin(a)

    def point(self, x, y, z):
        return (
            self.p[0] + self.c * x + self.s * z,
            self.p[1] + y,
            self.p[2] - self.s * x + self.c * z,
        )

    def at(self, x, y, z, yaw=0):
        return Part(self.b, self.g, self.point(x, y, z), self.a + yaw)

    def place(self, g, x, y, z, yaw=0, scale=(1, 1, 1)):
        self.b.instance(g, self.point(x, y, z), self.a + yaw, scale)

    def anchor(self, name, x, y, z):
        self.b.support.append(dict(type=name, part=self.g, at=self.point(x, y, z)))

    def base(self, name, x, y, z, w, d):
        for i, j in ((0, 0), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            self.anchor(name, x + i * w * 0.48, y, z + j * d * 0.48)

    def face(self, pts, m="Limestone", col=1, uv=None):
        w = [self.point(*p) for p in pts]
        along = unit(sub(w[1], w[0]))
        n = unit(cross(along, sub(w[-1], w[0])))
        if n == (0.0, 0.0, 0.0):
            raise ValueError((self.g, m, pts))
        v, i = self.b.group(self.g, m)
        k = len(v) // 18
        if not isinstance(col, (tuple, list)):
            col = (col, col, col)
        basis = (*n, *along, 1.0)
        tail = (-1.0, -1.0, *col, 1.0)
        if uv is None:
            # Continuous metric coordinates across the joins of the local wall.
            dx, _, dz = sub(pts[1], pts[0])
            vertical = abs(n[1]) < 0.78
            scale = 1 if m in ("Slate", "Zinc", "Louver") else 0.31
            side = abs(dz) > abs(dx) if dx or dz else abs(n[0] * self.c - n[2] * self.s) > 0.5
            uv = [
                ((z if side else x) * scale, (y if vertical else (x if side else z)) * scale)
                for x, y, z in pts
            ]
        for p, t in zip(w, uv):
            v.extend((*p, *basis, *t, *tail))
        i.extend((k, k + 1, k + 2))
        if len(w) == 4:
            i.extend((k, k + 2, k + 3))
        if (
            len(w) == 4
            and m in ("Course", "Limestone", "Louver", "Slate", "Zinc")
            and self.g.startswith(("Rue ", "Quai ", "Rotonde", "Pavillon"))
        ):
            a, d = sub(w[1], w[0]), sub(w[3], w[0])
            W, H = sqrt(sum(z * z for z in a)), sqrt(sum(z * z for z in d))
            if 0.24 <= min(W, H) and max(W, H) <= 40 and W * H <= 30:
                self.b.tiles.append((self.g, m, k, W, H))

    def box(self, x, y, z, w, h, d, m="Limestone", col=1, faces="frltbu"):
        assert w > 0 and h > 0 and d > 0, (self.g, x, y, z, w, h, d)
        a, b = x - w * 0.5, x + w * 0.5
        l, t = y - h * 0.5, y + h * 0.5
        u, f = z - d * 0.5, z + d * 0.5
        if "f" in faces:
            self.face([(a, l, f), (b, l, f), (b, t, f), (a, t, f)], m, col)
        if "r" in faces:
            self.face([(b, l, f), (b, l, u), (b, t, u), (b, t, f)], m, col)
        if "l" in faces:
            self.face([(a, l, u), (a, l, f), (a, t, f), (a, t, u)], m, col)
        if "t" in faces:
            self.face([(a, t, f), (b, t, f), (b, t, u), (a, t, u)], m, col)
        if "b" in faces:
            self.face([(a, l, u), (b, l, u), (b, l, f), (a, l, f)], m, col)
        if "u" in faces:
            self.face([(b, l, u), (a, l, u), (a, t, u), (b, t, u)], m, col)

    def front(self, x, y, z, w, h, m, col=1, repeat=(1, 1)):
        a, b = x - w / 2, x + w / 2
        l, t = y - h / 2, y + h / 2
        u, v = repeat
        self.face(
            [(a, l, z), (b, l, z), (b, t, z), (a, t, z)], m, col, [(0, v), (u, v), (u, 0), (0, 0)]
        )

    def rod(self, a, b, r, m="Iron", col=1, n=4, end=None, cap=False):
        v = unit(sub(b, a))
        right = unit(cross((0, 1, 0) if abs(v[1]) < 0.9 else (0, 0, 1), v))
        up = cross(v, right)

        def radial(i):
            t = (i + 0.5) * 2 * pi / n
            return add(mul(right, cos(t)), mul(up, sin(t)))

        for i in range(n):
            u, w = radial(i), radial(i + 1)
            s = end if end is not None else r
            p, q, j, k = add(a, mul(u, r)), add(a, mul(w, r)), add(b, mul(w, s)), add(b, mul(u, s))
            self.face([p, q, j, k], m, col)
            if cap:
                self.face([a, q, p], m, col)
                self.face([b, k, j], m, col)

    def profile(self, x, y, z, levels, m="Limestone", col=1, n=12):
        for (h, r), (k, s) in zip(levels, levels[1:]):
            self.rod((x, y + h, z), (x, y + k, z), r, m, col, n, s)

    def arch(self, x, y, z, r, span, depth, m="Limestone", col=1, n=16, rise=None):
        # Intrados, extrados and front fillet, open back embedded in the wall.
        rise = r if rise is None else rise

        def pt(i, k, d):
            t = i * pi / n
            return x + (r + k) * cos(t), y + (rise + k) * sin(t), z + d

        for i in range(n):
            a, b, c, d = pt(i, 0, 0), pt(i, span, 0), pt(i + 1, span, 0), pt(i + 1, 0, 0)
            self.face([a, b, c, d], m, col)
            self.face([pt(i, 0, -depth), a, d, pt(i + 1, 0, -depth)], m, col)
            self.face([b, pt(i, span, -depth), pt(i + 1, span, -depth), c], m, col)
