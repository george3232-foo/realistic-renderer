"""Canal Court: original architecture, fired tile, timber, metalwork and planting."""

from geometry import Build, pi, cos, sin, sqrt, np, OUT, chart
import random
from daylight import prepare
from garden import garden
from joinery import detail

r = random.Random(630)
b = Build(detailed=True)
box = b.box
b.mat("stone", [0.58, 0.52, 0.411], 0.82, finish="stone")
b.mat("ivory", [0.884, 0.815, 0.688], 0.71, finish="stone")
b.mat("stucco", [0.904, 0.80, 0.646], 0.89, finish="stucco")
b.mat("ochre", [0.718, 0.32, 0.159], 0.79, finish="stucco")
b.mat("clay", [0.54, 0.155, 0.071], 0.76, finish="stone")
b.mat("tile", [0.265, 0.242, 0.209], 0.70, finish="tile")
b.mat("bed", [0.135, 0.313, 0.292], 0.35, finish="bed")
b.mat("water", [0.04, 0.37, 0.36], 0.08)
b.mat("zellige", [0.96, 0.98, 1], 0.61, finish="mosaic")
b.mat("relief", [0.96, 0.883, 0.747], 0.79, finish="relief")
b.mat("oak", [0.27, 0.094, 0.033], 0.57, finish="wood")
b.mat("cedar", [0.53, 0.229, 0.079], 0.43, finish="wood")
b.mat("teal", [1, 1, 1], 0.601, finish="paint")
b.mat("brass", [0.95, 0.686, 0.28], 0.45, 0.955, finish="metal")
b.mat("bronze", [0.39, 0.19, 0.054], 0.53, 0.86, finish="metal")
b.mat("iron", [0.061, 0.065, 0.058], 0.53, 0.74, finish="metal")
b.mat("glass", [0.023, 0.034, 0.041], 0.082, 0.37)
b.mat("lamp", [0.98, 0.45, 0.106], 0.4, emission=[5, 2.11, 0.41])
b.mat("green", [1, 1, 0.93], 0.76, finish="canopy", masked=True)
b.mat("spray", [0.94, 1, 0.87], 0.72, finish="spray", masked=True)
b.mat("flower", [1, 1, 1], 0.76, finish="flower", masked=True)
b.mat("bark", [0.53, 0.59, 0.48], 0.81, finish="bark")
b.mat("leaf", [0.13, 0.239, 0.051], 0.55)
b.mat("stalk", [0.109, 0.174, 0.047], 0.77)
b.mat("glaze", [0.034, 0.208, 0.167], 0.24, finish="stone")
b.mat("fruit", [0.97, 0.225, 0.008], 0.52, finish="stucco")
b.mat("litter", [0.319, 0.159, 0.043], 0.69, finish="stone")


def collider(n, x, z, w, d):
    b.objects.append(dict(name=n, x=x, z=z, w=w, d=d))


def slab(xa, xb, za, zb):
    pts = [(xa, 0, zb), (xb, 0, zb), (xb, 0, za), (xa, 0, za)]
    b.face(pts, "tile", uv=[(x / 2.4, -z / 2.4) for x, y, z in pts], bake=True)


slab(-12, 12, -12, -3.0)
slab(-12, 12, 3, 8)
slab(-12, -3, -3, 3)
slab(3, 12, -3, 3)
box((0, -0.555, 0), (6, 0.01, 6), "bed", scale=1.8, faces=[2])
box((0, -0.075, 0), (6, 0.01, 6), "water", faces=[2])
# Solid lip with individual copings, two narrow chamfer bands and inlaid border.
for s in [-1, 1]:
    for axis in [0, 1]:

        def strip(t, y, q, w, h, d, m, **kw):
            box(
                (t, y, s * q) if axis == 0 else (s * q, y, t),
                (w, h, d) if axis == 0 else (d, h, w),
                m,
                **kw
            )

        strip(0, -0.255, 3.06, 6.24 if axis == 0 else 6, 0.58, 0.12, "bed", scale=1.5)
        for i in range(10):
            span = 0.624 if axis == 0 else 0.60
            strip(
                (i - 4.5) * span,
                0.048,
                3.06,
                span - 0.003,
                0.054,
                0.12,
                "ivory",
                color=r.uniform(0.78, 1),
            )
            strip((i - 4.5) * span, 0.076, 3.06, span - 0.006, 0.004, 0.114, "ivory")
        strip(0, 0.001, 3.225, 6.6 if axis == 0 else 6.24, 0.002, 0.19, "zellige", scale=0.807)
        strip(0, 0.001, 3.34, 6.7 if axis == 0 else 6.66, 0.002, 0.019, "brass")
