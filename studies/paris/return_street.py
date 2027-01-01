"""Low-detail return elevations, traffic furniture and pavement. No external data."""

from math import pi, sin, cos
import random
from kit import Part
from detail import L, I, E, balcony, baluster, pipe, pediment, string, flowerbox
from facades import roof


def return_row(b):
    r = random.Random(1900)
    for i in range(4):
        h = (19.83, 21.36, 20.77, 22.27)[i]
        p = Part(b, "Passage " + str(i), (-43.5 + i * 21, 0, 48 + (i % 2) * 0.39), pi)
        p.box(0, h / 2, -5, 21, h, 10, "Course", r.uniform(0.61, 0.96))
        for f in range(6):
            v = h / 6
            low = f * v + 0.24
            for j in range(7):
                x = j * 3 - 9
                p.front(
                    x,
                    low + 0.35 * v,
                    0.013,
                    1.45,
                    0.7 * v,
                    "Glass",
                    r.choice([0.016, 0.026, 0.077, 0.33]),
                )
                for sign in (-1, 1):
                    p.box(
                        x + sign * 0.816,
                        low + 0.354 * v,
                        0.088,
                        0.164,
                        0.766 * v,
                        0.23,
                        L,
                        0.91,
                        "frl",
                    )
                p.box(x, low + 0.35 * v, 0.041, 0.061, 0.7 * v, 0.119, E, 0.88, "frl")
                p.box(x, low - 0.033, 0.129, 1.836, 0.135, 0.365, L, 0.863)
                if f in (1, 3, 4):
                    baluster(p, x, low + 0.037, 0.188, 1.51, 0.811)
                if f == 4 and j % 3 == 0:
                    pediment(p, x, low + 0.74 * v, 0.153, 1.78, 0.344)
            if f == 2 or f == 5:
                balcony(p, 0, low + 0.013, 20.864, 0, 0.857, 0.935, False, False, 7)
            elif f:
                string(p, 0, low - 0.13, 0, 21, 0.217, 0.221)
        pipe(p, 10.338, h)
        string(p, 0, h - 0.133, 0, 21, 0.373, 0.377)
        roof(p, 21, h, 2.88, 5, "plain", r)
    p = Part(b, "Crossing")
    p.box(-9, -0.06, 47.41, 83, 0.12, 4.05, "Limestone", 0.51)
    for i in range(15):
        p.box(-18 + 0.9 * i, -0.117, 34.7, 0.438, 0.006, 3.1, E, 0.81)
    for i in range(12):
        g = p.at(-31 + i * 3.51, 0, 45.79)
        g.rod((0, 0, 0), (0, 0.823, 0), 0.084, I, 0.81, 8, 0.061, True)
        g.rod((0, 0.81, 0), (0, 0.925, 0), 0.102, E, 0.89, 8, 0.07, True)
    for x, d in [(-23.1, 36), (-21.4, 37), (-0.63, 38), (-0.62, 35)]:
        p.box(x, 9.065, d, 1.69, 18.37, 18.54, "Course", 0.65)


def furniture(b):
    # Pairs of enamel street signs at the end of the sightline.
    for i, (x, d, y) in enumerate(
        [
            (15.52, 156.3, 5.24),
            (1.707, 135, 2.697),
            (-3.384, 81, 3.15),
            (-1.157, 98, 3.068),
            (-0.24, 134.6, 3.61),
        ]
    ):
        p = Part(b, "Sign " + str(i), (x, 0, -d), (0.16, -0.28, 2.82, -2.36, 2.89)[i])
        p.rod((0, 0, 0), (0, y, 0), 0.049, "Zinc", 0.38, 8, 0.037, True)
        for r, z, m, c in [
            (0.394, 0, "Zinc", 0.73),
            (0.364, 0.052, "Clay", 0.651),
            (0.286, 0.066, "Iron", (0.39, 0.46, 0.99)),
        ]:
            p.rod((0, y, z), (0, y, z + 0.031), r, m, c, 16, r, True)
        p.box(0, y, 0.101, 0.094, 0.609, 0.031, "Clay", 0.63)
        p.box(0, y - 0.569, 0.063, 0.715, 0.237, 0.094, E, 0.84)
        p.box(0, y - 0.569, 0.128, 0.435, 0.058, 0.038, I, 0.73)
        p.base("sign", 0, 0, 0, 0.053, 0.053)
    # Dressed shop fronts at pavement level. A dark cornice, transom, door leaf
    # and a band of low warm glass keep the eye-level approach legible.
    p = Part(b, "Boutiques", (12.3, 0, -173.43), 0.018)
    for j in range(-3, 5):
        q = p.at(j * 2.82, 0, 0)
        q.box(0, 1.67, 0, 2.822, 3.349, 0.475, "Bark", 0.57)
        q.front(
            0,
            1.498,
            0.248,
            2.464,
            2.79,
            "Glass",
            ((0.93, 0.64, 0.157) if j % 3 == 0 else (0.159, 0.114, 0.061)),
        )
        for u in (-1.21, -0.44, 0.44, 1.21):
            q.box(u, 1.49, 0.313, 0.068, 2.855, 0.134, "Iron", 0.86)
        q.box(0, 2.419, 0.284, 2.503, 0.092, 0.124, "Iron", 0.83)
        q.box(0, 0.205, 0.268, 2.66, 0.366, 0.113, "Bark", 0.93)
        q.box(0, 3.228, 0.229, 2.822, 0.46, 0.244, "Bark", 0.71)
        q.box(0, 3.471, 0.266, 2.822, 0.121, 0.48, "Iron", 0.74)
