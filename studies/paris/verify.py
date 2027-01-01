"""Independent exported mesh, framing, capture and colour checks for the Paris street."""

from pathlib import Path
from collections import Counter
from math import radians, sin, cos
import hashlib, json, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from placement import scene
from metrics import exr, display

A = ROOT / "assets/generated"
D = ROOT / "dist/paris"
E = ROOT / "evidence/paris"
E.mkdir(exist_ok=True, parents=True)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text())


def write(name, info):
    (E / (name + ".json")).write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))


def xy(at):
    x, y, z = at
    y -= 1.65
    z = -z
    a = radians(16.541617)
    c, s = cos(a), sin(a)
    w = z * c + y * s
    assert 0.35 < w < 1200
    return [round(522.5 + 2670 * x / w, 2), round(784 + 2670 * (z * s - y * c) / w, 2)]


def inspect():
    data = read(A / "paris.json")
    b = read(A / "paris.bake.json")
    assert data["sha256"] == b["source"] == sha(A / "paris.glb")
    assert b["schema"] == 2 and b["light_sha256"] == sha(A / "paris.light.bin")
    assert (A / "paris.light.bin").stat().st_size == 2048**2 + b["vertices"]
    supports = []
    names = []
    obstacles = []
    count = 0
    for name, v, ids, uv in scene(A / "paris.glb"):
        assert np.isfinite(uv).all()
        t = v[ids].reshape(-1, 3, 3)
        count += len(t)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        assert np.all((n * n).sum(1) > 1.0e-20), name
        # Ground and masonry only. A pot cannot support itself.
        if name.endswith(("_Course", "_Limestone", "_Asphalt", "_Freestone")):
            face = t[(n[:, 1] > 1e-7) & (np.ptp(t[:, :, 1], axis=1) < 0.0001)]
            supports.append(face)
            names.extend([name] * len(face))
        if not name.endswith(("_Asphalt", "_Leaf")):
            obstacles.append(t[(t[:, :, 1].min(1) < 1.95) & (t[:, :, 1].max(1) > 0.14)])
    assert count == b["triangles"]
    t = np.concatenate(supports, axis=0)
    xz = t[:, :, [0, 2]]
    a = xz.min(1)
    c = xz.max(1)
    errors = []
    checks = Counter()
    projected = {}
    deviations = {}
    anchors = {
        "mast": (572, 508),
        "summit": (571, 654),
        "second floor": (569, 1169),
        "cupola": (782, 1067),
    }
    for obj in data["objects"]:
        kind = obj["type"]
        x, y, z = obj["at"]
        if kind in anchors or kind in ("corner eave", "dial", "rear eave"):
            uv = xy((x, y, z))
            projected.setdefault(kind, []).append(uv)
            if kind in anchors:
                deviations[kind] = round(float(np.linalg.norm(np.array(uv) - anchors[kind])), 3)
            continue
        assert kind in ("planter", "slab", "tower foot", "tree", "sign"), kind
        q = np.array((x, z))
        mask = (a <= q + 0.0001).all(1) & (c >= q - 0.0001).all(1)
        ring = xz[mask]
        e = np.roll(ring, -1, axis=1) - ring
        o = q - ring
        side = e[:, :, 0] * o[:, :, 1] - e[:, :, 1] * o[:, :, 0]
        hit = (side <= 1e-5).all(1)
        gap = min(np.abs(t[mask][hit, 0, 1] - y), default=100.0)
        checks[kind] += 1
        errors.append(gap)
        if gap > 0.002:
            print("Unsupported:", obj, round(gap, 4))
    # Conservative horizontal distance to nearby triangles on the complete route.
    # Ignore ground and kerbs. Check both the route and the 25 cm body radius.
    ob = np.concatenate(obstacles)
    lo = ob.min(1)[:, [0, 2]]
    hi = ob.max(1)[:, [0, 2]]
    keys = np.array(read(ROOT / "spec/paris.json")["replay"]["keyframes"])
    times = np.arange(3601) / 120
    x, z = [np.interp(times, keys[:, 0], keys[:, i]) for i in [1, 2]]
    near = (
        (lo[:, 0] < x.max() + 5)
        & (hi[:, 0] > x.min() - 5)
        & (hi[:, 1] > z.min() - 5)
        & (lo[:, 1] < z.max() + 5)
    )
    # Long diagonal walls have very loose world AABBs. The narrow phase uses
    # the projected edges and an inside test including horizontal overhangs.
    lo = lo[near]
    hi = hi[near]
    margin = 5
    outline = ob[near][:, :, [0, 2]]
    edges = np.roll(outline, -1, axis=1) - outline
    d2 = np.maximum(1e-18, (edges**2).sum(2))
    area = edges[:, 0, 0] * edges[:, 1, 1] - edges[:, 0, 1] * edges[:, 1, 0]
    for pt in np.stack((x, z), axis=1):
        candidates = ((pt > lo - margin - 0.26) & (pt < hi + margin + 0.26)).all(1)
        if not candidates.any():
            continue
        r = pt - outline[candidates]
        e = edges[candidates]
        n = d2[candidates]
        side = e[:, :, 0] * r[:, :, 1] - e[:, :, 1] * r[:, :, 0]
        inside = ((side <= 0).all(1) | (side >= 0).all(1)) & (abs(area[candidates]) > 1e-10)
        assert not inside.any(), pt
        u = np.clip((r * e).sum(2) / n, 0, 1)
        gap = r - u[..., None] * e
        margin = min(margin, np.sqrt((gap * gap).sum(2).min()) - 0.25)
    assert margin > 0.1, margin
    assert max(errors) < 0.002 and max(deviations.values()) < 9
    write(
        "placement",
        dict(
            supports=dict(checks),
            sample_count=len(errors),
            max_residual_mm=round(max(errors) * 1000, 5),
            triangle_count=count,
            route_samples=len(times),
            minimum_route_clearance_m=round(float(margin), 5),
            landmarks_px=projected,
            landmark_distance_px=deviations,
        ),
    )