collider("rim", 0, 0, 6.24, 6.24)
# Portal, rear room, soffit and columns. Front wall thickens toward the viewer to clear the hinge.
for x in [-6.5, 6.5]:
    box((x, 2.65, -7.82), (11, 5.3, 0.36), "stucco", scale=2.83, bake=True, faces=[0, 1, 2, 4, 5])
    collider("wall", x, -7.82, 11, 0.36)
box((0, 3.85, -7.82), (2, 2.9, 0.36), "stucco", bake=True, faces=[3, 4, 5])
box((0, 2.65, -12.12), (24, 5.3, 0.24), "ochre", bake=True, faces=[4])
box((0, 3.75, -6.25), (16, 0.3, 3.5), "ivory", bake=True)
box((0, 5.31, -7.82), (24.18, 0.15, 0.54), "ivory")
box((0, 5.14, -7.619), (24, 0.14, 0.058), "zellige", scale=1.4)
box((0, 3.93, -6.19), (16.16, 0.115, 3.68), "clay")
box((0, 3.745, -4.476), (16, 0.138, 0.056), "zellige", scale=1.35)
for x in np.arange(-7.75, 8, 0.50):
    box((x, 3.512, -6.15), (0.112, 0.175, 3.55), "oak")
    box((x, 3.552, -4.345), (0.153, 0.087, 0.16), "oak")
cols = [-7, -4.4, -1.8, 1.8, 4.4, 7]
for x in cols:
    box((x, 1.8, -4.8), (0.4, 3.6, 0.4), "ivory", scale=1.82, bake=True, faces=[0, 1, 4, 5])
    collider("column", x, -4.8, 0.52, 0.52)
    for y, w, h, m in [
        (0.062, 0.52, 0.124, "stone"),
        (0.151, 0.463, 0.054, "ivory"),
        (0.207, 0.421, 0.06, "stone"),
        (0.304, 0.405, 0.12, "zellige"),
        (2.86, 0.418, 0.055, "brass"),
        (2.935, 0.44, 0.085, "stone"),
        (3.025, 0.486, 0.105, "ivory"),
        (3.16, 0.54, 0.166, "stone"),
    ]:
        box((x, y, -4.8), (w, h, w), m, scale=1.22)


# Each arch has an actual intrados and two faces. Individual voussoirs catch sunlight at the reveal.
def arch(mid, z, span, y, rise, depth, axis=0, sgn=1):
    def p(x, h, d):
        return (mid + x, h, z + d * sgn) if axis == 0 else (z + d * sgn, h, mid - x)

    def face(pts, mat, val=1):
        b.face(
            [p(*q) for q in (pts if sgn == 1 else pts[::-1])],
            mat,
            scale=0.41 if mat == "relief" else 1.31,
            color=val,
        )

    R = span / 2
    for k in range(20):
        a = pi * k / 20
        d = pi * (k + 1) / 20
        u = cos(a) * R
        v = cos(d) * R
        h = y + sin(a) * rise
        g = y + sin(d) * rise
        f = depth / 2
        face([(u, h, -f), (u, h, f), (v, g, f), (v, g, -f)], "relief", 0.91)
        face([(u, h, f), (u, y + rise + 0.19, f), (v, y + rise + 0.19, f), (v, g, f)], "stucco")
        face(
            [(v, g, -f), (v, y + rise + 0.19, -f), (u, y + rise + 0.19, -f), (u, h, -f)], "stucco", 0.8
        )
        a += 0.002
        d -= 0.002

        def vous(t, l):
            return (cos(t) * (R + l), y + sin(t) * (rise + l), f + 0.015)

        face([vous(a, 0), vous(a, 0.126), vous(d, 0.126), vous(d, 0)], "relief", r.uniform(0.82, 1))
        # Proud ogee bands over an open reveal and a deeply set arch soffit.
        for (l0, h0), (l1, h1) in zip(
            [
                (-0.021, 0),
                (-0.014, 0.057),
                (0.003, 0.064),
                (0.017, 0.033),
                (0.111, 0.032),
                (0.138, 0.065),
                (0.161, 0.065),
            ],
            [
                (-0.014, 0.057),
                (0.003, 0.064),
                (0.017, 0.033),
                (0.022, 0.015),
                (0.138, 0.065),
                (0.161, 0.065),
                (0.17, 0),
            ],
        ):

            def rib(t, l, h):
                return (cos(t) * (R + l), y + sin(t) * (rise + l), f + h)

            face([rib(a, l0, h0), rib(a, l1, h1), rib(d, l1, h1), rib(d, l0, h0)], "ivory", 0.93)
        if k % 2 == 0:
            face(
                [
                    rib(a, 0.019, 0.018),
                    rib(a, 0.105, 0.018),
                    rib(d, 0.105, 0.018),
                    rib(d, 0.019, 0.018),
                ],
                "relief",
                0.97,
            )


