"""River traffic, trades, animated parts and road furniture. All vessel roots face +X."""

from kit import *

IVORY = (0.77, 0.684, 0.533)
LEATHER = (0.084, 0.043, 0.018)
INK = (0.022, 0.026, 0.034)
SKIN = (0.506, 0.252, 0.129)
JACKETS = [hexcol(t) for t in "274054 793623 3a493f 583526 c09e72 242930 544243 b58b55".split()]


def man(g, pos, style=0, sit=False, work=False, walking=False, helm=False):
    # The same local origin is used for the vest, hat and the limb pivots.
    x, y, z = pos
    parts = [g]
    coat = JACKETS[style % 8]
    cloth = "Cloth"
    shirt = IVORY if style % 3 else tone(IVORY, 0.76)
    skin = tone(SKIN, 0.76 + 0.09 * (style % 4))

    def branch(name):
        prefix = (
            "old." if g.name.startswith("old.") else "new." if g.name.startswith("new.") else ""
        )
        a = G(prefix + name + "." + g.name)
        parts.append(a)
        return a

    arm = branch("maul") if work else None
    hip = 0.86 if not sit else 0.18
    for s in (-1, 1):
        leg = branch("legL" if s > 0 else "legR") if walking else g
        a = arm if work else branch("armL" if s > 0 else "armR") if walking else g
        knee = (x + (0.364 if sit else 0.024), y + (0.096 if sit else 0.462), z + s * 0.107)
        ankle = (x + (0.435 if sit else 0.043 * s), y + (-0.276 if sit else 0.103), z + s * 0.126)
        trouser = INK if style % 3 else tone(OAK, 1.35)
        leg.beam((x, y + hip, z + s * 0.081), knee, 0.169, cloth, trouser, 0.175)
        leg.beam(knee, ankle, 0.118, cloth, trouser, 0.144)
        leg.box(ankle[0] + 0.058, ankle[1] - 0.038, ankle[2], 0.268, 0.13, 0.138, cloth, LEATHER)
        elbow = (
            x + (0.222 if work or sit else -0.014),
            y + hip + (0.362 if work else 0.272),
            z + s * 0.254,
        )
        hand = (
            x + (0.567 if work else 0.47 if sit else 0.146),
            y + hip + (0.429 if work else 0.243 if sit else 0.013),
            z + s * (0.062 if work else 0.256),
        )
        a.beam(
            (x, y + hip + 0.53, z + s * 0.194),
            elbow,
            0.141,
            cloth,
            shirt if work or sit or style % 2 else coat,
        )
        a.beam(elbow, hand, 0.115, cloth, shirt if work or sit or style % 2 else coat)
        a.oval(hand, (0.069, 0.074, 0.06), cloth, skin, 6, 3)
    if work:
        arm.beam((x + 0.56, y + 1.21, z), (x + 0.679, y + 1.849, z), 0.046, "Timber", PINE)
        arm.box(x + 0.678, y + 1.841, z, 0.256, 0.127, 0.14, "Iron", FE)
    h = y + hip
    g.turn(
        x,
        z,
        [
            (0.153, h - 0.07),
            (0.148, h + 0.198),
            (0.174, h + 0.45),
            (0.139, h + 0.569),
            (0.081, h + 0.592),
        ],
        cloth,
        coat,
        8,
        1.37,
    )
    g.turn(x, z, [(0.159, h + 0.09), (0.16, h + 0.154)], cloth, LEATHER, 8, 1.38)
    g.post(x, h + 0.557, z, 0.077, 0.178, cloth, skin, 7)
    g.oval((x + 0.02, h + 0.757, z), (0.118, 0.151, 0.114), cloth, skin, 8, 5)
    g.box(x + 0.133, h + 0.743, z, 0.053, 0.053, 0.037, cloth, skin)
    g.oval((x - 0.032, h + 0.807, z), (0.112, 0.117, 0.12), cloth, DARK, 7, 4)
    for i in range(3):
        g.box(x + 0.169, h + 0.234 + i * 0.096, z, 0.017, 0.024, 0.017, "Copper", BRASS)
    g.turn(x, z, [(0.137, h + 0.531), (0.128, h + 0.598)], cloth, shirt, 8)
    if helm or style % 3 == 1:
        g.turn(
            x,
            z,
            [(0.176, h + 0.844), (0.181, h + 0.873), (0.126, h + 0.879), (0.133, h + 1.051)],
            cloth,
            INK,
            10,
        )
        g.post(x, h + 0.883, z, 0.129, 0.039, cloth, LEATHER, 9)
    else:
        g.turn(
            x,
            z,
            [
                (0.177 if work else 0.139, h + 0.839),
                (0.172 if work else 0.15, h + 0.876),
                (0.134, h + 0.901),
                (0.091, h + 0.973),
            ],
            cloth,
            JACKETS[(style + 2) % 8],
            8,
        )
    return parts