def outputs():
    j = read(D / "Paris.json")
    bake = read(A / "paris.bake.json")
    full = np.asarray(Image.open(D / "Paris.png").convert("RGB"))
    assert j["asset_sha256"] == bake["source"] and j["samples"] == 32 and j["baked"]
    assert list(full.shape) == [1568, 1045, 3] and "optics" in j["options"]
    for name in ("Paris", "Avenue"):
        v = read(D / (name + ".json"))
        assert v["baked"] and v["asset_sha256"] == bake["source"]
        assert (
            v["peak_bytes"] <= 320 * 1024**2
            and not v["static_uploads_after_load"]
            and not v["rejected_degenerate"]
        )
    hdr = exr(D / "Paris.exr")
    assert hdr.shape == full.shape and np.isfinite(hdr).all()
    delta = abs(display(hdr) - full)
    assert delta.max() <= 1
    info = dict(
        device=j["device"],
        render_read_s=j["render_read_s"],
        startup_s=j["startup_s"],
        bake_s=bake["seconds"],
        peak_bytes=j["peak_bytes"],
        sha256={
            p.name: sha(p)
            for p in [
                A / "paris.glb",
                A / "paris.light.bin",
                D / "Paris.png",
                D / "Paris.exr",
                D / "Avenue.png",
            ]
        },
        radiance_range=[float(hdr.min()), float(hdr.max())],
        max_display_error=int(delta.max()),
        changed_pixels=int((delta > 0).any(2).sum()),
    )
    if (D / "Reference.jpg").exists():
        photo = np.asarray(Image.open(D / "Reference.jpg").convert("RGB"))
        assert photo.shape == full.shape
        sheet = np.asarray(Image.open(D / "Comparison.png"))
        for x, im in [(24, photo), (1093, full)]:
            assert np.array_equal(sheet[80:1648, x : x + 1045], im)
        ref, render = [im @ np.array([0.2126, 0.7152, 0.0722]) for im in (photo, full)]
        info["comparison"] = dict(
            luma_means=[round(float(x.mean()), 2) for x in (ref, render)],
            luma_mae={
                f"sigma_{s}": round(
                    float(np.abs(gaussian_filter(render, s) - gaussian_filter(ref, s)).mean()), 3
                )
                for s in [0, 10, 25]
            },
            rgb_means=[np.round(a.astype("f8").mean((0, 1)), 2).tolist() for a in (photo, full)],
        )
    write("capture", info)


if __name__ == "__main__":
    inspect()
    if "--outputs" in sys.argv:
        outputs()