for left, right in zip(cols, cols[1:]):
    arch((left + right) / 2, -4.8, right - left - 0.37, 2.42, 0.849, 0.36)
# Gallery on the east and west. South wall steps down into a garden parapet.
for side in (-1, 1):
    x = side * 11.94
    box((x, 2, -2), (0.20, 4, 20), "ochre", bake=True, faces=[1 if side > 0 else 0])
    collider("boundary", x, -2, 0.2, 20)
    box((side * 10.46, 3.48, 0.25), (3.18, 0.28, 15.5), "stucco", bake=True, faces=[0, 1, 3])
    box((side * 10.46, 3.67, 0.25), (3.32, 0.12, 15.5), "clay")
    for z in np.arange(-7.4, 8, 2.5):
        box((side * 9, 1.67, z), (0.34, 3.34, 0.34), "stone", bake=True, faces=[0, 1, 4, 5])
        collider("arcade", side * 9, z, 0.46, 0.46)
        for y, w in [(0.13, 0.46), (2.34, 0.39)]:
            box((side * 9, y, z), (w, 0.21, w), "ivory")
        if z < 7:
            arch(z + 1.25, side * 9, 2.18, 2.32, 0.84, 0.3, 1, -side)
    for z in [-6.1, -3.6, -1.1, 1.4, 3.9, 6.4]:
        box((side * 11.815, 1.71, z), (0.09, 2.12, 1.52), "ivory")
        box((side * 11.761, 1.71, z), (0.03, 1.88, 1.34), "glass")
        for q in np.linspace(-0.6, 0.6, 6):
            box((side * 11.735, 1.71, z + q), (0.04, 1.85, 0.042), "teal")
        for j in range(4):
            box((side * 11.731, 1.01 + j * 0.45, z), (0.036, 0.05, 1.36), "teal")
        box((side * 11.726, 0.674, z), (0.24, 0.08, 1.61), "ivory")
    for x in [2.1, 3.3, 4.5, 5.7, 6.9, 8.1]:
        box((side * x, 1.49, -7.613), (0.93, 1.81, 0.074), "stone")
        box((side * x, 1.52, -7.56), (0.75, 1.58, 0.053), "teal")
        for i in range(10):
            box((side * x, 0.86 + i * 0.143, -7.524), (0.72, 0.031, 0.035), "oak")
        box((side * x, 0.56, -7.51), (1, 0.11, 0.28), "ivory")
    box((side * 4.12, 0.33, -7.637), (5.46, 0.61, 0.069), "zellige", scale=1.6)
