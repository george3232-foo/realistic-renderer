# Canal Court · operator guide

## Start a walk

In the project, run `./start.sh`. Pass `--tour` for the scripted walk. In the Linux ZIP, extract the folder and use `./Play.sh` or `./Play.sh --tour`. The Linux build was tested on x86-64 Kali Rolling 2026.1, X11, SDL 3.4.4, libcrypto 3, GCC 15 runtime and GL 3.3 Core. It needs a working desktop and driver even for hidden captures. Use `prime-run ./start.sh` for the GTX 1650 on the development laptop.

| Input | Action |
| --- | --- |
| W A S D | Walk and strafe at 1.5 m/s. Walking exits the replay. |
| Click, then move the mouse | Capture the pointer and look around. Arrow keys also turn and look. |
| E | Swing the entrance door. The collision shape follows the leaf. |
| R | Start or interrupt the 30-second walkthrough. |
| 1–6 | Jump to views A–F at 0, 10, 16, 19, 22 and 30 seconds. |
| Space | Toggle live water. The clock normally freezes at rest so the image can converge. |
| Tab | Cycle lighting and material diagnostics. |
| F | Toggle fullscreen. |
| Esc | Release the mouse, then exit. |

The first frames use probe reflections. After 200 ms at rest, the viewer restores full resolution, renders a half-size mirror if the pool is in view, accumulates eight linear HDR samples, and waits for input. The `--live` flag keeps the scene clock running; whole-frame accumulation is disabled in that mode. `--adaptive` enables optional 100/90/80% internal resolution steps while moving. It is off by default.

## Build from source

Use `./tools/build.sh` in the project or the extracted source archive. It verifies pinned archives, generates the scene and calibration GLBs, builds Release, bakes the light atlas and runs CTest. The source ZIP contains the verified caches. In a clean checkout the initial bootstrap uses HTTPS. The build never runs a system package manager.

Prerequisites: Python 3.13, NumPy 2.3, SciPy 1.16, Pillow 11, curl, CMake 3.24+, GNU Make, GCC with C++20, the SDL3 shared library, and OpenSSL development files. GLAD is generated and checked in. The project uses GLM, meshoptimizer, MikkTSpace, cgltf, stb and nlohmann/json from the lock. FFmpeg is required only for movie encoding. Clang and the Khronos GLB validator are optional checks. CMake presets are `linux-release`, `linux-debug` and `clang-diagnostics`.

For an incremental build after changing the C++:

```sh
cmake --build --preset linux-release
ctest --preset linux-release
```

Edit GLSL and restart the program to recompile shaders. Change geometry or material recipes in `tools/`, regenerate with `python3 tools/court.py`, then run `build/linux-release/rr cook --spp 24`. A lightmap with a different GLB hash cannot qualify for a benchmark or film. Rebuild the bake after editing lighting constants or the integrator, too.

## Commands

Run from the project root with `RR=./build/linux-release/rr`. From a binary package, use `RR=./rr` and pass `--root .` to the commands. The `rr-probe`, `rr-view`, `rr-capture`, `rr-cook`, `rr-bench` and `rr-film` links in the build directory work as shortcuts.

```sh
RR=./build/linux-release/rr
$RR probe --expect 'UHD Graphics 630' --out runs/device.json
$RR view --mode interactive
$RR capture --time 0 --planar --spp 8 --exr --out runs/entrance
$RR capture --pose pool --planar --spp 16 --out runs/water
$RR capture --scene MetalRoughSpheres --out runs/spheres
$RR reference --width 640 --height 360 --spp 32 --time 10 --out runs/guide
$RR bench --profile uhd720 --runs 3 --out runs/capacity
$RR bench --paced --frames 18000 --runs 1 --out runs/sustained
$RR check --out runs/stills
$RR stream --out runs/residency
```

`--time` takes seconds. `--x --y --z --yaw --pitch --angle` override individual channels; lengths are metres and angles are degrees. `--pose pool|edge|hinge|inside|soffit|west` supplies inspection cameras. Use `--scene chart|cards|pole` or pass a rigid embedded `.glb` path. Outside the court, capture defaults to a bounds-based camera. The test fixtures are distributed with the source package. The importer requires triangles, normals, UV0 for texture slots, a default scene and embedded buffers and PNG/JPEG textures. It handles supplied tangents, vertex colors and UV1, and generates MikkTSpace tangents for missing frames with normal maps. It rejects skins, animation, morphs, external buffers and required extensions. Treat third-party geometry as trusted input. Only the authored court gets special water, bake and door behavior.

For numeric diagnostics use `--debug N --bypass --exr`. Values: 0 lit, 1 base color, 2 geometric normal, 3 mapped normal, 4 roughness, 5 metalness, 6 direct, 7 indirect, 8 visibility, 9 over-one mask, 10 Lambert chart, 11 white furnace. The EXR is always upstream of display encoding. A/B flags include `--no-instance`, `--no-cull`, `--refresh`, `--no-shadow`, `--prepass`, `--vertex-sky`, `--lod`, `--dense-trees`, `--trim 1` and `--planar`. These are diagnostics. Only the fixed default is eligible for the Intel capacity gate.

## Restartable frames and video

```sh
$RR film --start 16 --first 0 --frames 48 --fps 24 --spp 8 --shutter 180 \
  --aperture 0.006 --focus 2.15 --out runs/door-take
./tools/preview.sh runs/walk.mp4
```

Frames use a six-digit absolute sequence index. Time is `start + (index + shutterOffset) / fps`. The replay is clamped to 0…30 s. Shutter is in degrees; aperture is the radius in metres, focus the distance in metres. Default shutter and aperture are both zero. Lens and shutter sampling use deterministic strata. Intermediate samples are RGBA16F; film averages use ping-pong RGBA32F. Each frame writes an uncompressed RGB FLOAT EXR and a display PNG, followed by a completion record with both hashes. Use `--linear-only` for EXR alone. Rerun the same command to resume. A matching job recomputes missing or corrupt frames. Changes to the executable, shaders, rendering arguments, driver, scene, or baked light require a new output directory. `--first` and `--frames` can change within a matching job. Allow at least 600 MiB for the sample sequence at 720p, plus working space.

The 30-second silent preview pipes 900 frames to FFmpeg. It skips persistent EXR files. Interrupting this stream requires restarting the movie encode. For restartability, use the image sequence command instead.