def hull(g, L, W, h, paint):
    # Straked hull, rising ends, rounded shoulders and a narrow keel.
    def station(f, t, s):
        curve = 0.034 + 0.966 * (max(0, 1 - abs(f) ** 2.48)) ** 0.593
        return (
            L * 0.5 * f * (0.918 + 0.082 * t),
            h * (-0.65 + 1.65 * t + 0.442 * abs(f) ** 3),
            s * W * 0.5 * curve * (0.534 + 0.466 * t),
        )

    for i in range(28):
        a = i / 14 - 1
        b = (i + 1) / 14 - 1
        for s in (-1, 1):
            for k in range(5):
                c = tone(paint, [0.31, 0.48, 0.77, 0.98, 1.1][k])
                u = k / 5
                v = (k + 1) / 5
                g.face(
                    [station(a, u, s), station(b, u, s), station(b, v, s), station(a, v, s)],
                    "Hull",
                    c,
                    flip=s < 0,
                )
            g.beam(station(a, 1, s), station(b, 1, s), 0.106, "Timber", PINE, 0.093)
            g.beam(station(a, 0.82, s), station(b, 0.82, s), 0.049, "Timber", tone(WHITE, 0.59))
            if i % 2 == 1:
                g.beam(station(a, 0.43, s), station(a, 1, s), 0.073, "Timber", OAK)
        g.face(
            [station(a, 0.52, -1), station(a, 0.52, 1), station(b, 0.52, 1), station(b, 0.52, -1)],
            "Timber",
            tone(OAK, 0.66),
        )
    for s in (-1, 1):
        g.beam(station(s, 0, -1), station(s, 1, -1), 0.138, "Timber", OAK)
    for xx in (-0.337, -0.201, 0, 0.203, 0.339):
        g.box(
            L * xx,
            h * 0.687 + 0.039,
            0,
            0.352,
            0.078,
            W * (0.847 - 0.53 * abs(xx)),
            "Timber",
            tone(PINE, 0.76),
        )


