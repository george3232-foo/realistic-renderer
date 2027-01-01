from pathlib import Path
import numpy as np
from PIL import Image


def radiance(path):
    # Radiance RGBE, RLE -Y +X. Read channels without applying display gamma.
    with path.open("rb") as f:
        while line := f.readline():
            if line.startswith(b"-Y "):
                break
        _, h, axis, w = line.split()
        w, h = int(w), int(h)
        assert axis == b"+X"
        pixels = np.empty((h, 4, w), dtype=np.uint8)
        for row in pixels:
            a, b, hi, lo = f.read(4)
            assert a == b == 2 and hi * 256 + lo == w
            for ch in row:
                i = 0
                while i < w:
                    n = f.read(1)[0]
                    assert n
                    if n > 128:
                        n -= 128
                        ch[i : i + n] = f.read(1)[0]
                    else:
                        ch[i : i + n] = np.frombuffer(f.read(n), np.uint8)
                    i += n
    x = pixels.transpose(0, 2, 1).astype("f")
    return np.ldexp(x[:, :, :3], x[:, :, 3:].astype("i4") - 136)


def prepare(output):
    path = next((Path(__file__).resolve().parents[1] / "assets/scans").glob("*.hdr"))
    rgb = radiance(path)[:512]
    # Crop the lower hemisphere. Remove the sun spike (direct solar radiance is analytic).
    rgb = np.clip(rgb * np.array([1.48, 1.38, 1.28]), 0, 4.75)
    (output / "sky.rgb16f").write_bytes(rgb.astype("<f2").tobytes())
