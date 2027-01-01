#!/usr/bin/env python3
"""Fetch immutable sources once. Extract only verified members, with no install step."""
import hashlib, json, pathlib, subprocess, tarfile, shutil, sys
from concurrent.futures import ThreadPoolExecutor

root = pathlib.Path(__file__).resolve().parents[1]
lock = json.loads((root / "spec/dependencies.json").read_text())
lock["sources"].update(json.loads((root/"spec/scans.json").read_text()))


def get(item):
    name, meta = item
    dest = root / meta["file"]
    dest.parent.mkdir(exist_ok=True, parents=True)
    if not dest.exists():
        part = dest.with_suffix(".part")
        subprocess.run(
            [
                "curl",
                "--fail",
                "--location",
                "--retry",
                "2",
                "--max-time",
                "120",
                meta["url"],
                "-sS",
                "-o",
                part,
            ],
            check=True,
        )
        if hashlib.sha256(part.read_bytes()).hexdigest() != meta["sha256"]:
            raise ValueError(name + " checksum")
        part.replace(dest)
    if hashlib.sha256(dest.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError(name + " checksum")
    if "extract" in meta:
        out = dest.parent / name
        out.mkdir(exist_ok=True)
        if name == "json":
            shutil.copyfile(dest, out / "json.hpp")
        else:
            with tarfile.open(dest) as tf:
                for m in tf:
                    if not m.isfile() or not any(
                        m.name == x or m.name.startswith(x + "/") for x in meta["extract"]
                    ):
                        continue
                    m.name = m.name.split("/", 1)[1]
                    tf.extract(m, out, filter="data")
    print("verified", name)


with ThreadPoolExecutor(4) as workers:
    list(
        workers.map(
            get,
            [(k, v) for k, v in lock["sources"].items() if "--core" not in sys.argv or "extract" in v],
        )
    )
