# Two Bridges · London on the Thames

An original Canal Court historical flight study inspired by the [linked X video](https://x.com/mansfieldrv6/status/2137220859857117387/video/1). The first pass shows work on Rennie's granite crossing beside Old London Bridge. At frame 524 the camera returns downstream, this time with the new road in service. Both flights are 524 frames at 30 Hz. The camera banks through two different approaches. Geometry, crowds, boats, materials and sound were made for the study; no visual or audio samples from the post are used in the render.

## Watch and inspect

The rendered movie is `dist/thames/Two-Bridges.mp4`. In the extracted Linux edition run `./View.sh`. In the source tree:

```sh
./studies/thames/view.sh
```

The viewer starts playing immediately. **R** pauses/resumes and restarts at the end. Click to look with the mouse, or use the cursor keys. **W/S** scrub along the route and **D/A** scrub more slowly. **E** changes the period at the corresponding flight time; the camera framing changes too. **1–6** select views, **Space** runs water and traffic while the camera is paused, **F** toggles fullscreen and **Esc** releases the pointer or exits. The brief live loop resets moving props at the end of each pass. This viewer stays on a camera rail; there is no free walk on the river. Tab selects rendering diagnostics; 1–4 in the diagnostic cycle show material, normal, direct visibility and ambient or reflected colour. Later entries are reserved.

Linux x86-64 with SDL3, libcrypto.so.3, a compatible libstdc++ and hardware desktop OpenGL 3.3. Tested here on Mesa Intel UHD 630 and NVIDIA GTX 1650. On this laptop use `prime-run ./studies/thames/view.sh` for NVIDIA playback. Stills and movie default to `prime-run` when present. Set `THAMES_GPU=default` to use the default adapter for those scripts. Archive launchers change to their own directory and select that asset root.

## Reproduce

```sh
# 24-sample 1920 × 1080 stills, one with linear float EXR
./studies/thames/stills.sh
# 8 samples, 158-degree shutter, stereo river and construction sounds
OPENBLAS_NUM_THREADS=1 python3 studies/thames/film.py
python3 studies/thames/verify.py
# The first pass is angle 0, the second is angle 1. Example locked view:
build/thames/rr capture --root . --scene thames --width 1280 --height 720 --time 8.4 --angle 1 --optics --spp 8 --out runs/thames/road
```

The ZIP contains the native runtime, GLB, route, source, scripts and pinned core build archives. Use `./Render.sh` and `./Film.sh` in its root. The separately delivered film, EXR and photos are excluded from the ZIP. PNGs and EXR use the engine readback. FFmpeg pipes the film frames to H.264 4:2:0 with BT.709 matrix, sRGB transfer and AAC stereo. The only sound source is original filtered noise and timed transients. Movie regeneration needs Python, NumPy, SciPy and FFmpeg with libx264. The viewer and native still renderer need none of these.

`./studies/thames/rebuild.sh` regenerates the native build, GLB and camera route, runs the support check and renders stills. Use CMake 3.24+, a C++20 compiler, SDL3 runtime, OpenSSL development files, Python 3, NumPy, SciPy, Pillow and Liberation Serif. The optional `validate.cjs` uses the Node package `gltf-validator`. The 3D asset is a scene library: plain glTF viewers show both periods at once. Use the native engine for state visibility, animation, water, skies and lights. No light bake is required. Do not use `rr cook` for this study.

## How it works and where it differs

* `bridges.py`, `harbour.py` and `life.py` author the two crossings, piers, vaults, tide tablet, City quays, stairs, working cranes, vessels, pedestrians and street traffic. `camera.py` generates two 120 Hz cubic paths. `src/thames.hpp` gives each moving instance one sampled transform used by the depth, mirror and main passes. Visibility filters the old and new meshes separately. `shaders/tide.*` displace water, perturb its reflections and add wakes. `river-light.glsl` and `quay.frag` share atmosphere, shadow mapping and surface detail. The moving water is an approximation of tide and wind; it does not solve fluid dynamics.
* The reference gives visual cues, not a survey. See [the build brief](BUILD_PROMPT.md) for observations, bridge dimensions from Rennie's account, the British Museum drawing, and known estimates. The City front, lighting, boat tracks and camera are interpretations. The figures and horses have simplified anatomy, the carts are parked, the seated boatmen are posed and oars rotate about the thole pins without hand IK. Architecture is exterior scenery. Timber, sash and chimney patterns repeat; the distant skyline and rear views are less detailed. Reflected views use a half-resolution overscanned render and softened edges. Daylight and reflected fill are approximate. The display EXR is linear pre-tone-mapping radiance, not an image of a measured sun.
* `clouds.jpg` is a cropped and compressed sky hemisphere derived from Greg Zaal and Jarod Guest's [Kloofendal 48d Partly Cloudy (Pure Sky)](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) under [CC0](https://polyhaven.com/license). The authoring function `kit.sky` records the source checksum. This is the only external environment image. Core dependency licenses and checksums are in `spec/dependencies.json` and the source archives.

## Recorded checks

The final movie has 1,048 individually rendered frames, 34.933 s, 1080p30. The GTX 1650 film loop took 77.21 s with streamed encoding; end-to-end generation was 83.17 s on this run. Peak tracked film allocations including the readback buffers were 248,800,342 bytes (237.3 MiB). Driver overhead, CPU memory and the encoder are outside this ledger. These are offline results, not an interactive frame-rate claim.

`evidence/thames/` contains the movie and EXR checks, validation, eight-pose repeat tests for each adapter, viewer smoke test, placement and renderer checks. The 2,548 support samples include 1,825 projected pedestrian path samples. The 4,194 flight samples test vertical arch clearance, conservative boat boxes, the old apron and the central hoist. These are selected analytic and mesh tests, not a guarantee for every pair of scene objects. The top-level regression suite passed all eight tests. Original release checksums are preserved in the workspace.
