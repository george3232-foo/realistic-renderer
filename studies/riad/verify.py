"""Inspect the GLB, baked data and captures independently of the authoring code."""

from pathlib import Path
import hashlib, sys, json, itertools
import numpy as np
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from placement import scene
from metrics import exr, display
from PIL import Image

A = ROOT / "assets/generated"
F = ROOT / "dist/riad"
Q = ROOT / "evidence/riad"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def vertical(point, tris, above=False):
    a, b, c = tris.transpose(1, 0, 2)
    u = b - a
    v = c - a
    w = point - a

    def cross(l, r):
        return l[:, 0] * r[:, 2] - l[:, 2] * r[:, 0]

    det = cross(u, v)
    ok = abs(det) > 1e-10
    det[~ok] = 1
    x = cross(w, v) / det
    y = cross(u, w) / det
    ok &= (x >= -1e-5) & (y >= -1e-5) & (x + y <= 1.00001)
    delta = point[1] - (a[:, 1] + x * u[:, 1] + y * v[:, 1])
    delta *= -1 if above else 1
    ok &= delta > -0.002
    return float(np.min(delta[ok], initial=999.0))


def gap(u, v):
    # Convex footprint separation (conservative). Positive indicates no overlap.
    u = u[:, [0, 2]]
    v = v[:, [0, 2]]
    u = u[ConvexHull(u).vertices]
    v = v[ConvexHull(v).vertices]

    def axes(p):
        d = p - np.roll(p, 1, 0)
        d = d[:, ::-1] * [-1, 1]
        return d / np.linalg.norm(d, axis=1)[:, None]

    ns = np.vstack([axes(u), axes(v)]).T
    a = u @ ns
    b = v @ ns
    return float(max((a.min(0) - b.max(0)).max(), (b.min(0) - a.max(0)).max()))


def placement():
    objs = list(scene(A / "riad.glb"))

    def vertices(prefix):
        return np.vstack([v for m, v, i, t in objs if m.startswith(prefix)])

    def tris(*names):
        return np.vstack([v[i].reshape(-1, 3, 3) for m, v, i, t in objs if m in names])

    floor = tris("house_salon", "house_walk", "house_frame")
    floor = floor[(abs(floor[:, :, 1]) < 1e-6).all(axis=1)]
    sets = ["chair" + str(i) + "_" for i in range(4)] + ["salontable_", "teastand_", "fern_"]
    support = {}
    samples = 0
    for k in sets + ["salontable_oldgold", "salontable_jade", "teastand_oldgold"]:
        a = vertices(k)
        feet = np.unique(a[a[:, 1] < a[:, 1].min() + 1e-6], axis=0)
        base = floor
        if k == "salontable_oldgold":
            base = tris("salontable_mop")
        if k == "salontable_jade":
            base = tris("salontable_oldgold")
        if k == "teastand_oldgold":
            base = tris("teastand_darkwood")
        if k == "salontable_oldgold":
            tray = a[a[:, 1] > 0.486]
            feet = tray[abs(tray[:, 1] - 0.49) < 1e-6]
        assert len(feet) > 0
        support[k] = max(abs(vertical(pt, base)) for pt in feet) * 1000
        samples += len(feet)
    margins = {}
    for x, y in itertools.combinations(sets, 2):
        u = vertices(x)
        v = vertices(y)
        margins[x + " / " + y] = round(gap(u, v) * 1000, 2)
    pillars = vertices("house_walk")
    pillars = pillars[(pillars[:, 1] > 0.01) & (pillars[:, 1] < 0.58)]
    for k in sets:
        u = vertices(k)
        u = u[u[:, 1] < 0.65]
        gaps = []
        for x, z in itertools.product([-2.04, -0.777, 0.777, 2.04], [-2.216, -0.93, 0.69, 2.203]):
            q = pillars[(abs(pillars[:, 0] - x) < 0.22) & (abs(pillars[:, 2] - z) < 0.22)]
            if len(q):
                gaps.append(gap(u, q))
        margins[k + " / columns"] = round(min(gaps) * 1000, 2)
    high = vertices("lantern_iron")
    ends = high[high[:, 1] > 6.4]
    roof = tris("house_oak", "house_gypsum", "canopy_gypsum", "house_milk", "house_panel")
    anchors = [vertical(p, roof, True) for p in ends]
    wall = tris(
        "house_milk",
        "house_gypsum",
        "house_ledge",
        "rear_lace",
        "rear_milk",
        "rear_gypsum",
        "rear_pink",
        "house_lace",
    )
    # Four corners and centre of the iron wall plate, checked against the exported pier.
    light = vertices("lantern_iron")
    plate = light[(light[:, 1] < 2.2) & (light[:, 1] > 1.979)]
    bracket = np.unique(plate[np.abs(plate[:, 0] - plate[:, 0].max()) < 1e-5], axis=0)
    assert len(bracket) == 4
    bracket = np.vstack([bracket, bracket.mean(0)])
    a, b, c = wall.transpose(1, 0, 2)

    def ray(p, d):
        e = b - a
        f = c - a
        h = np.cross(d, f)
        dot = lambda l, r: (l * r).sum(axis=1)
        det = dot(e, h)
        ok = abs(det) > 1e-10
        det[~ok] = 1
        u = dot(p - a, h) / det
        q = np.cross(p - a, e)
        v = dot(d, q) / det
        t = dot(f, q) / det
        ok &= (u >= -1e-5) & (v >= -1e-5) & (u + v <= 1.00001) & (t >= -0.00001)
        return float(np.min(t[ok], initial=999.0))

    mount = max(abs(ray(p, [1, 0, 0])) for p in bracket)
    n = vertices("salontable_mop")
    centre = (n.min(0) + n.max(0)) * 0.5
    q = {
        "support_points": samples,
        "max_abs_gap_mm": support,
        "separating_axis_mm": margins,
        "chain_ceiling_mm": np.round(np.array(anchors) * 1000, 3).tolist(),
        "bracket_clearance_mm": round(1000 * mount, 3),
        "table_centre": centre.tolist(),
    }
    assert max(support.values()) < 2 and min(margins.values()) > 0
    assert len(anchors) > 0 and max(abs(t) for t in anchors) < 0.002 and mount < 0.002
    (Q / "placement.json").write_text(json.dumps(q, indent=2) + "\n")
    print(
        f"{samples} support points, max gap {max(support.values()):.4f} mm, min clearance {min(margins.values()):.2f} mm; bracket {mount*1000:.4f} mm"
    )
    return q


