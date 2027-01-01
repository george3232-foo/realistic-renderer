"""Wharf, stairs, bonded stores, church towers and bridge works."""

from kit import *

brick = [
    hexcol(s)
    for s in "92513c 754839 98503a 655047 5e443a 873d28 68473a 895448 b69472 cfb78d 9a7560".split()
]


def sash(g, x, y, z, w, h, s=1):
    g.face(
        [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y + h, z), (x - w / 2, y + h, z)],
        "Pane",
        tone(BLUE, R.uniform(0.11, 0.6)),
        [(0, 0), (1, 0), (1, 1), (0, 1)],
        flip=s < 0,
    )


def house(j):
    g = G("Warehouse" + str(j))
    bays = 3 + j % 3
    floors = 3 + j % 4
    w = bays * 2.58
    h = floors * 3.21 + 0.64
    d = 11.8
    c = brick[j % len(brick)]
    mat = "Stucco" if j % 11 >= 8 else "Brick"
    lintel = LIME if j % 3 else tone(c, 1.4)
    g.box(0, h / 2, 0, w, h, d, mat, c)
    for dy, th, pr in [
        (h, 0.32, 0.41),
        (h - 0.31, 0.12, 0.22),
        (0.31, 0.62, 0.1),
        (3.23, 0.147, 0.14),
    ]:
        g.box(0, dy, 0, w + 0.056, th, d + pr, "Coping", lintel)
    ridge = h + 2.74
    for side in (-1, 1):
        x = side * w * 0.5
        z = side * 6.04
        g.face([(x, h, -5.91), (x, ridge, 0), (x, h, 5.91)], mat, c, flip=side < 0)
        g.face(
            [
                (-w * 0.5, h + 0.14, z),
                (w * 0.5, h + 0.14, z),
                (w * 0.5, ridge, 0),
                (-w * 0.5, ridge, 0),
            ],
            "Slate",
            tone(ROOF, R.uniform(0.7, 1.36)),
            flip=side < 0,
        )
        g.box(x - side * 0.42, h + 1.77, 0, 0.85, 3.54, 1.63, "Brick", tone(c, 0.72))
        g.box(x - side * 0.42, h + 3.51, 0, 1, 0.21, 1.77, "Stone", GREY)
        for k in range(-1, 2):
            g.post(x - side * 0.42, h + 3.6, k * 0.48, 0.144, R.uniform(0.53, 0.98), "Brick", c, 6)
        for f in range(floors):
            y = f * 3.21 + 0.76
            for i in range(bays):
                u = (i - (bays - 1) * 0.5) * 2.51
                if f == 0 and i == bays // 2:
                    g.box(u, 1.42, side * 5.97, 1.74, 2.84, 0.18, "Timber", DARK)
                    for a in (-1, 1):
                        g.box(
                            u + a * 0.423,
                            1.34,
                            side * 6.073,
                            0.754,
                            2.56,
                            0.053,
                            "Timber",
                            tone(OAK, 0.46),
                        )
                    g.box(u, 2.961, side * 6.0, 2.02, 0.29, 0.43, "Stone", LIME)
                else:
                    sash(g, u, y, side * 5.946, 1.34, 1.96, side)
                    if side > 0:
                        g.box(u, y - 0.057, 5.996, 1.56, 0.122, 0.272, "Stone", lintel)
                        g.box(u, y + 2.054, 5.937, 1.55, 0.19, 0.096, "Stone", lintel)
        for f in range(floors):
            for k in (-1, 1):
                z = k * 3.12
                g.face(
                    [
                        (x + side * 0.045, f * 3.21 + 0.74, z - 0.57),
                        (x + side * 0.045, f * 3.21 + 0.74, z + 0.57),
                        (x + side * 0.045, f * 3.21 + 2.61, z + 0.57),
                        (x + side * 0.045, f * 3.21 + 2.61, z - 0.57),
                    ],
                    "Pane",
                    tone(BLUE, 0.3),
                    [(0, 0), (1, 0), (1, 1), (0, 1)],
                    flip=side > 0,
                )
    if j % 2:
        g.beam((0, h - 0.17, 5.91), (0, h - 0.17, 8.13), 0.154, "Timber", DARK)
        g.beam((0, h - 1.12, 5.96), (0, h - 0.17, 7.6), 0.109, "Timber", OAK)
        g.post(0, h - 4.12, 8.03, 0.024, 3.92, "Iron", FE, 4)
    return g, w


