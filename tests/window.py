#!/usr/bin/env python3
"""Send events to a single SDL window by XID and check the controller's own final state."""
from pathlib import Path
import json, os, subprocess, sys

root = Path(__file__).resolve().parents[1]
exe = root / "build/linux-release/rr"
base = root / "evidence/tests"
base.mkdir(parents=True, exist_ok=True)


# Target the process explicitly. No desktop-global simulated hotkeys or pointer warps.
def interact():
    path = base / "window.json"
    app = subprocess.Popen(
        [exe, "view", "--width", "800", "--height", "450", "--seconds", "7", "--out", path],
        cwd=root,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert "Canal Court" in app.stdout.readline()
        w = subprocess.check_output(
            [
                "xdotool",
                "search",
                "--onlyvisible",
                "--all",
                "--pid",
                str(app.pid),
                "--name",
                "Canal Court",
            ],
            text=True,
            timeout=4,
        ).splitlines()[0]

        def event(*opts):
            subprocess.run(
                ["xdotool", *opts],
                check=True,
                timeout=5,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )

        event("windowsize", "--sync", w, "960", "540")
        event("key", "--window", w, "3")
        event("key", "--window", w, "e")
        assert app.wait(timeout=10) == 0
        j = json.loads(path.read_text())
        print(j)
        assert (
            j["drawable"] == [960, 540]
            and j["angle"] > 89.99
            and j["samples"] == 8
            and abs(j["eye"][2] + 6.2) < 1e-4
        )
    finally:
        if app.poll() is None:
            app.terminate()
            app.wait(timeout=5)


if __name__ == "__main__":
    interact()