def outputs(q):
    from scipy.ndimage import gaussian_filter

    meta = json.loads((F / "Riad.json").read_text())
    bake = json.loads((A / "riad.bake.json").read_text())
    assert meta["asset_sha256"] == bake["source"] == sha(A / "riad.glb")
    assert bake["schema"] == 2 and bake["light_sha256"] == sha(A / "riad.light.bin")
    assert meta["baked"] and not meta["rejected_degenerate"]
    assert meta["peak_bytes"] <= 320 * 1024**2 and not meta["static_uploads_after_load"]
    assert meta["samples"] == 32 and "optics" in meta["options"]
    assert json.loads((F / "Salon.json").read_text())["asset_sha256"] == bake["source"]
    full = Image.open(F / "Riad.png").convert("RGB")
    assert full.size == (1890, 1257)
    hdr = exr(F / "Riad.exr")
    assert hdr.shape == (1257, 1890, 3) and np.isfinite(hdr).all()
    encoded = display(hdr)
    delta = np.abs(encoded - np.asarray(full))
    assert delta.max() <= 1
    # Derive projected landmarks from the actual authored vertices, camera and image size.
    x, y, z, yaw, pitch = meta["pose"][:5]
    assert yaw == 0
    f = 239.5 / np.tan(np.deg2rad(55 / 2))
    c = np.cos(np.deg2rad(pitch))
    s = np.sin(np.deg2rad(-pitch))

    def project(p):
        u, v, w = p - [x, y, z]
        d = -w * c - v * s
        return np.array([360 + u * f / d, 239.5 + f * (-v * c + w * s) / d])

    table = project(np.array(q["table_centre"]))
    sill = np.vstack([v for name, v, i, t in scene(A / "riad.glb") if name == "house_sill"])
    front = sill[
        (abs(sill[:, 1] - sill[:, 1].max()) < 1e-5) & (abs(sill[:, 2] - sill[:, 2].min()) < 1e-5)
    ]
    assert len(front) > 0
    rail = project(front.mean(0))[1]
    assert max(abs((table - [370, 386]) / [720, 479])) < 0.02 and abs(rail - 452) < 479 * 0.02
    result = {
        "device": meta["device"],
        "glb_sha256": bake["source"],
        "bake_sha256": bake["light_sha256"],
        "exr_min_max": [float(hdr.min()), float(hdr.max())],
        "exr_to_png_max_error": int(delta.max()),
        "different_pixels": int((delta.max(2) > 0).sum()),
        "projection_720x479": {"table_xy": table.round(2).tolist(), "sill_y": round(float(rail), 2)},
        "captures": {name: sha(F / name) for name in ["Riad.png", "Riad.exr", "Salon.png"]},
    }
    if (F / "study-s.jpg").is_file():
        photo = Image.open(F / "study-s.jpg").convert("RGB")
        assert photo.size == (630, 419)
        small = full.resize(photo.size, Image.Resampling.LANCZOS)

        def y709(im):
            return np.asarray(im) @ [0.2126, 0.7152, 0.0722]

        ref, img = y709(photo), y709(small)
        result["luma"] = {
            "reference_mean": float(ref.mean()),
            "render_mean": float(img.mean()),
            "mean_absolute_error": float(abs(ref - img).mean()),
            "sigma10_mean_absolute_error": float(
                abs(gaussian_filter(ref, 10) - gaussian_filter(img, 10)).mean()
            ),
            "region_means_reference_render": {},
        }
        areas = {
            "left": (4, 55, 82, 285),
            "right": (544, 56, 623, 286),
            "upper_arch": (165, 7, 464, 58),
            "roundel": (275, 80, 364, 129),
            "cedar": (281, 143, 357, 162),
            "lower_arch": (231, 176, 401, 204),
            "lamp": (384, 203, 429, 246),
            "side_tiles": (226, 307, 250, 380),
            "table": (303, 320, 341, 356),
            "chair": (280, 289, 306, 318),
            "sill": (199, 402, 431, 418),
            "west": (130, 179, 182, 279),
            "east": (459, 161, 518, 256),
            "centre_floor": (272, 265, 348, 281),
        }
        for k, (x0, y0, x1, y1) in areas.items():
            result["luma"]["region_means_reference_render"][k] = [
                round(float(pic[y0:y1, x0:x1].mean()), 1) for pic in [ref, img]
            ]
        sheet = Image.open(F / "Comparison.png").convert("RGB")
        for x, source in [(20, photo), (668, small)]:
            assert np.array_equal(np.asarray(sheet.crop((x, 50, x + 630, 469))), np.asarray(source))
        result["comparison_pixels_verified"] = True
    (Q / "capture.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    Q.mkdir(exist_ok=True, parents=True)
    report = placement()
    if "--outputs" in sys.argv:
        outputs(report)
