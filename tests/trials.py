#!/usr/bin/env python3
"""Alternating short, offscreen capacity trials; never eligible for release timing."""
import argparse, json, pathlib, subprocess, statistics

P = pathlib.Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument("--bin", default=P / "build/linux-release/rr")
p.add_argument("--out", default=P / "runs/trials", type=pathlib.Path)
p.add_argument("--frames", default=100, type=int)
p.add_argument("--pairs", default=3, type=int)
a = p.parse_args()
variants = {
    "fixed": [],
    "cull-off": ["--no-cull"],
    "individual": ["--no-instance"],
    "refresh": ["--refresh"],
    "prepass": ["--prepass"],
    "vertex-sky": ["--vertex-sky"],
    "planar": ["--planar"],
    "lod": ["--lod"],
    "trim": ["--trim", "1"],
    "dense-trees": ["--dense-trees"],
}
rows = {k: [] for k in variants}
order = []
for i in range(a.pairs):
    for key in (list(variants) if i % 2 == 0 else reversed(variants)):
        out = a.out / f"{i:02}-{key}"
        order.append(out.name)
        subprocess.run(
            [
                a.bin,
                "bench",
                "--out",
                out,
                "--hidden",
                "--warmup",
                "30",
                "--frames",
                str(a.frames),
                "--runs",
                "1",
                *variants[key],
            ],
            check=True,
            cwd=P,
            stdout=subprocess.DEVNULL,
        )
        s = json.loads((out / "summary.json").read_text())[0]
        assert s["missing_gpu"] == 0
        rows[key].append(
            {
                k: s[k]["p95"]
                for k in [
                    "gpu",
                    "cpu",
                    "loop",
                    "main_draws",
                    "main_triangles",
                    "draws",
                    "triangles",
                    "masked",
                    "shadow",
                    "opaque_sky",
                    "mirror",
                    "water_blend",
                    "output",
                ]
            }
            | dict(peak_bytes=s["memory"]["peak_bytes"])
        )
med = {
    k: {name: statistics.median(x[name] for x in group) for name in group[0]}
    for k, group in rows.items()
}
report = dict(frames=a.frames, pairs=a.pairs, order=order, median_of_p95=med, run_p95=rows)
(a.out / "trials.json").write_text(json.dumps(report, indent=2) + "\n")
for name, m in med.items():
    print(name, "%.3f %.3f %.0f %.0f" % (m["gpu"], m["cpu"], m["main_draws"], m["main_triangles"]))
