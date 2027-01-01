"""High and low gull flights. Run from any directory; the original route stays in place."""

import json, struct, sys, os
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "dist/thames"
E = ROOT / "evidence/thames/gull"
RUN = ROOT / "runs/thames/gull"
SITE = RUN / "world"
D = 524 / 30
HZ = 240
# seconds, X,Y,Z; the eye looks ahead of changes of direction.
traces = [
    [
        (0, -66, 49, 124),
        (2.4, -42, 40, 98),
        (5, -17, 28, 64),
        (6.8, -6, 23, 37),
        (8.9, -6.6, 21.64, 5),
        (10.3, -9.7, 17.84, -16),
        (12, -8, 8.1, -42),
        (13.6, 2, 2.12, -64),
        (15.1, 18, 1.61, -78),
        (16.5, 36, 4.31, -83),
        (D, 48, 7.81, -82),
    ],
    [
        (0, 56, 31, -126),
        (2.5, 32, 21, -103),
        (4.6, 19, 11, -79),
        (6.1, 16.1, 5.44, -59),
        (7.8, 6.4, 2.76, -34),
        (10.05, -3.6, 3.12, 0),
        (11.8, -8, 4.86, 24.5),
        (13.3, -21.6, 9.6, 40.3),
        (14.9, -42, 16.75, 44.5),
        (16.3, -58, 23.1, 40.2),
        (D, -67.5, 28.6, 33.4),
    ],
]


def curve(era):
    pts = np.array(traces[era])
    c = CubicSpline(pts[:, 0], pts[:, 1:], bc_type="natural")
    t = np.linspace(0, D, round(HZ * D) + 1)
    p = c(t)
    v = c(t, 1)
    a = c(t, 2)

    def bump(at, w):
        return np.exp(-0.5 * ((t - at) / w) ** 2)

    effort = (
        (0.57 * bump(6.58, 0.57) + bump(15.83, 0.81))
        if era == 0
        else (0.47 * bump(4.07, 0.52) + bump(12.05, 0.71) + 0.86 * bump(15.19, 0.95))
    )
    wing = 2 * np.pi * (3.27 * t + 0.096 * np.sin(3.15 * t) + 0.06 * np.sin(1.44 * t))
    # Small head displacement; do not differentiate the wing pulse into the heading.
    p[:, 1] += 0.012 * effort * np.sin(wing) + 0.047 * np.sin(1.83 * t) + 0.021 * np.sin(0.66 * t)
    p[:, 0] += 0.032 * np.cos(1.33 * t + 0.7) + 0.007 * effort * np.sin(0.5 * wing)
    planar = np.hypot(v[:, 0], v[:, 2])
    ahead = c(t + 0.37, 1)
    yaw = np.rad2deg(np.unwrap(np.arctan2(ahead[:, 0], -ahead[:, 2])))
    yaw += 0.44 * np.sin(t * 1.04) + 0.18 * np.sin(t * 2.31 + 0.68)
    # A short, banked look along the works, then a return to the direction of travel.
    if era == 0:
        yaw += 25 * bump(8.16, 1.12) + 14 * bump(11.51, 0.72) - 9 * bump(13.13, 0.91)
    else:
        yaw += -9 * bump(5.82, 0.78) + 15 * bump(10.43, 1.36) + 46 * bump(17.41, 1.52)
    pitch = np.rad2deg(np.arctan2(ahead[:, 1], np.hypot(ahead[:, 0], ahead[:, 2])))
    pitch = (
        0.57 * pitch
        - 3.0
        - 0.37 * p[:, 1]
        + 0.21 * np.sin(2.48 * t)
        + 0.056 * effort * np.cos(wing + 0.7)
    )
    pitch += (
        (-9 * bump(8.46, 0.86) + 1.4 * bump(12.2, 1.5) - 9 * bump(16.95, 1.14))
        if not era
        else (
            4.2 * bump(6.15, 1.3)
            + 12.8 * bump(9.69, 0.67)
            - 14 * bump(15.45, 2.4)
            - 10 * bump(17.65, 0.84)
        )
    )
    lat = (v[:, 2] * a[:, 0] - v[:, 0] * a[:, 2]) / planar
    bank = gaussian_filter1d(np.rad2deg(np.arctan2(lat, 9.81)), HZ * 0.39)
    bank = (
        0.55 * np.interp(t + 0.16, t, bank)
        + 0.41 * np.sin(t * 1.64)
        + 0.095 * effort * np.sin(wing * 0.5)
    )
    return np.column_stack((t, p, yaw, pitch, bank)).round(7)


