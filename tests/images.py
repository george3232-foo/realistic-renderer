#!/usr/bin/env python3
"""GPU regression tests. A reviewed baseline is immutable; writes go to a named experiment."""
import argparse, json, os, subprocess, pathlib, hashlib, math, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw
from metrics import exr, display

P = pathlib.Path(__file__).resolve().parents[1]
a = argparse.ArgumentParser()
a.add_argument("--bin", type=pathlib.Path, default=P / "build/linux-release/rr")
a.add_argument("--out", type=pathlib.Path, default=P / "runs/visual")
a.add_argument("--case", choices=["material", "lighting", "pairs", "reference", "all"], default="all")
a.add_argument("--reference-spp", type=int, default=32)
a.add_argument("--gold", type=pathlib.Path)
a = a.parse_args()
a.bin = a.bin.resolve()
dest = a.out.resolve()
dest.mkdir(exist_ok=True, parents=True)
poses = {k: ["--time", str(t)] for k, t in zip("ABCDEF", [0, 10, 16, 19, 22, 30])} | {
    k: ["--pose", k] for k in ["pool", "edge", "hinge"]
}
results = {}
failures = []


def run(name, *flags, size=(1280, 720), mode="capture", env=None):
    cmd = [
        str(a.bin),
        mode,
        "--width",
        str(size[0]),
        "--height",
        str(size[1]),
        "--out",
        str(dest / name),
        *map(str, flags),
    ]
    subprocess.run(cmd, check=True, cwd=P, env=env, stdout=subprocess.DEVNULL)
    return np.asarray(Image.open(dest / (name + ".png")), dtype="i2")


def info(name):
    return json.loads((dest / (name + ".json")).read_text())


def record(k, ok, **facts):
    results[k] = dict(ok=bool(ok), **facts)
    print(k, ok, flush=True)
    if not ok:
        failures.append(k)
    (dest / (a.case + ".json")).write_text(
        json.dumps(results, indent=2, default=lambda v: v.item()) + "\n"
    )


def diff(k, first, second):
    delta = abs(first - second)
    d = delta.max(axis=2)
    i, j = np.unravel_index(d.argmax(), d.shape)
    box = (max(0, j - 64), max(0, i - 64), min(first.shape[1], j + 64), min(first.shape[0], i + 64))
    img = Image.fromarray(np.minimum(d * 10, 255).astype("u1"))
    img.save(dest / (k + "-heat.png"))
    if d.any():
        crops = [np.array(Image.fromarray(x.astype("u1")).crop(box)) for x in (first, second)]
        Image.fromarray(np.concatenate(crops, axis=1)).save(dest / (k + "-crop.png"))
    return dict(
        maximum=int(d.max()),
        pixels=int((d > 0).sum()),
        fraction=float((d > 0).mean()),
        mean_rgb=float(delta.mean()),
    )