def bank():
    stores = [house(i) for i in range(15)]
    for side in [-1, 1]:
        g = G("Bank" + str(side))
        g.box(222 * side, 1.04, -159, 195, 5.92, 917, "Basalt", GREY)
        g.box(125.151 * side, 3.866, -159, 1.68, 0.268, 917, "Coping", LIME)
        for z in range(-385, 217, 3):
            g.post(side * 124.21, -0.63, z, 0.203, R.uniform(4.86, 5.61), "Timber", DARK, 7)
            g.box(side * 124.61, 1.29, z, 0.814, 3.37, 0.544, "Basalt", WET)
        for z in (-212, -163, -115, -87, -47, 29, 90, 142):
            if side == 1 and z == -87:
                continue
            for k in range(24):
                g.box(
                    side * (124.36 - k * 0.345),
                    3.883 - k * 0.175,
                    z,
                    0.363,
                    0.234,
                    3.79,
                    "Stone",
                    GREY,
                )
            for dz in [-2, 2]:
                for k in range(4):
                    g.post(
                        side * (124.1 - k * 2.56),
                        -0.72,
                        z + dz,
                        0.143,
                        5.57 - k * 1.19,
                        "Timber",
                        DARK,
                        6,
                    )
        g.box(side * 183, 9.44, 0, 113, 11.12, 18.2, "Ashlar", GREY)
        g.box(side * 183, 15.38, 0, 113, 0.76, 17.4, "Coping", LIME)
        G("old.Ramp" + str(side)).box(side * 184.5, 7.703, 54, 120, 7.406, 13.35, "Ochre", AGE)
        for layer, dist in enumerate([135.3, 154.2, 177, 202, 232, 273]):
            z = -555.0 if layer == 0 else -240.0
            while z < 237:
                unit, w = R.choice(stores)
                gap = R.uniform(0.14, 0.98) if R.random() < 0.82 else R.uniform(2.8, 6.8)
                cz = z + w * 0.5
                z += w + gap
                if abs(cz) < 10 + w / 2 or abs(cz - 54) < 7.3 + w / 2:
                    continue
                if side == 1 and layer == 0 and -92 - w / 2 < cz < -45 + w / 2:
                    continue
                if side == 1 and layer == 1 and -84 < cz < -61:
                    continue
                unit.place(
                    (side * (dist + R.uniform(-1.68, 1.12)), 4, cz),
                    -90 * side,
                    (1, R.uniform(0.84, 1.18) + layer * 0.147, 1),
                )
    # Working dock piles, timber apron and hoist frames below the City.
    jet = G("old.Landing")
    base = 3.64
    # Mooring hardware, rope-barred bays, barrels and tall loading rig.
    for j in range(-110, -37, 3):
        if -87 < j < -49:
            continue
        jet.turn(
            125.05,
            j,
            [(0.24, 4), (0.196, 4.07), (0.174, 4.61), (0.285, 4.67), (0.274, 4.76)],
            "Iron",
            FE,
            9,
        )
        jet.beam((124.14, 1.3, j), (124.14, 3.7, j + 2.9), 0.147, "Timber", OAK)
    for j in range(36):
        x = R.uniform(125.7, 128.34)
        z = R.choice([-83, -50, -78, -56, -64, -71]) + R.uniform(-1.81, 1.74)
        jet.turn(
            x,
            z,
            [(0.341, 4), (0.401, 4.563), (0.337, 5.13)],
            "Timber",
            tone(PINE, R.uniform(0.62, 1.42)),
            10,
        )
        for dy in (4.16, 4.91):
            jet.post(x, dy, z, 0.382, 0.062, "Iron", DARK, 10)
    for h in [6.9, 9.81, 12.72]:
        for z in [-78, -70, -66]:
            jet.box(132, h - 0.41, z, 5.96, 0.82, 3.89, "Brick", brick[3])
    for z in (-75.5, -70, -60):
        jet.beam((120.04, 4.51, z), (118.25, 0.465, z + 4.2), 0.056, "Timber", DARK)
    jet.box(123.26, 3.45, -65, 6.23, 0.38, 25, "Timber", OAK)
    for j in range(-77, -52, 2):
        jet.post(120.16, -1.0, j, 0.198, 5.23, "Timber", DARK, 8)
        jet.beam((120.2, 0.25, j), (123.8, 3.27, j), 0.243, "Timber", OAK)
    for y in (0.81, 2.91):
        jet.box(120.0, y, -65, 0.244, 0.21, 25, "Timber", OAK)
    for x in [129, 132, 135]:
        for z in [-80, -76, -72, -68, -64]:
            jet.post(x, 4, z, 0.079, 12.1, "Timber", PINE, 6)
        for y in [6.9, 9.81, 12.72, 15.63]:
            jet.box(x, y, -72, 0.268, 0.16, 16.3, "Timber", PINE)
        for i in range(4):
            jet.beam((x, 4, -80 + i * 4), (x, 9.81, -76 + i * 4), 0.117, "Timber", OAK)
    for j in range(7):
        for k in range(j % 3 + 1):
            jet.box(
                122.63,
                3.93 + 0.58 * k,
                -73 + j * 2.03,
                2.56,
                0.58,
                1.85,
                "Granite",
                tone(CLEAN, R.uniform(0.74, 1.04)),
            )


