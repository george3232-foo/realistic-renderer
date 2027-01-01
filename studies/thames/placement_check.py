"""Measure exported surfaces and conservative swept envelopes in metres."""

from pathlib import Path
import sys, json, struct, collections
import numpy as np

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "tests"))
from placement import scene

E = root / "evidence/thames"
E.mkdir(parents=True, exist_ok=True)
model = root / "assets/generated/thames.glb"
paths = np.array(json.loads((root / "spec/thames.json").read_text())["replay"]["flights"])
slabs = []
samples = []
arches = {}
counts = collections.Counter()


def corners(v):
    base = v[v[:, 1] < v[:, 1].min() + 0.00001]
    x, h, z = base.mean(0)
    return [
        base[i]
        for i in np.unique(
            [
                np.argmin(base[:, 0]),
                np.argmax(base[:, 0]),
                np.argmin(base[:, 2]),
                np.argmax(base[:, 2]),
            ]
        )
    ] + [np.array([x, h, z])]


for name, v, i, uv in scene(model):
    if name in (
        "old.Bridge_Coping",
        "Crossing_Basalt",
        "Bank1_Basalt",
        "old.Landing_Timber",
        "old.Staging_Timber",
        "new.Parapet_Coping",
    ):
        tr = v[i].reshape(-1, 3, 3)
        n = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0])
        slabs.append(tr[(n[:, 1] > 1e-7) & (np.ptp(tr[:, :, 1], axis=1) < 1e-6)])
    if name in ("old.Bridge_OldVault", "Crossing_Vault"):
        arch = v[abs(v[:, 0]) <= (13.501 if name.startswith("old") else 22.861)]
        arches[name] = np.unique(arch[:, :2], axis=0)
    if name == "old.Derrick_Timber":
        samples.extend(("derrick", a) for a in corners(v))
    if name == "new.Gaslight_Iron":
        samples.extend(("lamp", a) for a in corners(v))
    if name.startswith("old.Workman") and name.endswith("_Cloth"):
        samples.extend(("labourer", a) for a in corners(v))
    if name == "new.Waggon_Cloth":
        samples.extend(("horse", a) for a in corners(v))
    if name == "old.Builders_Granite":
        for a in v.reshape(-1, 24, 3):
            if a[:, 1].min() < 15.01:
                samples.extend(("stack", p) for p in corners(a))
    if name.startswith(("old.legL", "new.legL")):
        a = v[v[:, 1] < v[:, 1].min() + 0.00001].mean(0)
        for offset in np.linspace(-8.613, 8.68, 25):
            samples.append(("path", a + [offset, 0, 0]))

tri = np.concatenate(slabs)
A = tri[:, 0, ::2]
U = tri[:, 1, ::2] - A
V = tri[:, 2, ::2] - A


def cross(a, b):
    return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]


area = cross(U, V)
bad = []
res = []
for label, p in samples:
    assert np.isfinite(p).all()
    counts[label] += 1
    w = p[::2] - A
    u = cross(w, V) / area
    v = cross(U, w) / area
    hit = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.000001) & (tri[:, 0, 1] < p[1] + 0.002)
    gap = abs(p[1] - tri[hit, 0, 1].max(initial=-10.0))
    res.append(gap)
    if gap > 0.002:
        bad.append((label, p.tolist(), gap))
print("supports", counts, "outliers", len(bad), bad[:4])
raw = model.read_bytes()
glb = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
boats = []
for node in glb["nodes"]:
    n = glb["meshes"][node["mesh"]]["name"]
    if n.endswith("_Hull"):
        boats.append((n.split(".")[0], node["translation"], node["rotation"]))

report = {
    "support_samples": dict(counts),
    "max_residual_mm": max(res) * 1000,
    "boats": len(boats),
    "passes": [],
}
for era, path in enumerate(paths):
    t, x, y, z = path[:, :4].T
    check = dict(samples=len(path), water_lower_bound_m=float(y.min() - 0.126))
    for name, arc in arches.items():
        old = name.startswith("old")
        if old and era == 1:
            continue
        mask = abs(z - (54 if old else 0)) <= (6.4 if old else 8.23) + 0.32
        vertical = np.interp(x[mask], *arc.T) - y[mask]
        assert vertical.min() > 0.58
        check["old_overhead_m" if old else "new_overhead_m"] = vertical.min()
    boatmin = 1e9
    for kind, (a, _, d), (_, s, _, c) in boats:
        sn = 2 * s * c
        cs = 1 - 2 * s * s
        speed = {"boat": 0.69, "skiff": 0.93, "sail": 1.73}[kind]
        dx = (x - a) * cs - (z - d) * sn - (t - 8.7) * speed
        dz = (x - a) * sn + (z - d) * cs
        ext = {"boat": (7.0, 4.96, 2.85), "skiff": (4.0, 3.98, 1.96), "sail": (6.67, 2.06, 12.47)}[
            kind
        ]
        dist = np.linalg.norm(np.maximum(0, abs(np.stack([dx, dz, y], 1)) - ext), axis=1)
        boatmin = min(boatmin, dist.min())
    check["boat_envelope_m"] = boatmin
    assert boatmin > 0.64 and check["water_lower_bound_m"] > 0.5
    if era == 0:
        mask = abs(z - 54) < 13.4
        check["old_apron_lateral_m"] = float(16.18 - (5.36 + 1.69) * 0.5 - abs(x[mask]).max())
        assert check["old_apron_lateral_m"] > 0.5
        load = np.stack([abs(x - 4.16) - 1.14, abs(z - 13.07) - 0.61], 1)
        check["centre_hoist_horizontal_m"] = np.linalg.norm(np.maximum(0, load), axis=1).min()
        assert check["centre_hoist_horizontal_m"] > 1.4
    report["passes"].append(check)
print(report["passes"])
assert not bad, bad[:2]
(E / "placement.json").write_text(json.dumps(report, indent=2) + "\n")
