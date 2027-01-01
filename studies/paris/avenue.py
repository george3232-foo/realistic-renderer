"""Thin autumn street trees with layered alpha-tested leafy shoots."""

import random
from math import pi, cos, sin
from kit import Part, add


def tree(p, seed, size, dense):
    r = random.Random(seed)

    def limb(v, angle, l, radius, level, tilt):
        a = angle + r.uniform(-0.31, 0.31)
        h = (sin(tilt) * cos(a) * l, cos(tilt) * l, sin(tilt) * sin(a) * l)
        q = add(v, h)
        p.rod(v, q, radius, "Bark", r.uniform(0.4, 0.96), 5 if level > 2 else 3, radius * 0.662)
        if level:
            for i in range(3 if level in (4, 2) else 2):
                limb(
                    q,
                    a + i * 2.45 + r.uniform(-0.81, 0.72),
                    l * r.uniform(0.56, 0.89),
                    radius * 0.735,
                    level - 1,
                    tilt * 0.45 + r.uniform(0.13, 1.12),
                )
        if level < 2 and r.random() < dense:
            for k in range(2):
                s = r.uniform(0.22, 0.77) * size
                col = r.uniform(0.34, 0.96)
                g = p.at(*q, pi * k / 3 + r.random())
                g.front(0, s * 0.37, 0, s * 1.2, s, "Leaf", (col * r.uniform(0.52, 1), col, 0.37))

    p.rod((0, 0, 0), (0.034, 2.96 * size, -0.093), 0.107 * size, "Bark", 0.66, 10, 0.124 * size)
    p.base("tree", 0, 0, 0, 0.107 * size, 0.107 * size)
    for i in range(6):
        limb(
            (0.034, 2.96 * size, -0.093),
            i * 2.39,
            size * r.uniform(1.55, 2.18),
            0.085,
            4,
            r.uniform(0.1, 0.78),
        )


def model(b):
    for i, (x, z, size, dense) in enumerate(
        [
            (5.18, 156, 1.943, 0.64),
            (13.21, 162, 1.738, 0.119),
            (17.05, 161, 1.383, 0.073),
            (8.247, 170, 1.625, 0.143),
        ]
    ):
        p = Part(b, "Tilleul " + str(i), (x, 0, -z))
        tree(p, 371 + i, size, dense)
        p.box(0, -0.006, 0, 1.17, 0.012, 1.17, "Iron", 0.93)