def landmarks():
    # The Monument and riverside church lantern.
    g = G("Landmarks")
    x = 215
    z = -28
    for y, w, h in [(4, 11, 1.86), (5.86, 9.86, 9.71), (15.57, 10.63, 0.85)]:
        g.box(x, y + h / 2, z, w, h, w, "Granite", LIME)
    g.turn(
        x,
        z,
        [
            (3.69, 16.42),
            (3.52, 17.31),
            (3.01, 17.62),
            (2.38, 55.8),
            (3.29, 56.61),
            (3.38, 57.39),
            (1.43, 57.71),
            (1.43, 61.85),
            (2.05, 62.28),
            (0.91, 63.12),
        ],
        "Stone",
        WHITE,
        32,
    )
    for i in range(32):
        a = i * pi / 16
        g.beam(
            (x + 3.0 * cos(a), 17.63, z + 3.0 * sin(a)),
            (x + 2.38 * cos(a), 55.83, z + 2.38 * sin(a)),
            0.104,
            "Coping",
            LIME,
        )
        g.post(x + 3.196 * cos(a), 57.39, z + 3.196 * sin(a), 0.056, 1.75, "Iron", FE, 5)
        g.beam(
            (x + 3.196 * cos(a), 59.12, z + 3.196 * sin(a)),
            (x + 3.196 * cos(a + pi / 16), 59.12, z + 3.196 * sin(a + pi / 16)),
            0.108,
            "Iron",
            FE,
        )
        g.beam(
            (x + 0.81 * cos(a), 63, z + 0.81 * sin(a)),
            (x + 1.38 * cos(a), R.uniform(64.72, 66.93), z + 1.38 * sin(a)),
            0.403,
            "Copper",
            BRASS,
        )
    x = 194
    z = -83
    g.box(x, 18.5, z, 8.08, 29, 8.08, "Granite", LIME)
    for y in [25, 32.88, 34.07]:
        g.box(x, y, z, 9, 0.52, 9, "Stone", WHITE)
    for j in range(8):
        a = j * pi / 4
        g.post(x + 2.546 * cos(a), 34.33, z + 2.546 * sin(a), 0.43, 7.69, "Stone", LIME)
        g.post(x + 1.615 * cos(a), 42.6, z + 1.615 * sin(a), 0.25, 4.5, "Coping", GREY)
    g.turn(
        x,
        z,
        [(3.55, 42), (3.25, 42.9), (1.89, 43.3), (1.94, 47.17), (2.45, 47.7), (0.151, 55.82)],
        "Slate",
        ROOF,
        8,
    )
    g.post(x, 55.8, z, 0.065, 2.1, "Copper", BRASS)
    g.box(x, 57, z, 1.54, 0.13, 1.54, "Copper", BRASS)
    for k in (-1, 1):
        g.box(x - 4.084, 29.25, z + k * 0.996, 0.134, 4.92, 1.39, "Pane", FE)
    # Cathedral dome and galleries upriver.
    x = 216
    z = -268
    g.turn(
        x,
        z,
        [(17, 4), (17, 34), (19.5, 35), (16, 38), (15.7, 53), (17, 54), (14.5, 56)],
        "Granite",
        LIME,
        36,
    )
    g.turn(
        x,
        z,
        [(14.45 * cos(t), 56 + 17 * sin(t)) for t in np.linspace(0, 1.39, 19)],
        "Slate",
        (0.152, 0.18, 0.192),
        36,
    )
    g.turn(x, z, [(2.88, 72), (3, 78), (3.91, 78.41), (0.5, 82), (0.13, 86)], "Stone", LIME, 12)
    for j in range(34):
        g.post(
            x + 16.6 * cos(j * pi / 17),
            36,
            z + 16.6 * sin(j * pi / 17),
            0.74,
            18,
            "Stone",
            WHITE,
            7,
        )
    # Southwark tower, setbacks, belfry lancets and crocketed corner needles.
    for idx, (x, z) in enumerate([(-161, 17), (-202, -69), (-231, 81)]):
        h = [45, 33, 38][idx]
        g.box(x, (h + 4) / 2, z, 13, h - 4, 13, "Ashlar", tone(LIME, 0.69))
        for y in [h - 13, h - 2, h - 0.33]:
            g.box(x, y, z, 13.77, 0.666, 13.77, "Coping", GREY)
        for s in (-1, 1):
            for k in range(-2, 3):
                g.box(x + s * 6.523, h - 7.7, z + k * 1.69, 0.067, 7.212, 1.038, "Slate", FE)
                g.box(x + k * 1.69, h - 7.7, z + s * 6.523, 1.038, 7.212, 0.067, "Slate", FE)
            for j in range(-4, 5):
                g.box(x + s * 6.15, h + 0.57, z + j * 1.39, 0.64, 1.14, 0.799, "Stone", GREY)
                g.box(x + j * 1.39, h + 0.57, z + s * 6.15, 0.799, 1.14, 0.64, "Stone", GREY)
            for t in (-1, 1):
                g.turn(
                    x + 6 * s,
                    z + 6 * t,
                    [(1.16, 4), (1.16, h + 1), (0.83, h + 2.31), (0.037, h + 8.51)],
                    "Stone",
                    LIME,
                    8,
                )
    hall = G("new.FishHall")
    x = 133
    z = -68
    hall.box(x + 4.55, 14.85, z, 19.1, 21.7, 34.2, "Stucco", WHITE)
    for j in range(-3, 4):
        zz = z + j * 4.32
        hall.box(127.94, 6.71, zz, 0.223, 5.42, 2.97, "Pane", DARK)
        hall.box(127.69, 17.301, zz, 0.254, 13.91, 2.65, "Timber", DARK)
        for k in range(2):
            hall.box(127.518, 13.433 + k * 5.936, zz, 0.116, 4.89, 2.01, "Timber", BLUE)
    for j in range(8):
        zz = z + (j - 3.5) * 4.32
        hall.turn(
            125.78,
            zz,
            [
                (0.936, 10.23),
                (0.829, 10.81),
                (0.676, 11.06),
                (0.573, 23.77),
                (0.844, 24.34),
                (0.94, 24.61),
            ],
            "Stone",
            WHITE,
            16,
        )
        hall.box(125.78, 24.77, zz, 2.121, 0.32, 2.121, "Coping", WHITE)
    for y, w, h in [(9.84, 6.03, 0.78), (25.51, 6.06, 1.16), (26.31, 6.5, 0.44)]:
        hall.box(127.013, y, z, w, h, 35.4, "Coping", WHITE)
    hall.box(126.22, 6.89, z, 3.56, 5.78, 34.7, "Granite", LIME)
    for j in range(-3, 4):
        hall.box(124.4, 5.93, z + j * 4.32, 0.12, 3.86, 2.64, "Timber", DARK)
        zz = z + j * 4.32
        for n in range(-2, 3):
            hall.box(127.441, 16.71, zz + n * 0.47, 0.086, 12.51, 0.056, "Coping", GREY)
        for n in range(9):
            hall.box(127.45, 10.647 + n * 1.52, zz, 0.108, 0.067, 2.03, "Coping", GREY)
        hall.box(127.27, 16.07, zz, 0.439, 0.474, 2.43, "Coping", LIME)
        for n in range(15):
            a = n * pi / 15
            b = (n + 1) * pi / 15

            def arc(t, r):
                return (124.262, 7.86 + r * sin(t), zz + r * cos(t))

            hall.face(
                [arc(a, 1.346), arc(b, 1.346), arc(b, 1.571), arc(a, 1.571)],
                "Stone",
                WHITE,
                flip=True,
            )
            hall.face([(124.318, 7.86, zz), arc(a, 1.345), arc(b, 1.345)], "Timber", DARK)
        for side in (-1, 1):
            hall.box(124.383, 5.93, zz + side * 1.475, 0.339, 3.86, 0.253, "Stone", WHITE)
    hall.face([(124, 26.53, z - 17.6), (124, 26.53, z + 17.6), (124, 30.82, z)], "Stone", LIME)
    for s in [-1, 1]:
        hall.beam((123.821, 26.51, z + s * 17.6), (123.821, 30.9, z), 0.671, "Stone", WHITE)


