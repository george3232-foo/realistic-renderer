"""Replay the original courtyard in an isolated asset tree using the current build."""

from pathlib import Path
import hashlib, subprocess, json, shlex

root = Path(__file__).resolve().parents[2]
work = root / "runs/paris/v1-replay"
base = root / "runs/lookdev/v1/generated"
meta = json.loads((root / "evidence/visual/baseline/manifest.json").read_text())
bake = json.loads((base / "bake.json").read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


assert sha(base / "canal-court.glb") == bake["source"] == meta["asset_sha256"]
assert sha(base / "light.bin") == bake["light_sha256"]
(work / "assets").mkdir(exist_ok=True, parents=True)
for name, path in [
    ("shaders", root / "shaders"),
    ("spec", root / "spec"),
    ("assets/generated", base),
]:
    link = work / name
    if not link.exists():
        link.symlink_to(path, target_is_directory=True)
    assert link.resolve() == path

wrapper = work / "replay"
engine = root / "build/paris/rr"
wrapper.write_text(
    "#!/bin/sh\nexec " + shlex.quote(str(engine)) + ' "$@" --root ' + shlex.quote(str(work)) + "\n"
)
wrapper.chmod(0o755)
subprocess.run(
    ["python3", "tests/regression.py", "--bin", wrapper, "--out", work / "results"],
    cwd=root,
    check=True,
)
results = json.loads((work / "results/regression.json").read_text())
assert len(results) == 21 and all(v["identical"] for v in results.values())
for name in results:
    c = json.loads((work / f"results/{name}.json").read_text())
    assert c["baked"] and c["asset_sha256"] == bake["source"]
report = {
    "engine": sha(engine),
    "v1_scene": bake["source"],
    "v1_light": bake["light_sha256"],
    "device": meta["renderer"],
    "views": results,
}
(root / "evidence/paris/v1-replay.json").write_text(json.dumps(report, indent=2) + "\n")
