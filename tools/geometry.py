"""Minimal determinate GLB authoring for rigid, indexed, instanced surfaces, Y-up in metres."""

import numpy as np
import math, struct, json, pathlib, hashlib
from math import sin, cos, pi, sqrt
from finishes import surface, branches
from materials import texture_set, leaf_maps, crown_map

OUT = pathlib.Path(__file__).resolve().parents[1] / "assets/generated"
OUT.mkdir(exist_ok=True, parents=True)
A = 2048


def unit(v):
    return v / max(np.linalg.norm(v), 1e-10)


class Build:
    def __init__(self, detailed=False):
        self.detailed = detailed
        self.j = {
            "asset": {"version": "2.0", "generator": "Canal Court / 1"},
            "scene": 0,
            "scenes": [{"nodes": []}],
            **{
                x: []
                for x in [
                    "bufferViews",
                    "accessors",
                    "materials",
                    "images",
                    "textures",
                    "meshes",
                    "nodes",
                ]
            },
        }
        self.materials = {}
        self.finishes = {}
        self.binary = bytearray()
        self.groups = {}
        self.charts = []
        self.instances = {}
        self.objects = []

    def view(self, b):
        self.binary += bytes(-len(self.binary) % 4)
        arr = self.j["bufferViews"]
        arr.append(dict(buffer=0, byteOffset=len(self.binary), byteLength=len(b)))
        self.binary += b
        return len(arr) - 1

    def texture(self, raw):
        n = len(self.j["images"])
        self.j["images"].append(dict(bufferView=self.view(raw), mimeType="image/png"))
        self.j["textures"].append({"source": n})
        return {"index": n}

    def mat(self, name, rgb, rough=0.78, metal=0, finish=None, emission=None, masked=False, alpha=1):
        p = dict(baseColorFactor=[*rgb, alpha], roughnessFactor=rough, metallicFactor=metal)
        m = dict(name=name, pbrMetallicRoughness=p)
        if finish:
            if finish not in self.finishes:
                if self.detailed:
                    edge = (
                        1024
                        if finish in ("mosaic", "stone", "tile", "stucco", "paint", "wood", "relief")
                        else 512
                    )
                    maps = (
                        [
                            (
                                crown_map(finish == "canopy")
                                if finish in ("canopy", "spray")
                                else leaf_maps(finish)
                            )
                        ]
                        if masked
                        else texture_set(finish, edge)
                    )
                else:
                    maps = (
                        [branches(finish == "flower")]
                        if masked
                        else surface(finish, 1024 if finish == "tile" else 512)
                    )
                self.finishes[finish] = list(map(self.texture, maps))
            maps = self.finishes[finish]
            p["baseColorTexture"] = maps[0]
            if not masked:
                m["normalTexture"] = {**maps[1], "scale": 0.8}
                p["metallicRoughnessTexture"] = maps[2]
                if self.detailed:
                    m["occlusionTexture"] = {**maps[2], "strength": 0.84}
        if emission:
            m["emissiveFactor"] = emission
        if masked:
            m.update(doubleSided=True, alphaMode="MASK", alphaCutoff=0.44)
        if alpha < 1:
            m.update(doubleSided=True, alphaMode="BLEND")
        self.materials[name] = len(self.j["materials"])
        self.j["materials"].append(m)

    def group(self, name, mat):
        return self.groups.setdefault((name, mat), [[], []])

    def instance(self, name, xyz, yaw=0, scale=(1, 1, 1)):
        self.instances.setdefault(name, []).append(
            dict(
                translation=list(xyz), rotation=[0, sin(yaw / 2), 0, cos(yaw / 2)], scale=list(scale)
            )
        )

    def face(self, points, mat, group="court", scale=1, uv=None, normal=None, bake=False, color=1):
        p = np.array(points, dtype=float)
        u = p[1] - p[0]
        v = p[-1] - p[0]
        n = unit(np.cross(u, v))
        w = np.linalg.norm(u)
        h = np.linalg.norm(v)
        if uv is None:
            seed = (np.sin(np.dot(p[0], [42.68, 14.18, 5.37])) * 1209.088) % 1 if self.detailed else 0
            dx, dy = (
                (seed, (seed * 3.47) % 1)
                if mat not in ("zellige", "relief", "inlay", "water", "bed", "tile")
                else (0, 0)
            )
            uv = [
                (dx, dy),
                (dx + w / scale, dy),
                (dx + w / scale, dy + h / scale),
                (dx, dy + h / scale),
            ]
        verts, ids = self.group(group, mat)
        k = len(verts)
        ids.extend([k, k + 1, k + 2])
        if len(p) == 4:
            ids.extend([k, k + 2, k + 3])
        tangent = unit(u)
        sign = 1
        if uv[1][0] < uv[0][0]:
            tangent = -tangent
            sign = -1
        if uv[-1][1] < uv[0][1]:
            sign *= -1
        for i, a in enumerate(p):
            nor = n if normal is None else normal[i]
            t = unit(tangent - np.dot(tangent, nor) * np.array(nor))
            verts.append(
                [
                    *a,
                    *nor,
                    *t,
                    sign,
                    *uv[i],
                    -1,
                    -1,
                    *([color] * 3 if np.isscalar(color) else color),
                    1,
                ]
            )
        if bake:
            self.charts.append((max(2, round(32 * w)), max(2, round(32 * h)), verts, k))

    def box(self, center, size, mat, group="court", scale=1, bake=False, color=1, faces=range(6)):
        c = np.array(center)
        axes = np.diag(np.array(size) * 0.5)
        for i in faces:
            k = i // 2
            s = 1 if i % 2 == 0 else -1
            o = c + axes[k] * s
            u = axes[(k + 1) % 3] * s
            v = axes[(k + 2) % 3]
            if k == 0:
                u, v = -v, u
            if k == 1:
                u, v = v, -u
            pts = [o - u - v, o + u - v, o + u + v, o - u + v]
            self.face(pts, mat, group, scale, bake=bake, color=color)

    def lathe(self, profile, mat, group="court", n=24, offset=(0, 0, 0), color=1):
        def pt(p, a):
            return np.array([p[0] * cos(a), p[1], p[0] * sin(a)]) + offset

        for low, high in zip(profile, profile[1:]):
            for k in range(n):
                a = k * 2 * pi / n
                b = (k + 1) * 2 * pi / n
                nr = lambda t: unit(
                    np.array(
                        [(high[1] - low[1]) * cos(t), low[0] - high[0], (high[1] - low[1]) * sin(t)]
                    )
                )
                self.face(
                    [pt(low, b), pt(low, a), pt(high, a), pt(high, b)],
                    mat,
                    group,
                    normal=[nr(b), nr(a), nr(a), nr(b)],
                    color=color,
                )

    def ball(self, center, r, mat, group="court", n=16):
        start = len(self.group(group, mat)[0])
        self.lathe(
            [(max(0.0001, cos(t) * r), r * sin(t)) for t in np.linspace(-pi / 2, pi / 2, n + 1)],
            mat,
            group,
            n * 2,
            center,
        )
        for vertex in self.group(group, mat)[0][start:]:
            n = unit(np.array(vertex[:3]) - center)
            t = unit(np.cross(n, [0, 1, 0]))
            vertex[3:9] = [*n, *t]

    def export(self, name):
        x = y = row = 0
        for w, h, verts, k, *mapping in sorted(self.charts, key=lambda a: -a[1]):
            if x + w + 6 > A:
                y += row
                x = row = 0
            assert y + h + 6 < A, (x, y, w, h)
            uv = mapping[0] if mapping else [(0, 0), (1, 0), (1, 1), (0, 1)]
            for i, (u, v) in enumerate(uv):
                verts[k + i][12:14] = [(x + 3 + u * w) / A, (y + 3 + v * h) / A]
            x += w + 6
            row = max(row, h + 6)

        def accessor(data):
            n = len(data)
            cols = data.shape[1] if data.ndim > 1 else 1
            typ = 5126 if cols > 1 else (5123 if data.max() < 65536 else 5125)
            a = np.ascontiguousarray(data, dtype={5126: "<f4", 5123: "<u2", 5125: "<u4"}[typ])
            ass = self.j["accessors"]
            ass.append(
                dict(
                    bufferView=self.view(a.tobytes()),
                    componentType=typ,
                    count=n,
                    type="VEC" + str(cols) if cols > 1 else "SCALAR",
                    min=a.reshape(n, -1).min(axis=0).tolist(),
                    max=a.reshape(n, -1).max(axis=0).tolist(),
                )
            )
            return len(ass) - 1

        for (g, m), (v, indices) in self.groups.items():
            a = np.array(v)
            attrs = {
                key: accessor(a[:, l:r])
                for key, l, r in [
                    ("POSITION", 0, 3),
                    ("NORMAL", 3, 6),
                    ("TANGENT", 6, 10),
                    ("TEXCOORD_0", 10, 12),
                    ("TEXCOORD_1", 12, 14),
                    ("COLOR_0", 14, 18),
                ]
            }
            idx = len(self.j["meshes"])
            self.j["meshes"].append(
                dict(
                    name=g + "_" + m,
                    primitives=[
                        dict(
                            attributes=attrs,
                            indices=accessor(np.array(indices)),
                            material=self.materials[m],
                        )
                    ],
                )
            )
            for n, tr in enumerate(self.instances.get(g, [{}])):
                self.j["scenes"][0]["nodes"].append(len(self.j["nodes"]))
                self.j["nodes"].append(dict(name=f"{g}_{m}_{n}", mesh=idx, **tr))
        for key in ("textures", "images"):
            if not self.j[key]:
                del self.j[key]
        self.binary += bytes(-len(self.binary) % 4)
        self.j["buffers"] = [dict(byteLength=len(self.binary))]
        js = json.dumps(self.j, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        blob = (
            struct.pack("<4s4I", b"glTF", 2, len(js) + len(self.binary) + 28, len(js), 0x4E4F534A)
            + js
            + struct.pack("<II", len(self.binary), 0x004E4942)
            + self.binary
        )
        (OUT / (name + ".glb")).write_bytes(blob)
        manifest = dict(
            name=name,
            sha256=hashlib.sha256(blob).hexdigest(),
            atlas_size=A,
            charts=len(self.charts),
            rows=y + row,
            meshes=len(self.groups),
            instances={k: len(v) for k, v in self.instances.items()},
            objects=self.objects,
        )
        (OUT / (name + ".json")).write_text(json.dumps(manifest, indent=2) + "\n")
        print(manifest | dict(objects=len(self.objects)), flush=True)


def chart():
    b = Build()
    for i in range(5):
        c = [0, 0.18, 0.5, 1, 2][i]
        b.mat("ramp" + str(i), [min(1, c)] * 3, emission=[max(0, c - 1)] * 3)
        b.box((i * 1.25 - 2.5, -1.7, 0), (1.2, 0.4, 0.1), "ramp" + str(i))
        for row in range(2):
            m = f"grey{row}{i}"
            b.mat(m, ([0.48, 0.48, 0.48] if not row else [0.91, 0.69, 0.32]), 0.08 + 0.22 * i, row)
            b.ball((i * 1.25 - 2.5, row * 1.3 - 0.64, 0), 0.57, m, n=28)
    b.mat("stone", [0.7, 0.7, 0.7], 0.55, finish="stone")
    b.box((-3.8, 0, 0), (1, 1, 1), "stone")
    b.mat("leaf", [1, 1, 1], finish="leaf", masked=True)
    b.face(
        [(3.2, -0.7, 0), (4.4, -0.7, 0), (4.4, 0.7, 0), (3.2, 0.7, 0)],
        "leaf",
        uv=[(0, 1), (1, 1), (1, 0), (0, 0)],
    )
    b.export("chart")


if __name__ == "__main__":
    chart()
