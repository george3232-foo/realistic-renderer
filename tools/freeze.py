#!/usr/bin/env python3
"""Freeze a fresh named set after review. Refuse to replace an existing reference."""
import argparse, hashlib, json, pathlib, shutil
import numpy as np
from PIL import Image

P = pathlib.Path(__file__).resolve().parents[1]
a = argparse.ArgumentParser()
a.add_argument("--from-pairs", type=pathlib.Path, required=True)
a.add_argument("--from-settle", type=pathlib.Path, required=True)
a.add_argument("--destination", type=pathlib.Path, required=True)
a.add_argument("--reason", required=True)
a = a.parse_args()
paired = a.from_pairs
settled = a.from_settle
dest = a.destination
assert not dest.exists(), "choose a fresh reference directory"
read = lambda p: json.loads(p.read_text())
hashf = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
summary = read(paired / "pairs.json")
checks = read(settled / "checks.json")
assert checks["pass"] and all(v["ok"] for v in summary.values())
dest.mkdir(parents=True)
first = read(paired / "A.json")
metadata = {
    "renderer": first["device"],
    "version": first["version"],
    "asset_sha256": first["asset_sha256"],
    "reason": a.reason,
    "sha256_shaders": {f.name: hashf(f) for f in sorted((P / "shaders").glob("*"))},
    "views": {},
}


def add(key, file, argv):
    im = Image.open(file)
    assert im.size == (1280, 720)
    im.verify()
    sha = hashf(file)
    shutil.copyfile(file, dest / (key + ".png"))
    metadata["views"][key] = dict(sha256=sha, args=argv)


for k, t in zip("ABCDEF", [0, 10, 16, 19, 22, 30]):
    args = ["--time", str(t)]
    add(k, paired / (k + ".png"), args + ["--planar"])
    add(k + "-walk", settled / (k + "-walk.png"), args)
    add(k + "-rest", settled / (k + ".png"), args + ["--spp", "8", "--planar"])
for pose in ["pool", "edge", "hinge"]:
    add(pose, paired / (pose + ".png"), ["--planar", "--pose", pose])
(dest / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n")
print("New references:", len(metadata["views"]))
