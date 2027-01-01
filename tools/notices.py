#!/usr/bin/env python3
"""Assemble original dependency notices for an offline Linux package."""
from pathlib import Path
import shutil

P = Path(__file__).resolve().parents[1]
D = P / ".deps"
out = P / "third_party/notices"
out.mkdir(parents=True, exist_ok=True)
for name, where in [
    ("SDL", "sdl/LICENSE.txt"),
    ("GLM", "glm/copying.txt"),
    ("stb", "stb/LICENSE"),
    ("cgltf", "cgltf/LICENSE"),
    ("meshoptimizer", "meshopt/LICENSE.md"),
]:
    shutil.copyfile(D / where, out / (name + ".txt"))
src = (D / "mikk/mikktspace.h").read_text()
(out / "MikkTSpace.txt").write_text(src[: src.index("#ifndef")])
shutil.copyfile(P / "third_party/glad/LICENSE", out / "glad.txt")