def material():
    fixed = ["--scene", "cards", "--x", 0, "--y", 0, "--z", 3.4, "--yaw", 0, "--pitch", 0, "--bypass"]
    size = (960, 480)
    f = 240 / math.tan(math.radians(27.5))
    X = lambda x: int(480 + f * x / 3.38)
    Y = lambda y: int(240 - f * y / 3.38)
    c = run("steps", *fixed, "--debug", 10, "--exr", size=size)
    linear = exr(dest / "steps.exr")
    steps = [float(linear[Y(1), X(i), 0]) for i in range(-2, 3)]
    codes = [int(c[Y(1), X(i), 0]) for i in range(-2, 3)]
    record(
        "lambert_and_ramp",
        np.allclose(steps, [0, 0.18, 0.5, 1, 2], atol=0.001)
        and np.allclose(codes, [0, 118, 188, 255, 255], atol=1),
        linear=steps,
        srgb=codes,
    )
    # Read linear pixels. Sky values above one and opaque white both saturate the bypassed display.
    fractions = []
    for x in [-1.6, 0, 1.6]:
        row = linear[Y(0), X(x - 0.7) : X(x + 0.7), 0]
        fractions.append(float((row == 1.0).mean()))
    record(
        "authored_and_default_cutoffs",
        np.allclose(fractions, [0.75, 0.5, 0.25], atol=0.018),
        coverage=fractions,
    )
    n = run("seam", *fixed, "--debug", 3, "--exr", size=size)
    normal = exr(dest / "seam.exr")
    vectors = [normal[Y(-1), X(x)] * 2 - 1 for x in [-0.65, 0.65]]
    record(
        "mirrored_tangent",
        np.max(abs(vectors[0] - vectors[1])) < 0.012 and min(vectors[0]) > 0.43,
        normals=[v.tolist() for v in vectors],
    )
    fields = []
    for mode in [4, 5, 11]:
        run("chart-" + str(mode), "--scene", "chart", "--debug", mode, "--exr", size=(832, 468))
        fields.append(exr(dest / f"chart-{mode}.exr"))
    r, m, white = fields
    rough = [float(r[169, x, 0]) for x in [243, 321, 400, 478, 557]]
    metal = [float(m[y, 400, 0]) for y in [169, 251]]
    record(
        "metal_rough_progression",
        np.allclose(rough, [0.08, 0.30, 0.52, 0.74, 0.96], atol=0.012)
        and np.allclose(metal, [1, 0], atol=0.01),
        roughness=rough,
        metallic=metal,
    )
    spheres = white[132:285, 212:592]
    mask = (m[132:285, 212:592, 0] == 1) | (m[132:285, 212:592, 0] == 0)
    peak = float(spheres[mask].max())
    record("white_furnace", np.isfinite(white).all() and peak <= 1.01, peak=peak)
    lock = json.loads((P / "spec/dependencies.json").read_text())["sources"]
    for name in ["MetalRoughSpheres", "AlphaBlendModeTest", "NormalTangentMirrorTest", "chart"]:
        k = run(name, "--scene", name, "--spp", 4, size=(832, 468))
        j = info(name)
        record(
            name,
            k.std() > 12 and (name == "chart" or j["asset_sha256"] == lock[name]["sha256"]),
            sha256=j["asset_sha256"],
            triangles=j["main_tris"],
        )
    # Bad geometry must never reach an upload.
    (dest / "invalid.glb").write_bytes(b"glTF\x02\x00")
    err = subprocess.run([a.bin, "capture", "--scene", dest / "invalid.glb"], capture_output=True)
    record("malformed", err.returncode > 0 and b"GLB" in err.stderr)
    restricted = run(
        "restricted",
        "--planar",
        size=(640, 360),
        env=dict(os.environ, MESA_GL_VERSION_OVERRIDE="3.3", MESA_GLSL_VERSION_OVERRIDE="330"),
    )
    ordinary = run("ordinary", "--planar", size=(640, 360))
    record(
        "gl33", info("restricted")["version"].startswith("3.3") and np.array_equal(restricted, ordinary)
    )


