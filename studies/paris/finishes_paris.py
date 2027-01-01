"""Tileable quarry stone, openwork, a clock and botanical sprays. No input images."""

import io, random
from math import pi, sin, cos
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageDraw


def limestone():
    rng = np.random.default_rng(1853)

    def grain(s):
        a = gaussian_filter(rng.standard_normal((1024, 1024)), s, mode="wrap")
        return a / a.std()

    pores = grain(0.48)
    sediment = grain(4) + grain(14) * 0.55
    run = grain((32, 2))
    veins = grain((12, 51))
    a = (
        226
        + pores * 10
        + sediment * 6
        + veins * 4
        + grain(68) * 6
        + run * 4
        - np.maximum(0, -1.0 - run) * 19
    )
    a -= np.maximum(0, -pores - 1.6) * 34
    return Image.fromarray(
        np.clip(np.stack((a + 3, a, a - 2 + sediment * 2), 2), 5, 255).astype("uint8")
    )


def iron():
    im = Image.new("RGBA", (512, 1024), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)

    def line(pts, w=16):
        d.line(pts, fill="white", width=w, joint="curve")

    for x in (0, 256, 512):
        line([(x, 0), (x, 1024)], 28)
    for y in (12, 93, 920, 1012):
        line([(0, y), (512, y)], 18)
    for flip in (1, -1):
        for sign in (1, -1):
            cx = 256 + sign * 124
            cy = 512 - flip * 264

            def coil(t):
                a = pi * 1.99 * t
                r = 119 - 96 * t
                return (cx + sign * r * cos(a), cy - flip * r * sin(a))

            line(
                [(256, 512), (cx, 512 - flip * 130), (cx + sign * 102, cy + flip * 56)]
                + [coil(i / 36) for i in range(37)],
                22,
            )
            line([(256, 512), (cx, 512 - flip * 112), (256 + sign * 242, 512)], 18)
            d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill="white")
    for y in (55, 970, 512):
        d.ellipse((218, y - 42, 294, y + 42), fill="white")
    return im


def clock():
    im = Image.new("RGBA", (512, 512), (59, 42, 35, 0))
    d = ImageDraw.Draw(im)
    for k, c in ((0, "#36291f"), (12, "#bd935e"), (20, "#413437"), (32, "#fff6ea")):
        d.ellipse((k, k, 511 - k, 511 - k), fill=c)

    def pt(t, r):
        return 256 + sin(t) * r, 256 - cos(t) * r

    for i in range(60):
        t = 2 * pi * i / 60
        d.line(
            [pt(t, 207), pt(t, 158 if i % 5 == 0 else 193)],
            fill="#271e1d",
            width=13 if i % 5 == 0 else 5,
        )
        if i % 5 == 0:
            for k in [151, 199]:
                d.line([pt(t - 0.05, k), pt(t + 0.05, k)], fill="#34282d", width=7)
    for t, l in ((-1.08, 121), (2.63, 179)):
        d.line([pt(t, -33), pt(t, l)], fill="#191518", width=17)
    d.ellipse((237, 237, 275, 275), fill="#403132")
    return im


def spray():
    im = Image.new("RGBA", (512, 512), (122, 138, 54, 0))
    d = ImageDraw.Draw(im)
    rng = random.Random(391)

    def twig(x, y, t, l, level):
        u, v = x + sin(t) * l, y - cos(t) * l
        d.line([x, y, u, v], fill="#605039", width=level + 1)
        if level:
            for a in (-0.74, -0.1, 0.72):
                twig(u, v, t + a + rng.uniform(-0.34, 0.28), l * rng.uniform(0.55, 0.91), level - 1)
        if level < 2:
            for i in range(8):
                a = rng.uniform(-2.5, 2.5) + t
                xx = u + rng.gauss(0, 16)
                yy = v + rng.gauss(0, 16)
                size = rng.uniform(8, 24)
                c = rng.random()
                col = (int(84 + 158 * c), int(108 + 112 * c), int(38 + 70 * c), 255)
                d.polygon(
                    [
                        (xx + sin(a + ang) * size * r, yy - cos(a + ang) * size * r)
                        for ang, r in ((0, 1), (0.88, 0.56), (pi, 0.93), (-1.1, 0.47))
                    ],
                    fill=col,
                )

    twig(256, 507, 0.02, 116, 4)
    return im


def setup(b):
    def tex(im):
        out = io.BytesIO()
        im.save(out, format="PNG")
        return b.texture(out.getvalue())

    stone = tex(limestone())

    def mat(name, rgb, rough=0.78, metal=0, texture=None, mask=False):
        b.mat(name, rgb, rough, metal, masked=mask)
        m = b.j["materials"][-1]
        if texture is not None:
            m["pbrMetallicRoughness"]["baseColorTexture"] = texture
        if mask:
            m["alphaCutoff"] = 0.39

    mat("Limestone", (1, 0.794, 0.602), texture=stone)
    mat("Course", (1, 0.789, 0.595), texture=stone)
    mat("Glass", (1, 1, 1), 0.12)
    mat("Slate", (0.143, 0.132, 0.158), 0.58, texture=stone)
    mat("Zinc", (0.39, 0.37, 0.41), 0.49, 0.62, stone)
    mat("Tower", (0.29, 0.178, 0.118), 0.49, 0.43, stone)
    mat("Iron", (0.025, 0.021, 0.028), 0.44, 0.68)
    mat("Enamel", (0.86, 0.74, 0.62), 0.5)
    mat("Louver", (0.78, 0.689, 0.641), 0.58, texture=stone)
    mat("Leaf", (0.86, 0.78, 0.43), texture=tex(spray()), mask=True)
    mat("Bark", (0.108, 0.075, 0.036), texture=stone)
    mat("Asphalt", (0.19, 0.168, 0.148), texture=stone)
    mat("Freestone", (1, 0.818, 0.662), texture=stone)
    mat("Clock", (1, 0.996, 0.98), texture=tex(clock()), mask=True)
    mat("Rail", (0.017, 0.015, 0.023), 0.49, 0.65, tex(iron()), True)
    mat("Clay", (0.53, 0.201, 0.106), texture=stone)
