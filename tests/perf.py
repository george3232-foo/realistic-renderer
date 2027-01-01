"""Independent verification of the capacity CSV against the exact input contract."""

import csv, json, pathlib, hashlib, sys, math

P = pathlib.Path(__file__).resolve().parents[1]
spec = json.loads((P / "spec/targets.json").read_text())
cfg = spec["profiles"]["uhd720"]
ms = cfg["frame_ms"]
gate = spec["measurement"]
for file in sys.argv[1:]:
    path = pathlib.Path(file)
    device = json.loads((path / "device.json").read_text())
    runs = json.loads((path / "summary.json").read_text())
    assert (
        len(runs) == 3
        and device["capacity_candidate"]
        and device["warmup_frames"] == 900
        and device["memory"]["baked"]
    )
    assert (
        device["device"]["swap_interval"] == 0
        and device["device"]["drawable"] == cfg["output_px"]
        and cfg["expected_renderer_contains"] in device["device"]["renderer"]
    )
    for run in runs:
        rows = list(csv.DictReader((path / ("frames-%d.csv" % run["run"])).open()))
        assert len(rows) == 900
        col = lambda name: [float(s[name]) for s in rows]
        p = lambda key, q: sorted(col(key))[math.ceil(q * len(rows)) - 1]
        assert all(
            int(s["frame"]) == i and abs(float(s["pose_s"]) - i / 30) < 1e-6 for i, s in enumerate(rows)
        )
        assert max(col("mirrors")) == 0 and min(col("scale")) == max(col("scale")) == 1
        assert (
            sum(col("static_maps")) == 0 and sum(col("dynamic_maps")) == 60 and run["compilations"] == 0
        )
        assert (
            run["memory"]["peak_bytes"] <= cfg["memory_MiB"]["gpu_cap"] * 2**20
            and run["rss_bytes"] <= cfg["memory_MiB"]["peak_process_rss_cap"] * 2**20
        )
        for s in rows:
            total = sum(
                float(s[k + "_ms"])
                for k in ["shadow", "mirror", "opaque_sky", "masked", "water_blend", "output"]
            )
            assert abs(total - float(s["gpu_ms"])) < 5e-6
        assert min(col("gpu_ms")) > 0 and run["missing_gpu"] == 0
        for key in ["gpu", "loop"]:
            for q in [0.5, 0.95, 0.99]:
                assert abs(p(key + "_ms", q) - run[key]["p%d" % round(q * 100)]) < 1e-5
        elapsed = sum(col("loop_ms")) * 0.001 + run["drain_ms"] * 0.001
        fps = len(rows) / elapsed
        assert abs(fps - run["throughput_fps"]) < 0.001
        ok = (
            fps >= 30
            and p("loop_ms", 0.95) <= ms["p95"]
            and p("loop_ms", 0.99) <= ms["p99"]
            and max(col("loop_ms")) <= ms["max"]
            and p("active_ms", 0.95) <= ms["cpu_active_p95"]
            and p("gpu_ms", 0.95) <= ms["gpu_p95"]
        )
        assert ok == run["capacity_pass"]
        print(
            path,
            run["run"],
            ok,
            round(fps, 2),
            p("loop_ms", 0.95),
            p("gpu_ms", 0.95),
            max(col("main_draws")),
            max(col("main_triangles")),
        )