box((0, 0.49, 8.02), (24, 0.98, 0.16), "stucco", bake=True, faces=[5])
box((0, 1.032, 8.02), (24, 0.105, 0.25), "ivory")
box((0, 0.785, 7.926), (24, 0.16, 0.03), "zellige", scale=1.65)
# An upper level and a loggia frame the silhouette.
for x, z, w, top, m in [
    (-6.45, -10, 6.1, 7.35, "ochre"),
    (6.8, -10.8, 5.35, 6.85, "stucco"),
    (-10.7, 3.8, 2.25, 5.7, "stucco"),
    (10.5, 5, 2.6, 6.1, "ochre"),
]:
    box((x, (top + 3.85) / 2, z), (w, top - 3.85, 2.05), m, bake=True, faces=[0, 1, 4, 5])
    box((x, top, z), (w + 0.26, 0.16, 2.27), "ivory")
    box((x, top + 0.155, z), (w + 0.35, 0.14, 2.36), "clay")
    for a in np.arange(x - w / 2 + 0.68, x + w / 2 - 0.33, 1.32):
        box((a, top - 1, z + 1.044), (0.765, 1.18, 0.08), "ivory")
        box((a, top - 1, z + 1.097), (0.61, 0.986, 0.04), "glass")
        box((a, top - 1, z + 1.125), (0.045, 1, 0.04), "oak")
        box((a, top - 1, z + 1.122), (0.62, 0.042, 0.047), "oak")
for x in [-1, 1]:
    box((x * 1.096, 1.26, -7.615), (0.192, 2.52, 0.126), "ivory")
    box((x * 1.195, 1.29, -7.61), (0.047, 2.58, 0.15), "brass")
    box((x * 1.34, 1.35, -7.59), (0.2, 2.7, 0.114), "zellige", scale=1.54)
    for y in [0.16, 2.31]:
        box((x * 1.16, y, -7.535), (0.32, 0.147, 0.164), "stone")
    box((x * 1.51, 1.94, -7.49), (0.054, 0.458, 0.29), "iron")
    box((x * 1.51, 1.934, -7.275), (0.163, 0.326, 0.157), "lamp")
    for y in [1.73, 2.135]:
        box((x * 1.51, y, -7.28), (0.238, 0.093, 0.22), "brass")
    for q in [-0.085, 0.085]:
        box((x * 1.51 + q, 1.946, -7.19), (0.018, 0.38, 0.018), "brass")
box((0, 2.505, -7.585), (2.29, 0.21, 0.166), "ivory")
box((0, 2.718, -7.606), (2.92, 0.22, 0.111), "zellige", scale=1.76)
box((0, 2.909, -7.535), (3.1, 0.172, 0.264), "ivory")
box((0, 1.54, -11.982), (1, 1, 0.036), "ivory", bake=True, faces=[4])
box((0, 1.49, -11.95), (0.82, 0.81, 0.042), "zellige", scale=1.03)
# All projecting hardware faces the courtyard and stays away from the far jamb.
box((0, 1.2, -7.975), (1.98, 2.38, 0.05), "teal", "door", scale=1.80)
for x in [-0.865, -0.017, 0.865]:
    box((x, 1.2, -7.922), (0.069, 2.345, 0.059), "oak", "door")
for y in [0.126, 1.2, 2.266]:
    box((0, y, -7.887), (1.891, 0.085, 0.019), "brass", "door")
for x in [-0.443, 0.443]:
    for y in [0.66, 1.739]:
        box((x, y, -7.934), (0.702, 0.819, 0.044), "oak", "door")
        box((x, y, -7.902), (0.621, 0.742, 0.032), "teal", "door")
        b.ball((x, y, -7.884), 0.042, "brass", "door", 8)
for k in range(5):
    for x in [-0.862, 0.862]:
        b.ball((x, 0.352 + k * 0.427, -7.884), 0.018, "brass", "door", 6)
box((0.71, 1.082, -7.878), (0.09, 0.266, 0.039), "iron", "door")
b.ball((0.71, 1.113, -7.821), 0.055, "brass", "door", 12)
for y in [0.38, 1.99]:
    box((-0.952, y, -7.932), (0.068, 0.217, 0.064), "brass", "door")
# Forty-eight repeated brass/iron parapet sections.
box((0, 0, 0), (0.487, 0.039, 0.049), "brass", "rail")
for dx in [-0.221, 0, 0.221]:
    box((dx, -0.263, 0), (0.021, 0.49, 0.023), "iron", "rail")
