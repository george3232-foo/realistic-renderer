import json, pathlib, subprocess, sys, tempfile

with tempfile.TemporaryDirectory(prefix="probe-", dir=".") as d:
    p = pathlib.Path(d) / "probe.json"
    subprocess.run([sys.argv[1], "probe", "--out", p], check=True)
    data = json.loads(p.read_text())
    assert data["ok"] and data["live_objects"] == 0 and data["profile"] & 1
    assert data["timestamp_bits"] > 0 and len(data["gpu_ms"]) == 32 and min(data["gpu_ms"]) > 0
    assert len(data["ramp"]) == 5 and all(
        abs(x[2] - expected) <= 1 for x, expected in zip(data["ramp"], (0, 118, 188, 255, 255))
    )
    assert (
        subprocess.run(
            [sys.argv[1], "probe", "--expect", "deliberate rejection", "--out", p]
        ).returncode
        != 0
    )
    data = json.loads(p.read_text())
    assert not data["ok"] and "expected adapter" in data["error"]