def boat_traffic():
    lighter = G("boat.Limehouse")
    hull(lighter, 13.7, 3.07, 0.823, (0.151, 0.071, 0.039))
    for j in range(15):
        lighter.box(
            -2.41 + j * 0.39,
            0.795,
            0,
            0.371,
            0.171,
            2.39,
            "Timber",
            tone(PINE, R.uniform(0.69, 1.28)),
        )
    for k in range(3):
        for s in range(6 - k):
            y = 0.989 + 0.214 * k
            z = (s - (5 - k) / 2) * 0.279
            lighter.beam(
                (-2.77, y, z),
                (3.52, y, z),
                0.21,
                "Timber",
                tone(PINE, R.uniform(0.82, 1.69)),
                0.214,
            )
    for x in (-2.34, 0.41, 3.14):
        lighter.box(x, 1.197, 0, 0.065, 0.688, 1.712, "Timber", LEATHER)
    for x in (-4.1, 4.14):
        lighter.box(x, 0.672, 0, 1.21, 0.059, 1.747, "Timber", OAK)
        man(lighter, (x, 0.7015, 0), 1 if x < 0 else 2)
    lighter.beam((-4.04, 1.72, 0), (-6.1, -0.184, 4.7), 0.087, "Timber", PINE)
    for x, z, a in [
        (-24.89, 95.1, 138),
        (88, -99, 62),
        (107, -71, -98),
        (-81, -94, 27),
        (-26, 29, 163),
    ]:
        lighter.place((x, 0, z), a)
    row = G("skiff.Wherry")
    hull(row, 7.54, 1.862, 0.544, (0.239, 0.088, 0.036))
    for x, i in [(0, 4), (-1.531, 5)]:
        man(row, (x, 0.4517, 0), i, True, helm=i == 5)
    parts = [row]
    for side in (-1, 1):
        a = G(("port" if side > 0 else "starboard") + ".Sweep")
        parts.append(a)
        a.beam((0.34, 0.816, 0.084 * side), (0.34, -0.128, 3.593 * side), 0.056, "Timber", PINE)
        a.beam(
            (0.34, 0.064, 2.892 * side), (0.34, -0.134, 3.626 * side), 0.173, "Timber", PINE, 0.046
        )
        row.post(0.34, 0.509, 0.87 * side, 0.036, 0.164, "Iron", FE, 6)
    for x, z, a in [
        (19, 78.8, 157),
        (-16, -40, 29),
        (49, 34, 35),
        (42, -64, 131),
        (-45, 115, -16),
        (5, 24, -11),
        (89, -133, 33),
        (-85, 26, 174),
    ]:
        place_all(parts, (x, 0, z), a)
    for j, c in enumerate([(0.604, 0.477, 0.227), (0.36, 0.079, 0.042), (0.421, 0.337, 0.223)]):
        sail = G("sail.Barge" + str(j))
        hull(sail, 12.61, 3.15, 0.743, tone(DARK, 1.45))
        sail.box(0, 0.581, 0, 9.1, 0.147, 2.413, "Timber", OAK)
        sail.post(1.379, 0.627, 0, 0.106, 11.513, "Timber", PINE)
        sail.beam((1.42, 1.44, 0), (-4.19, 10.78, 0), 0.13, "Timber", OAK)
        sail.beam((-4.41, 1.73, 0), (1.532, 1.349, 0), 0.095, "Timber", OAK)
        for end in [-5.43, 5.52]:
            sail.beam((end, 0.988, 0), (1.38, 12.074, 0), 0.032, "Iron", DARK)
        for sign in [-1, 1]:
            sail.beam((1.38, 11.82, 0), (1.33, 0.809, sign * 1.51), 0.026, "Iron", DARK)
        for side in [0, 1]:

            def pos(u, v):
                return (
                    (
                        (1.25 - u * (5.49 - 0.31 * v))
                        if side == 0
                        else (1.493 + u * (3.593 - 3.51 * v))
                    ),
                    1.56 + v * (10.32 - u * 1.243) + 0.23 * u,
                    0.048
                    + 0.748 * sin(pi * u) * (0.375 + 0.625 * sin(v * pi)) * (1 - v * side)
                    + 0.043 * sin(u * 16.3 + v * 3.1),
                )

            for k in range(12):
                for l in range(12):
                    uv = [(k, l), (k + 1, l), (k + 1, l + 1), (k, l + 1)]
                    sail.face(
                        [pos(a / 12, b / 12) for a, b in uv],
                        "Canvas",
                        tone(c, R.uniform(0.934, 1.061) if side == 0 else 1.27),
                        uv,
                    )
        for k in [-1, 1]:
            sail.beam(
                (1.36, 12.08, 0),
                (1.36 - 1.53, 11.91, k * 0.119),
                0.109,
                "Cloth",
                (0.44, 0.044, 0.024),
            )
        man(sail, (-3.38, 0.6545, -0.47), 3)
        man(sail, (2.692, 0.6545, 0.422), 4)
        settings = [
            [(7.85, -56, 25), (-94, -171, 13)],
            [(-38, -121, 158), (64, -215, 121)],
            [(51, 87, 189), (-79, 35, 27), (-36, -246, 13)],
        ]
        for x, z, a in settings[j]:
            sail.place((x, 0, z), a)