def works():
    # Local positive Z points along the jib. Double cheeks, cross-bracing,
    # windlass, guy ropes, pulley and suspended ashlar.
    g = G("old.Derrick")
    hook = G("old.lift.Load")
    for s in (-1, 1):
        g.box(s * 0.92, 0.18, 0, 0.42, 0.36, 4.85, "Timber", OAK)
        g.beam((s * 1.02, 0.35, -1.92), (s * 0.262, 7.63, -0.31), 0.293, "Timber", PINE)
        g.beam((s * 0.957, 0.35, 1.47), (s * 0.262, 7.63, -0.31), 0.27, "Timber", OAK)
        g.beam((s * 0.35, 0.57, 0.72), (s * 0.185, 5.462, 7.07), 0.324, "Timber", PINE, 0.4)
        for a, b in [
            ((s * 0.241, 7.51, -0.26), (s * 0.164, 5.45, 7.01)),
            ((s * 0.21, 7.51, -0.31), (s * 0.96, 0.38, -2.23)),
            ((s * 0.14, 5.48, 7.09), (s * 0.15, -5.02, 7.09)),
        ]:
            g.beam(a, b, 0.044, "Iron", FE)
        g.beam((s * 1.01, 1.67, -1.66), (-s * 0.421, 6.21, -0.56), 0.091, "Timber", DARK)
    for y, z in [(0.55, 0.72), (7.54, -0.32), (5.39, 7.03), (1.53, -1.0), (3.61, -0.89)]:
        g.box(0, y, z, 2.22 if y < 4 else 1.04, 0.254, 0.395, "Timber", OAK)
    for j in range(12):
        g.box(
            0,
            0.489,
            -1.99 + j * 0.359,
            2.31,
            0.25,
            0.34,
            "Timber",
            tone(OAK, R.uniform(0.68, 1.26)),
        )
    # Iron bindings, sheaves, rope drum, crank and bolts.
    for idx in range(9):
        t = (idx + 1) / 10
        for side in (-1, 1):
            x = side * (0.35 - 0.165 * t)
            y = 0.57 + 4.892 * t
            z = 0.72 + 6.35 * t
            g.beam((x, y - 0.031, z - 0.04), (x, y + 0.031, z + 0.04), 0.348, "Iron", FE, 0.43)
            g.box(x + side * 0.18, y, z, 0.094, 0.108, 0.108, "Copper", BRASS)
    for k in range(18):
        a = k * pi / 9
        g.beam(
            (-0.97, 1.64 + 0.37 * cos(a), -0.96 + 0.37 * sin(a)),
            (0.97, 1.64 + 0.37 * cos(a), -0.96 + 0.37 * sin(a)),
            0.151,
            "Timber",
            tone(PINE, R.uniform(0.6, 1.2)),
        )
    for side in [-1, 1]:
        for k in range(18):

            def spin(a):
                return (side * 1.13, 1.64 + 0.68 * cos(a), -0.96 + 0.68 * sin(a))

            g.beam(spin(k * pi / 9), spin((k + 1) * pi / 9), 0.127, "Iron", FE)
            if k % 3 == 0:
                g.beam((side * 1.13, 1.64, -0.96), spin(k * pi / 9), 0.075, "Timber", PINE)
        g.beam((1.31 * side, 1.64, -0.96), (side * 0.96, 1.64, -0.96), 0.165, "Iron", FE)
        for k in range(7):
            t = 0.136 * k
            g.beam(
                (side * (0.957 - 0.695 * t), 0.35 + 7.28 * t, 1.47 - 1.78 * t),
                (side * (1.02 - 0.758 * t), 0.35 + 7.28 * t, -1.92 + 1.61 * t),
                0.086,
                "Timber",
                OAK,
            )
    g.beam((-0.466, 5.462, 7.07), (0.466, 5.462, 7.07), 0.36, "Iron", FE)
    g.beam((0, 1.75, -1.34), (0, 7.692, -0.41), 0.073, "Timber", PINE)
    hook.box(0, -7.82, 7.09, 2.28, 0.811, 1.15, "Granite", CLEAN)
    for s in [-1, 1]:
        hook.beam((s * 0.88, -7.42, 7.09), (0, -6.05, 7.09), 0.066, "Iron", DARK)
        hook.box(s * 0.88, -7.82, 7.09, 0.091, 0.848, 1.213, "Timber", DARK)
    hook.post(0, -6.14, 7.09, 0.182, 2.86, "Iron", FE)
    for x in (-77, -26.52, 4.16, 26.52, 76.2):
        g.place((x, 15.0, 5.98))
        hook.place((x, 15.0, 5.98))
    for z in (-76, -54):
        g.place((122, 3.64, z), -90, (0.414, 0.414, 0.414))
        hook.place((122, 3.64, z), -90, (0.414, 0.414, 0.414))
    deck = G("old.Builders")
    pier = G("old.Staging")
    for x in [-76.2, -26.52, 26.52, 76.2]:
        for a in [-2, 0, 2]:
            for b in [12.8, 15.2]:
                pier.post(x + a, -0.8, b, 0.213, 6.21, "Timber", DARK, 7)
            for s in (-1, 1):
                pier.beam(
                    (x + a, 0.65, 14 - 1.2 * s), (x + a, 5.08, 14 + 1.2 * s), 0.213, "Timber", OAK
                )
        for k in range(15):
            pier.box(
                x,
                5.52,
                12.34 + k * 0.248,
                5.32,
                0.24,
                0.24,
                "Timber",
                tone(OAK, R.uniform(0.63, 1.16)),
            )
    for j in range(-38, 39):
        if j % 5 == 0 or j % 7 == 0:
            continue
        if min(abs(3 * j - v) for v in [-77, -26.52, 4.16, 26.52, 76.2]) < 3.37:
            continue
        for k in range(R.randint(1, 3)):
            deck.box(
                j * 3,
                15.31 + k * 0.62,
                6.92,
                2.52,
                0.62,
                1.27,
                "Granite",
                tone(CLEAN, R.uniform(0.83, 1.11)),
            )
        if j % 3 == 0:
            for k in range(6):
                deck.box(
                    j * 3,
                    15.091 + 0.182 * k,
                    -5.87,
                    5.6,
                    0.182,
                    1.32,
                    "Timber",
                    tone(PINE, R.uniform(0.69, 1.17)),
                )
    for x in range(-111, 112, 7):
        for j in (-1, 1):
            deck.box(x, 15.054, j * 1.607, 6.968, 0.108, 0.163, "Iron", FE)
        for z in range(-1, 2):
            deck.box(x + z * 1.82, 15.024, 0, 0.245, 0.048, 3.79, "Timber", OAK)
    for j in range(-26, 27):
        deck.box(j * 4.46, 15.089, -7.89, 4.421, 0.178, 0.397, "Timber", OAK)
        deck.post(j * 4.46, 15, -7.89, 0.091, 1.09, "Timber", OAK, 6)
    deck.box(0, 15.9, -7.89, 235, 0.183, 0.158, "Timber", PINE)


def waterfront():
    bank()
    landmarks()
    works()