def check(paths):
    data = (ROOT / "assets/generated/thames.glb").read_bytes()
    j = json.loads(data[20 : 20 + struct.unpack_from("<I", data, 12)[0]])
    reports = []
    for era, path in enumerate(paths):
        t, x, y, z, yaw, pitch, bank = path.T
        v = np.gradient(path[:, 1:4], 1 / HZ, axis=0)
        speed = np.linalg.norm(v, axis=1)

        def bounds(q):
            return np.round([q.min(), q.max()], 4).tolist()

        rep = dict(
            height=bounds(y),
            speed=bounds(speed),
            roll=bounds(bank),
            pitch=bounds(pitch),
            distance_m=float(speed.mean() * D),
            peak_yaw_rate=float(abs(np.gradient(yaw) * HZ).max()),
            water=float(y.min() - 0.126),
            boats=1000,
            birds=1000,
        )
        if not era:
            rep["old_deck"] = float(y[abs(z - 54) < 9].min() - 14.65)
            rep["new_deck"] = float(y[abs(z) < 9].min() - 17.5)
            mask = (z >= -2) & (z <= 16)
            rep["cranes"] = float(
                min(abs(x[mask] - j).min() - 1.7 for j in [-77, -26.52, 4.16, 26.52, 76.2])
            )
        else:
            mask = abs(z) < 9.1
            rep["vault"] = float(
                (1.31 + 11.45 * np.sqrt(1 - (x[mask] / 22.86) ** 2) - y[mask]).min() - 0.025
            )
        for node in j["nodes"]:
            name = j["meshes"][node["mesh"]]["name"]
            kind = name.split(".")[0]
            if not (name.endswith("_Hull") or kind == "bird"):
                continue
            a, h, d = node["translation"]
            _, s, _, c = node["rotation"]
            sn = 2 * s * c
            cs = 1 - 2 * s * s
            dx = (
                (x - a) * cs
                - (z - d) * sn
                - (t - 8.7) * {"boat": 0.69, "skiff": 0.93, "sail": 1.73, "bird": 5.2}[kind]
            )
            dz = (x - a) * sn + (z - d) * cs
            if kind == "bird":
                gap = (
                    np.linalg.norm(
                        np.stack(
                            [dx, dz, y - h - 1.05 * np.sin(0.79 * t + a * 0.53 + d * 0.286)], 1
                        ),
                        axis=1,
                    )
                    - 0.71
                )
                rep["birds"] = min(rep["birds"], float(gap.min()))
            else:
                ext = {
                    "boat": (7.0, 4.96, 2.85),
                    "skiff": (4.0, 3.98, 1.96),
                    "sail": (6.67, 2.06, 12.47),
                }[kind]
                gap = np.linalg.norm(np.maximum(0, abs(np.stack([dx, dz, y], 1)) - ext), axis=1)
                rep["boats"] = min(rep["boats"], float(gap.min()))
                if gap.min() < 1:
                    print(name, a, d, t[gap.argmin()])
        print(rep)
        reports.append(rep)
    for r in reports:
        assert (
            min(
                r[k]
                for k in ("water", "birds", "boats", "old_deck", "new_deck", "cranes", "vault")
                if k in r
            )
            > 0.9
        )
        assert r["speed"][0] > 8 and r["speed"][1] < 22 and max(map(abs, r["roll"])) < 30
    (E / "trajectory.json").write_text(json.dumps(reports, indent=2) + "\n")


def setup():
    E.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (SITE / "spec").mkdir(parents=True, exist_ok=True)
    for name in ["assets", "shaders", "spec/targets.json"]:
        link = SITE / name
        if not link.is_symlink():
            link.symlink_to(ROOT / name)
        assert link.resolve() == (ROOT / name).resolve()
    paths = [curve(i) for i in range(2)]
    check(paths)
    (SITE / "spec/thames.json").write_text(
        json.dumps(
            {"replay": {"pass_seconds": D, "flights": [p.tolist() for p in paths]}},
            separators=(",", ":"),
        )
        + "\n"
    )


if __name__ == "__main__":
    setup()