for k in range(24):
    b.instance("rail", (-5.75 + 0.5 * k, 1.57, 7.98))
    b.instance("rail", (-5.75 + 0.5 * k, 4.481, -4.74))
# Turned pots with a curved foot and rim, dense clumps of agave leaves and bougainvillea.
b.lathe(
    [
        (0.189, 0),
        (0.193, 0.05),
        (0.17, 0.077),
        (0.255, 0.262),
        (0.289, 0.409),
        (0.281, 0.464),
        (0.321, 0.477),
        (0.317, 0.535),
        (0.27, 0.541),
        (0.266, 0.482),
        (0.004, 0.471),
    ],
    "clay",
    "pot",
    32,
)
b.lathe([(0.285, 0.357), (0.292, 0.39)], "zellige", "pot", 32)
for i in range(32):
    a = r.random() * pi * 2
    d = np.array([cos(a), 0, sin(a)])
    v = np.array([-sin(a), 0, cos(a)]) * 0.041
    origin = np.array([0, 0.473, 0]) + d * 0.082
    end = origin + d * r.uniform(0.112, 0.385) + [0, r.uniform(0.27, 0.793), 0]
    mid = origin * 0.43 + end * 0.57 + [0, 0.1, 0]
    b.face([origin, mid + v, end, mid - v], "leaf", "pot", color=r.uniform(0.55, 1))
for s in [-1, 1]:
    for i, (x, z) in enumerate(
        [
            (7.3, -6.78),
            (5.6, -6.91),
            (3.28, -6.86),
            (2, -6.92),
            (7.46, -3.21),
            (7.36, -1.6),
            (7.46, 0.25),
            (7.38, 2.3),
            (7.42, 4.6),
            (6.7, 6.64),
            (4.68, 6.75),
            (2.48, 6.72),
        ]
    ):
        sc = r.uniform(0.91, 1.32)
        b.instance("pot", (s * x, 0, z), r.random() * pi, (sc, sc, sc))
        collider("pot", s * x, z, 0.66 * sc, 0.66 * sc)
        if i % 3 != 2:
            b.instance("bloom", (s * x, 0, z), r.random() * pi, (sc, sc, sc))
garden(b)
# The garden continues below the parapet. A stepped skyline prevents an under-canopy horizon leak.
box((0, -0.395, 19), (70, 0.6, 22), "leaf")
for k in range(25):
    x = (k - 12) * 2.65
    top = 1.82 + r.random() * 1.51
    z = 16 + r.uniform(1, 5)
    box((x, top * 0.5 - 0.1, z), (2.7, top + 0.2, 4), r.choice(["stucco", "stone", "ochre"]))
    box((x, top + 0.09, z), (2.78, 0.18, 4.2), "clay")
    for dx in [-0.71, 0, 0.71]:
        box((x + dx, top - 0.77, z - 2.042), (0.43, 0.88, 0.14), "teal")
# Recessed, glazed panels and coping on the room behind the entrance.
for s in [-1, 1]:
    for x in [1.36, 2.93, 4.5, 6.07, 7.64]:
        box((s * x, 1.48, -11.91), (1.02, 2.11, 0.195), "ivory")
        box((s * x, 1.49, -11.784), (0.82, 1.89, 0.09), "teal")
        for y in np.arange(0.65, 2.38, 0.175):
            box((s * x, y, -11.717), (0.776, 0.035, 0.055), "oak")
    box((s * 4.7, 0.22, -11.855), (9.32, 0.44, 0.314), "zellige", scale=1.55)
    collider("sill", s * 4.7, -11.86, 9.32, 0.31)
# Shallow relief on the walk-up side of the door.
for x in [-0.443, 0.443]:
    for y in [0.66, 1.739]:
        for d in [-1, 1]:
            box((x + d * 0.31, y, -7.877), (0.016, 0.753, 0.036), "brass", "door")
            box((x, y + d * 0.37, -7.874), (0.607, 0.018, 0.03), "brass", "door")
            for e in [-1, 1]:
                b.ball((x + d * 0.239, y + e * 0.29, -7.883), 0.015, "brass", "door", 6)
detail(b)
prepare(OUT)
b.export("canal-court")
