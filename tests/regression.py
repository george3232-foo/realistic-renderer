#!/usr/bin/env python3
"""Check same-driver pixel equality using lossless PNG snapshots and immutable hashes."""
from pathlib import Path
import hashlib, json, argparse, subprocess, tempfile
from PIL import Image, ImageChops

P = Path(__file__).resolve().parents[1]
a = argparse.ArgumentParser()
a.add_argument("--bin", type=Path, default=P / "build/linux-release/rr")
a.add_argument("--gold", type=Path, default=P / "evidence/visual/baseline")
a.add_argument("--out", type=Path, default=P / "runs/regression")
a = a.parse_args()
a.out.mkdir(exist_ok=True, parents=True)
meta = json.loads((a.gold / "manifest.json").read_text())
results = {}
fail = []
for key, info in meta["views"].items():
    gold = a.gold / (key + ".png")
    assert hashlib.sha256(gold.read_bytes()).hexdigest() == info["sha256"]
    prefix = a.out / key
    subprocess.run(
        [a.bin, "capture", "--out", prefix, *info["args"]], cwd=P, check=True, stdout=subprocess.DEVNULL
    )
    current = json.loads(prefix.with_suffix(".json").read_text())
    assert (
        current["device"] == meta["renderer"] and current["version"] == meta["version"]
    ), "different driver; preserve baseline"
    expected = Image.open(gold)
    actual = Image.open(prefix.with_suffix(".png"))
    diff = ImageChops.difference(expected, actual)
    bounds = diff.getbbox()
    results[key] = {"identical": bounds is None, "box": bounds}
    if bounds:
        diff.save(a.out / (key + "-diff.png"))
        fail.append(key)
(a.out / "regression.json").write_text(json.dumps(results, indent=2) + "\n")
print(len(results), "compared;", len(fail), "different")
assert not fail, fail