def lighting():
    pole = [
        "--scene",
        "pole",
        "--receiver",
        "--x",
        0,
        "--y",
        3,
        "--z",
        0,
        "--pitch",
        -89.9,
        "--yaw",
        0,
        "--debug",
        8,
        "--bypass",
    ]
    shadow = run("pole", *pole, "--exr", size=(768, 768))
    linear = exr(dest / "pole.exr")[:, :, 0]
    pix = 3 * math.tan(math.radians(27.5)) / 384
    y, x = np.mgrid[0:768, 0:768]
    u = (x - 383.5) * pix
    v = (y - 383.5) * pix - 0.005236
    block = (linear < 0.5) & (u < -0.14) & (v < -0.1) & (u > -0.8) & (v > -0.65)
    ix = np.argmin(np.where(block, u * 0.8 + v * 0.6, 20))
    tip = np.array([u.flat[ix] + 0.029, v.flat[ix] + 0.029])
    error = float(np.linalg.norm(tip - [-0.6, -0.45]))
    record(
        "pole_tip", error < 2 * 24 / 1024, measured_xz=tip.tolist(), error_texels=error / (24 / 1024)
    )
    at = lambda x, z: float(linear[int(383.5 + (z + 0.005236) / pix), int(383.5 + x / pix)])
    vals = [at(-1.33, 0.776), at(-1.05, 0.77), at(-0.057, -0.044), at(0.98, -0.37)]
    record(
        "thin_wall_gap_contact_slope",
        vals[0] > 0.6 and vals[1] < 0.4 and vals[2] < 0.5 and vals[3] > 0.6,
        sunlight=vals,
    )
    fixed = ["--x", 0, "--y", 1.65, "--z", 5.55, "--yaw", 0, "--pitch", -22]
    dark = run("reflection", *fixed, "--planar")
    bright = run("beacon", *fixed, "--planar", "--beacon")
    control = run("dry", *fixed)
    unseen = run("unseen", *fixed, "--beacon")
    mask = diff("reflection", dark, bright)
    record(
        "offscreen_reflection",
        np.array_equal(control, unseen) and mask["pixels"] > 100 and mask["maximum"] > 30,
        planar=mask,
        direct_pixels=int(np.any(control != unseen, axis=2).sum()),
    )
    base = run("sun", "--debug", 8)
    flat = run("unshadowed", "--debug", 8, "--no-shadow")
    lit = run("lit", "--exr")
    light = exr(dest / "lit.exr")
    shade = float(light[222:294, 368:427].mean())
    floor = float(light[661:681, 140:192].mean())
    diffsun = diff("sun", base, flat)
    record(
        "lit_floor_and_shelter",
        floor > 0.015 and shade > 0.005 and diffsun["pixels"] > 20000,
        wall=shade,
        floor=floor,
        shadow_mask=diffsun,
    )
    # From behind, the door opens into direct light. Test the moving caster independently of its color.
    for name in ["inside", "soffit", "west"]:
        run(name, "--pose", name, "--planar", "--spp", 4)
    images = []
    for angle in [0, 45, 90]:
        run(f"door-{angle}", "--angle", angle, "--time", 16, "--spp", 4)
        images.append(
            run(
                f"door-mask-{angle}",
                "--x",
                2,
                "--y",
                2.65,
                "--z",
                -10.7,
                "--pitch",
                -43,
                "--yaw",
                -137,
                "--debug",
                8,
                "--angle",
                angle,
            )
        )
    masks = [diff("motion" + str(i), images[i], images[i + 1])["pixels"] for i in range(2)]
    record(
        "door_updates",
        min(masks) > 100 and [info(f"door-mask-{i}")["dynamic_map"] for i in [0, 45, 90]] == [0, 1, 1],
        changed_pixels=masks,
    )


def pairs():
    for name, pose in poses.items():
        args = [*pose, "--planar"]
        standard = run(name, *args)
        nocull = run(name + "-unculled", *args, "--no-cull")
        refresh = run(name + "-refreshed", *args, "--refresh")
        diffs = {
            k: diff(name + k, standard, image) for k, image in [("cull", nocull), ("shadow", refresh)]
        }
        record(
            "stable_" + name,
            all(v["pixels"] == 0 for v in diffs.values())
            and info(name + "-refreshed")["static_maps"] == 2,
            changes=diffs,
        )
        if a.gold:
            approved = np.asarray(Image.open(a.gold / (name + ".png")), dtype="i2")
            d = diff("gold" + name, standard, approved)
            record("baseline_" + name, d["pixels"] == 0, delta=d)
    for flag in ["no-instance", "lod", "prepass", "vertex-sky", "trim", "probe", "dense-trees"]:
        opt = [] if flag == "probe" else ["--planar", "--" + flag]
        opt += ["1"] if flag == "trim" else []
        test = run("trial-" + flag, *opt)
        ref = np.asarray(Image.open(dest / "A.png"), dtype="i2")
        facts = diff("ab-" + flag, ref, test)
        record(
            "trial_" + flag,
            not facts["pixels"] if flag == "no-instance" else True,
            identical=not facts["pixels"],
            differences=facts,
            work={
                k: info("trial-" + flag)[k]
                for k in ["coarse", "main_draws", "main_tris", "peak_bytes", "all_draws"]
            },
        )


def reference():
    for name, pose in poses.items():
        ref = run("ref-" + name, *pose, "--spp", a.reference_spp, size=(640, 360), mode="reference")
        raster = run("gl-" + name, *pose, "--planar", "--spp", 8, "--exr", size=(640, 360))
        n = diff("path-" + name, ref, raster)
        v = exr(dest / f"ref-{name}.exr")
        q = exr(dest / f"gl-{name}.exr")
        d = abs(v - q)
        record(
            "guide_" + name,
            np.isfinite(d).all(),
            display=n,
            linear_mae=float(d.mean()),
            linear_peak_error=float(d.max()),
            samples=a.reference_spp,
        )


for section in [material, lighting, pairs, reference]:
    if a.case in ["all", section.__name__]:
        section()
if failures:
    sys.exit("Failed: " + ", ".join(failures))
