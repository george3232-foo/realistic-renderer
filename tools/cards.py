"""Analytic material, projection and shadow receivers. Values are sampled by tests/images.py."""

from geometry import Build, np
from finishes import png

b = Build()
for i, v in enumerate([0, 0.18, 0.5, 1, 2]):
    b.mat(f"step{i}", [min(1, v)] * 3, emission=[max(0, v - 1)] * 3)
    b.box((i - 2, 1, 0), (0.96, 0.8, 0.04), f"step{i}")
a = np.ones((16, 256, 4))
a[:, :, 3] = np.arange(256) / 255
alpha = b.texture(png(a))
for i, cut in enumerate([0.25, 0.5, 0.75]):
    m = "mask" + str(i)
    b.mat(m, [1, 1, 1])
    data = b.j["materials"][-1]
    data["pbrMetallicRoughness"]["baseColorTexture"] = alpha
    data["alphaMode"] = "MASK"
    if i != 1:
        data["alphaCutoff"] = cut
    b.box((-1.6 + 1.6 * i, 0, 0), (1.4, 0.7, 0.04), m, scale=1.4)
# Geometrically mirrored tangent frames with opposite red channels should coincide.
for i, sign in enumerate([1, -1]):
    m = f"seam{i}"
    b.mat(m, [1, 1, 1])
    normal = np.tile([0.5 + sign * 0.30, 0.75, 0.81], (4, 4, 1))
    b.j["materials"][-1]["normalTexture"] = b.texture(png(normal))
    x = i * 1.3 - 1.26
    b.face(
        [(x, -1.36, 0), (x + 1.21, -1.36, 0), (x + 1.21, -0.58, 0), (x, -0.58, 0)],
        m,
        uv=[(i, 0), (1 - i, 0), (1 - i, 1), (i, 1)],
    )
b.export("cards")
b = Build()
b.mat("matte", [0.65, 0.65, 0.65])
b.box((0, -0.05, 0), (5, 0.1, 5), "matte")
b.box((0, 0.5, 0), (0.058, 1, 0.058), "matte")
# Thin blocker divided by an air gap, and a tilted receiving patch.
for x in [-1.63, -0.91]:
    b.box((x, 0.21, 0.87), (0.48, 0.42, 0.027), "matte")
b.face([(0.84, 0.004, 0.25), (1.5, 0.31, 0.25), (1.5, 0.31, -0.63), (0.84, 0.004, -0.63)], "matte")
b.export("pole")
