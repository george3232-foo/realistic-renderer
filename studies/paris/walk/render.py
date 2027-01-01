"""Render and mux a walking sample using the installed native Paris viewer's film path."""

import json, math, os, subprocess, tempfile, wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / "evidence/paris/walk"
DEST = ROOT / "dist/paris/Paris-Walk.mp4"
FPS, LENGTH, RATE = 30, 12, 48000
WIDTH, HEIGHT = 960, 1440
COUNT = LENGTH * FPS


def shot():
    # Integrate the velocity envelope at 120 Hz. Use distance in metres as the
    # independent variable of each footfall, including the start and stop.
    t = np.arange(LENGTH * 120 + 1) / 120

    def ease(q):
        q = np.clip(q, 0, 1)
        return q * q * (3 - 2 * q)

    effort = ease((t - 0.22) / 0.89) * ease((LENGTH - t - 0.35) / 0.97)
    speed = 1.48 * effort
    s = np.r_[0, np.cumsum((speed[1:] + speed[:-1]) / 240)]
    phase = (s / 0.728 - 0.5) * np.pi
    d = s / math.hypot(1, 0.121)
    x = d * 0.121 + effort * 0.022 * np.sin(phase)
    z = -d
    yaw = (
        -0.17 * ease(t / 3)
        + 1.09 * ease((t - 2) / 4)
        - 0.68 * ease((t - 7) / 4)
        + 0.055 * np.sin(phase - 0.7) * effort
    )
    pitch = 16.541617 - 3.55 * ease((t - 0.6) / 5.4) + 2.34 * ease((t - 6.6) / 4.9)
    pitch += effort * (
        -0.096 * np.cos(2 * phase - 0.42) + 0.019 * np.sin(4 * phase)
    ) + 0.018 * np.sin(t * 1.55)
    assert np.min(0.89 + 0.121 * d - x - 0.38 * ease((d - 6) / 4)) > 0.25
    lateral = (1.72 + 0.121 * d - x) / math.hypot(1, 0.121)
    assert np.all((lateral > 0.5) & (lateral < 2.12))
    keys = np.column_stack([t, x, z, yaw, pitch]).round(7).tolist()
    strikes = np.interp(np.arange(0.364, s[-1], 0.728), s, t)
    data = {
        "duration_s": LENGTH,
        "frames": COUNT,
        "fps": FPS,
        "speed_m_s": float(speed.max()),
        "length_m": round(float(s[-1]), 4),
        "eye_height_m": 1.65,
        "step_times_s": strikes.round(6).tolist(),
    }
    return {"replay": {"keyframes": keys}}, data


def sound(path, data):
    # Original noise-based pavement heel, toe and scuff layers, with a quiet
    # outdoor bed. No downloaded recordings, music or external sound banks.
    rng = np.random.default_rng(7104)

    def noise(n, lo, hi):
        x = sosfilt(
            butter(2, [lo, hi], btype="bandpass", fs=RATE, output="sos"), rng.normal(size=n)
        )
        return x / x.std()

    N = LENGTH * RATE
    ambient = noise(N, 55, 305) * 0.0037 + noise(N, 280, 1300) * 0.0019
    sound = np.stack([ambient + noise(N, 350, 3200) * 0.0014 for _ in range(2)], axis=1)
    for j, when in enumerate(data["step_times_s"]):
        start = round(when * RATE)
        n = min(round(0.35 * RATE), N - start)
        t = np.arange(n) / RATE

        def burst(delay, attack, tail):
            u = np.maximum(0, t - delay)
            return (1 - np.exp(-u / attack)) * np.exp(-u / tail)

        sole = noise(n, 82, rng.uniform(180, 250)) * 0.108 * burst(0, 0.0016, 0.042)
        sole += noise(n, 370, 1400) * 0.031 * burst(0.001, 0.0011, 0.022)
        sole += noise(n, 160, 410) * 0.041 * burst(0.055, 0.007, 0.044)
        sole += noise(n, 980, 5100) * 0.014 * burst(0.067, 0.012, 0.056)
        pan = 0.115 * (-1) ** j
        sound[start : start + n] += (
            sole[:, None] * np.array([1 + pan, 1 - pan]) * rng.uniform(0.82, 1.15)
        )
    f = np.minimum(np.arange(N), np.arange(N)[::-1]) / (0.16 * RATE)
    sound *= np.minimum(1, f[:, None])
    sound *= 0.68 / abs(sound).max()
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, RATE, 0, "NONE", "NONE"))
        out.writeframes(np.rint(sound * 32767).astype("<i2").tobytes())


def main():
    E.mkdir(parents=True, exist_ok=True)
    DEST.parent.mkdir(parents=True, exist_ok=True)
    route, data = shot()
    (E / "route.json").write_text(json.dumps(route) + "\n")
    with tempfile.TemporaryDirectory(prefix="paris-walk-", dir=E) as name:
        group = Path(name)
        (group / "spec").mkdir()
        for rel in ("assets", "shaders", "spec/targets.json"):
            (group / rel).symlink_to(ROOT / rel)
        (group / "spec/paris.json").symlink_to(E / "route.json")
        sound(group / "steps.wav", data)
        render = [
            ROOT / "build/paris/rr",
            "film",
            "--preview",
            "--root",
            group,
            "--scene",
            "paris",
            "--prepass",
            "--optics",
            "--width",
            str(WIDTH),
            "--height",
            str(HEIGHT),
            "--fps",
            str(FPS),
            "--frames",
            str(COUNT),
            "--spp",
            "8",
            "--shutter",
            "150",
            "--aperture",
            ".006",
            "--focus",
            "80",
        ]
        enc = [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            f"{WIDTH}x{HEIGHT}",
            "-framerate",
            str(FPS),
            "-i",
            "pipe:0",
            "-i",
            group / "steps.wav",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "3",
            "-crf",
            "15",
            "-vf",
            "scale=out_color_matrix=bt709,format=yuv420p",
            "-colorspace",
            "bt709",
            "-color_trc",
            "iec61966-2-1",
            "-color_primaries",
            "bt709",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            group / "view.mp4",
        ]
        with subprocess.Popen(render, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as rr:
            try:
                subprocess.run(enc, stdin=rr.stdout, check=True)
            finally:
                rr.stdout.close()
            log = rr.stderr.read().decode()
            assert rr.wait() == 0, log
        data["native"] = json.loads(log.strip().splitlines()[-1])
        assert data["native"]["rendered"] == COUNT
        assert data["native"]["gpu_bytes_including_pbos"] < 320 * 1024**2
        os.replace(group / "view.mp4", DEST)
        (E / "film.json").write_text(json.dumps(data, indent=2) + "\n")
        print(DEST, data["native"])


if __name__ == "__main__":
    main()
