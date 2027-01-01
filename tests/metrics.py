import numpy as np, struct, pathlib, io


def exr(path):
    """Read the uncompressed EXR subset emitted by the renderer. Check offsets and scanlines."""
    buf = io.BytesIO(pathlib.Path(path).read_bytes())
    assert struct.unpack("<II", buf.read(8)) == (20000630, 2)

    def string():
        s = bytearray()
        while (v := buf.read(1)) != b"\0":
            assert v
            s.extend(v)
        return s.decode()

    fields = {}
    while name := string():
        tp = string()
        (n,) = struct.unpack("<I", buf.read(4))
        fields[name] = buf.read(n)
    x, y, w, h = struct.unpack("<4i", fields["dataWindow"])
    assert x == y == 0 and fields["compression"] == b"\0"
    w += 1
    h += 1
    offsets = struct.unpack(f"<{h}Q", buf.read(h * 8))
    data = np.empty((h, 3, w), dtype="f4")
    for y, offset in enumerate(offsets):
        assert offset == buf.tell() and struct.unpack("<II", buf.read(8)) == (y, w * 12)
        data[y] = np.frombuffer(buf.read(12 * w), dtype="<f4").reshape(3, w)
    assert not buf.read()
    return data[:, ::-1, :].transpose(0, 2, 1)


def display(rgb):
    v = np.maximum(0, rgb.astype("f8"))
    x = v.min(axis=2, keepdims=True)
    v -= np.where(x < 0.08, x - 6.25 * x * x, 0.04)
    peak = v.max(axis=2, keepdims=True)
    q = 1 - 0.0576 / np.maximum(peak - 0.52, 0.24)
    a = 1 / (1 + 0.15 * np.maximum(0, peak - q))
    v = np.where(peak >= 0.76, v * (q / np.maximum(peak, 1e-8)) * a + (1 - a) * q, v)
    return np.rint(
        np.clip(
            np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - 0.055), 0, 1
        )
        * 255
    ).astype("i2")
