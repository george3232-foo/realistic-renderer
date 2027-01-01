#!/usr/bin/env python3
"""Measure GLB geometry and collision clearances, independently of the C++ controller."""
import json, pathlib, struct, numpy as np, argparse

P = pathlib.Path(__file__).resolve().parents[1]
A = P / "assets/generated"


def scene(path):
    data = path.read_bytes()
    (n,) = struct.unpack_from("<I", data, 12)
    j = json.loads(data[20 : 20 + n])
    offset = 28 + n

    def read(key):
        a = j["accessors"][key]
        v = j["bufferViews"][a["bufferView"]]
        ty = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
        return np.frombuffer(
            data, ty, offset=offset + v["byteOffset"], count=v["byteLength"] // np.dtype(ty).itemsize
        ).reshape(a["count"], -1)

    for node in j["nodes"]:
        m = j["meshes"][node["mesh"]]
        primitive = m["primitives"][0]
        vertices = read(primitive["attributes"]["POSITION"]).astype(float)
        indices = read(primitive["indices"]).ravel()
        assert indices.max() < len(vertices) and np.isfinite(vertices).all()
        scale = node.get("scale", [1] * 3)
        loc = node.get("translation", [0] * 3)
        _, s, _, c = node.get("rotation", [0, 0, 0, 1])
        rot = np.array([[1 - 2 * s * s, 0, 2 * s * c], [0, 1, 0], [-2 * s * c, 0, 1 - 2 * s * s]])
        yield m["name"], vertices * scale @ rot.T + loc, indices, read(
            primitive["attributes"]["TEXCOORD_0"]
        )


def run():
    objects = list(scene(A / "canal-court.glb"))
    spec = json.loads((P / "spec/targets.json").read_text())
    art = json.loads((A / "canal-court.json").read_text())
    counts = art["instances"]
    assert counts["crown"] == 120 and counts["rail"] == 48 and counts["pot"] == 24
    vertices = lambda name: np.concatenate([v for m, v, _, _ in objects if m.startswith(name)])
    water = vertices("court_water")
    assert (
        np.allclose(water[:, 1], -0.07)
        and np.allclose(water.min(axis=0), [-3, -0.07, -3])
        and np.allclose(water.max(axis=0), [3, -0.07, 3])
    )
    # The paving is the union of eight upward-facing triangles. Intersect every pot footprint sample.
    floor = np.concatenate([v[i].reshape(-1, 3, 3) for m, v, i, _ in objects if m == "court_tile"])
    gaps = []
    for m, v, _, _ in objects:
        if m != "pot_clay":
            continue
        low = v[np.isclose(v[:, 1], v[:, 1].min())]
        points = np.vstack([low, low.mean(axis=0)])
        for pt in points:
            hit = []
            for a, b, c in floor:
                u, w = np.linalg.solve(np.array([b - a, c - a]).T[[0, 2]], (pt - a)[[0, 2]])
                if u >= -1e-6 and w >= -1e-6 and u + w <= 1.000001:
                    hit.append(a[1] + u * (b[1] - a[1]) + w * (c[1] - a[1]))
            assert hit
            gaps.append(abs(pt[1] - max(hit)))
    assert gaps and max(gaps) < 0.002
    door = vertices("door_")
    hinge = np.array([-0.99, 0, -8])
    d = door - hinge
    angles = np.linspace(0, np.pi / 2, 361)
    clear = []
    uv_error = []
    for angle in angles:
        c, s = np.cos(angle), np.sin(angle)
        rot = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        q = d @ rot.T + hinge
        clear.append(
            [
                q[:, 0].min() + 1,
                1 - q[:, 0].max(),
                q[:, 1].min(),
                2.4 - q[:, 1].max(),
                q[:, 2].min() + 12,
            ]
        )
        uv_error.append(abs((q - hinge) @ rot - d).max())
    clear = np.array(clear)
    assert clear.min() > 0.009 and max(uv_error) < 1e-12
    # Continuous X bound for any angle (including hardware). Rows are the actual authored points.
    radial = 1.99 - np.linalg.norm(d[:, [0, 2]], axis=1).max()
    assert radial > 0.009
    keys = np.array(spec["replay"]["keyframes"])
    times = np.linspace(0, 30, 3601)
    points = np.stack([np.interp(times, keys[:, 0], keys[:, i]) for i in (1, 2)], axis=1)
    minimum = 1e9
    closest = ""
    where = None
    for obj in art["objects"]:
        g = (
            np.linalg.norm(
                np.maximum(
                    abs(points - [obj["x"], obj["z"]]) - np.array([obj["w"], obj["d"]]) * 0.5, 0
                ),
                axis=1,
            )
            - 0.25
        )
        if g.min() < minimum:
            minimum = g.min()
            closest = obj["name"]
            where = times[g.argmin()]
    # Distance is 1-Lipschitz. Subtract travel over half a sampling interval to certify between samples.
    speed = np.linalg.norm(np.diff(points, axis=0), axis=1).max() * 120
    bound = minimum - speed / 240
    assert bound > 0.4 and points[:, 1].min() - 0.25 > door[:, 2].max()
    # The 6 portico shaft prisms are measured at both height extremes in the baked mesh.
    columns = []
    ivory = vertices("court_ivory")
    for x in spec["scene"]["site"]["columns_x_m"]:
        c = ivory[
            np.isclose(np.abs(ivory[:, 0] - x), 0.2, atol=0.00001)
            & np.isclose(np.abs(ivory[:, 2] + 4.8), 0.2, atol=0.00001)
        ]
        assert len(c) and np.allclose([c[:, 1].min(), c[:, 1].max()], [0, 3.6])
        columns.append(float(x))
    return dict(
        court_sha256=art["sha256"],
        instances=counts,
        water_height=float(water[0, 1]),
        column_centres=columns,
        support_points=len(gaps),
        worst_support_gap_mm=max(gaps) * 1000,
        door_sample_count=len(clear),
        minimum_jamb_mm=1000 * clear[:, :2].min(),
        right_jamb_worst_deg=angles[clear[:, 1].argmin()] * 180 / np.pi,
        continuous_radial_margin_mm=1000 * radial,
        sill_mm=1000 * clear[:, 2].min(),
        lintel_mm=1000 * clear[:, 3].min(),
        rear_gap_m=clear[:, 4].min(),
        door_local_roundtrip_m=max(uv_error),
        route_samples=len(times),
        nearest=closest,
        nearest_time_s=where,
        min_clearance_m=minimum,
        continuous_clearance_bound_m=bound,
        max_speed_mps=speed,
    )


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
    dest = P / "evidence/visual/clearances.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2) + "\n")
