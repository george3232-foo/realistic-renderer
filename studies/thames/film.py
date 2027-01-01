"""Native Canal Court film and original river foley. No source footage required."""

from pathlib import Path
import json, os, shutil, subprocess, tempfile, time, wave
import numpy as np
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "dist/thames"
E = ROOT / "evidence/thames"
FPS = 30
FRAMES = 1048
RATE = 48000
W = 1920
H = 1080


def foley(path):
    size = FRAMES * RATE // FPS
    rng = np.random.default_rng(1931)
    t = np.arange(size) / RATE
    phase = t % (524 / FPS)

    def spot(start, spread):
        return np.exp(-0.5 * ((phase - start) / spread) ** 2)

    def noise(n, low, high):
        a = sosfilt(
            butter(2, [low, high], btype="bandpass", fs=RATE, output="sos"), rng.normal(size=n)
        )
        return a / a.std()

    vault = spot(4.72, 0.684) * (t < 17) + spot(10.8, 0.83)
    rush = (
        spot(2.2, 1.3) + 0.66 * spot(5.13, 0.81) + 0.64 * spot(11.83, 1.1) + 0.36 * spot(13.3, 0.7)
    )
    sound = np.zeros((size, 2))
    # Wind, reverberant wash under the spans, and irregular wavelets.
    bed = noise(size, 69, 295) * (0.028 + 0.029 * vault + 0.015 * spot(8.32, 1.3))
    for ch in [0, 1]:
        sound[:, ch] = (
            bed + 0.013 * noise(size, 130, 593) + (0.016 + rush * 0.016) * noise(size, 340, 1741)
        )
        sound[:, ch] += 0.0054 * noise(size, 1523, 4956) * (1 - 0.64 * vault)
        for i in range(219):
            k = int(rng.uniform(0, size - 0.51 * RATE))
            n = int(RATE * rng.uniform(0.046, 0.47))
            env = np.arange(n) / n
            env = np.sin(env * np.pi) ** 2 * np.exp(-env * 1.31)
            sound[k : k + n, ch] += (
                env
                * noise(n, 523, rng.uniform(1100, 4931))
                * (0.012 + 0.036 * rush[k])
                * rng.uniform(0.52, 1.24)
            )
    # Timber and stone impacts at the building site, then hoofbeats on the finished deck.
    for base, number, duration in [(6.41, 15, 5.0), (15.3, 5, 1.96), (24.1, 21, 3.25)]:
        for i in range(number):
            s = base + duration * i / number + rng.uniform(-0.046, 0.046)
            k = int(s * RATE)
            hum = base > 20
            decay = 0.026 if hum else 0.062
            n = 10240
            u = np.arange(n) / RATE
            strike = (
                (
                    0.83 * noise(n, 90, 330)
                    + 0.49 * noise(n, 520, 2050)
                    + 0.18 * noise(n, 2600, 6700)
                )
                * np.exp(-u / decay)
                * (1 - np.exp(-u / 0.00065))
            )
            gain = rng.uniform(0.048, 0.135) * np.sin(np.pi * (i + 0.5) / number)
            for dt, atten in [(0, 1), (0.084, 0.21), (0.171, 0.097)]:
                a = k + round(dt * RATE)
                pan = 0.34 * np.cos(i / number * 3.14)
                sound[a : a + n] += strike[:, None] * gain * atten * np.array([1 - pan, 1 + pan])
    for delay in [0.069, 0.102, 0.175, 0.263]:
        n = round(delay * RATE)
        sound[n:] += sound[:-n, ::-1] * 0.139 * vault[n:, None]
    sound *= np.minimum(1, np.minimum(t, t[-1] - t) / 0.285)[:, None]
    sound = np.tanh(sound * 2.04)
    sound *= 0.87 / np.max(abs(sound))
    with wave.open(str(path), "wb") as f:
        f.setparams((2, 2, RATE, 0, "NONE", "NONE"))
        f.writeframes(np.int16(sound * 32767).tobytes())


def main():
    os.chdir(ROOT)
    OUT.mkdir(exist_ok=True, parents=True)
    E.mkdir(exist_ok=True, parents=True)
    start = time.monotonic()
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        folder = Path(tmp)
        wav = folder / "river.wav"
        mp4 = folder / "render.mp4"
        foley(wav)
        render = [
            "build/thames/rr",
            "film",
            "--root",
            ".",
            "--scene",
            "thames",
            "--preview",
            "--optics",
            "--width",
            str(W),
            "--height",
            str(H),
            "--fps",
            str(FPS),
            "--frames",
            str(FRAMES),
            "--spp",
            "8",
            "--shutter",
            "158",
            "--aperture",
            ".006",
            "--focus",
            "18",
        ]
        if shutil.which("prime-run") and os.environ.get("THAMES_GPU", "auto") != "default":
            render.insert(0, "prime-run")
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
            f"{W}x{H}",
            "-framerate",
            "30",
            "-i",
            "pipe:0",
            "-i",
            wav,
            "-vf",
            "scale=out_color_matrix=bt709,format=yuv420p",
            "-color_primaries",
            "bt709",
            "-colorspace",
            "bt709",
            "-color_trc",
            "iec61966-2-1",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-preset",
            "fast",
            "-crf",
            "15",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-metadata",
            "title=Two Bridges | London on the Thames",
            mp4,
        ]
        with (folder / "log").open("wb") as err, subprocess.Popen(
            render, stdout=subprocess.PIPE, stderr=err
        ) as rr:
            try:
                subprocess.run(enc, stdin=rr.stdout, check=True)
            finally:
                rr.stdout.close()
                code = rr.wait()
                err.flush()
                log = (folder / "log").read_text()
                if code:
                    raise RuntimeError(log)
        meta = json.loads(log.strip().splitlines()[-1])
        assert meta["rendered"] == FRAMES and meta["gpu_bytes_including_pbos"] <= 320 * 1048576
        meta.update(command=render, seconds_total=time.monotonic() - start)
        os.replace(mp4, OUT / "Two-Bridges.mp4")
        (E / "film.json").write_text(json.dumps(meta, indent=2) + "\n")
        print(meta)


if __name__ == "__main__":
    main()