def cart():
    g = G("new.Waggon")
    chestnut = hexcol("643922")
    for x in (-1.412, 0.729):
        for s in (-1, 1):
            z = 0.878 * s
            for i in range(16):

                def ring(j):
                    return (x + 0.649 * cos(pi * j / 8), 0.692 + 0.649 * sin(pi * j / 8), z)

                g.beam(ring(i), ring(i + 1), 0.091, "Timber", OAK)
                g.beam((x, 0.692, z), ring(i), 0.046, "Timber", PINE)
            g.box(x, 0.692, 0, 0.129, 0.136, 2.01, "Iron", FE)
    g.box(-0.36, 0.939, 0, 3.355, 0.298, 1.551, "Timber", OAK)
    for j in range(4):
        for s in (-1, 1):
            g.box(-0.36, 1.177 + j * 0.193, s * 0.691, 3.34, 0.168, 0.129, "Timber", PINE)
    for j in (-1.408, -0.439, 0.53):
        g.turn(j, 0, [(0.436, 1.088), (0.505, 1.66), (0.436, 2.298)], "Timber", tone(PINE, 1.57), 9)
    man(g, (1.046, 1.088, 0), 5, True, helm=True)
    for s in [-1, 1]:
        g.beam((0.878, 1.16, 0.556 * s), (3.02, 1.162, 0.556 * s), 0.126, "Timber", OAK)
        g.beam((1.25, 1.79, 0.19 * s), (3.91, 1.637, 0.199 * s), 0.027, "Timber", DARK)
        for k in [-1, 1]:
            g.beam(
                (2.58 + k * 0.641, 1.396, s * 0.242),
                (2.603 + k * 0.727, 0.633, s * 0.228),
                0.225,
                "Cloth",
                chestnut,
            )
            g.beam(
                (2.603 + k * 0.727, 0.633, s * 0.228),
                (2.651 + k * 0.863, 0.161, s * 0.241),
                0.123,
                "Cloth",
                DARK,
            )
            g.box(2.673 + k * 0.863, 0.084, s * 0.241, 0.198, 0.168, 0.163, "Cloth", INK)
        g.beam((3.693, 2.204, s * 0.087), (3.662, 2.49, s * 0.123), 0.076, "Cloth", DARK)
    g.oval((2.61, 1.376, 0), (1.024, 0.467, 0.432), "Cloth", chestnut, 12, 7)
    g.beam((3.158, 1.384, 0), (3.56, 2.184, 0), 0.41, "Cloth", chestnut, 0.498)
    g.oval((3.655, 2.136, 0), (0.297, 0.267, 0.201), "Cloth", chestnut)
    g.beam((3.73, 2.13, 0), (4.03, 1.737, 0), 0.281, "Cloth", chestnut)
    g.beam((3.991, 1.82, 0), (4.07, 1.737, 0), 0.284, "Cloth", DARK)
    g.beam((1.721, 1.61, 0), (1.522, 0.467, 0.167), 0.163, "Cloth", DARK)
    for x in [-71, -34, -4, 41, 84]:
        g.place((x, 15, -1.5 if x < 0 else 1.5), 0 if x < 0 else 180)


def traffic():
    boat_traffic()
    cart()
    for i in range(5):
        people = man(G("new.walk.Citizen" + str(i)), (0, 0, 0), i, walking=True)
        for x in np.arange(-104 + i * 9, 106, 45):
            for side in [-1, 1]:
                place_all(people, (x, 15, side * (6.43 + 0.537 * (i % 2))), 0 if side == 1 else 180)
        old = man(G("old.walk.Crossing" + str(i)), (0, 0, 0), i + 2, walking=True)
        for x in np.arange(-104 + i * 8.62, 106, 43.71):
            place_all(old, (x, 11.406, 58.532), 0)
        workers = man(G("old.Workman" + str(i)), (0, 0, 0), i + 1, work=i % 2 == 0)
        for x in range(-104 + i * 4, 109, 23):
            place_all(workers, (x, 15, 2.84 if i % 2 else -3.68), -86 if i % 2 else 0)
        for j in range(3):
            place_all(workers, (125.23 + i * 0.661, 4, -73 + j * 7.43 + 1.13 * i), 180)
        for x in [-76.2, -26.52, 26.52, 76.2]:
            if i < 2:
                place_all(
                    workers, (x + (-1.94 if i == 0 else 1.94), 5.64, 14.36), 0 if i == 0 else 180
                )
        if i < 3:
            for x in (-23, -1.43, 1.71, 6.31, 10.92, 28.46):
                place_all(workers, (x, 15, 3.91 + i * 0.91), (-40, 69, 162)[i])
    gull = G("bird.Gull")
    gull.oval((0, 0, 0), (0.212, 0.079, 0.082), "Cloth", WHITE, 7, 3)
    flock = [gull]
    for side in [-1, 1]:
        wing = G(("wingL" if side > 0 else "wingR") + ".Gull")
        flock.append(wing)
        for i in range(5):

            def tip(u, d):
                return (
                    0.051 * sin(u * pi) - 0.154 * u + d * (0.097 - 0.081 * u),
                    0.134 * sin(u * pi * 1.23),
                    0.676 * u * side,
                )

            a = i / 5
            b = a + 0.2
            wing.face(
                [tip(a, 1), tip(b, 1), tip(b, -1), tip(a, -1)], "Cloth", WHITE if i < 4 else FE
            )
    for i in range(19):
        place_all(
            flock, (R.uniform(-69, 45), R.uniform(18, 33), R.uniform(-141, -32)), R.uniform(-38, 39)
        )
