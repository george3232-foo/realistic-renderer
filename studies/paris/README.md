# Rue des Horloges · Paris street study

Canal Court’s native C++20 / SDL3 / OpenGL renderer draws a portrait sightline between stone apartments, past a curved corner and a two-dial roof clock, towards an open Eiffel lattice. This is an exterior reconstruction from one photograph. The street name is fictional. Distances, optics, architecture outside the frame and unseen sides of buildings are estimates.

[Original build brief](BUILD_PROMPT.md) · [Comparison](../../dist/paris/compare.html) · [Portrait](../../dist/paris/Paris.png) · [Second camera](../../dist/paris/Avenue.png) · [Linear EXR](../../dist/paris/Paris.exr) · [Linux bundle](../../dist/paris/Paris-Renderer-Linux.zip)

## Walk and render

From the project root, with the baked scene in place:

```sh
./studies/paris/view.sh
./studies/paris/view.sh --tour
./studies/paris/render.sh
```

Click to look, or turn with the arrow keys. WASD walks in the street, R runs the 30-second dolly, 1–6 jump to views (1 restores the portrait), Tab cycles the shader diagnostics, F toggles fullscreen. Esc releases the mouse, then closes the window. The opening window is portrait (480 × 720). Widen it to reveal the rest of both street elevations. Movement is bounded to the approach, from 6 m behind the starting pose to just under 114 m ahead. The tower is distant scenery. Buildings have exterior details and shallow window reveals; they have no navigable interiors.

The extracted Linux ZIP includes `View.sh`, `Render.sh` and a SHA256SUMS manifest. It contains the native binary, GLB, lighting, shaders, authoring code and source dependencies. The two launchers require an x86-64 Linux desktop with SDL3, OpenSSL 3, a compatible C++ runtime and desktop GL ≥ 3.3. The photograph and comparison outputs are excluded. Run `sha256sum -c SHA256SUMS` in the extracted `Paris` directory to check the package. The prebuilt viewer and capture need no Python or network access.

```sh
# Direct native capture, relative to the project root
build/paris/rr capture --scene paris --prepass --width 1045 --height 1568 --spp 32 \
  --optics --aperture .006 --focus 80 --exr --out dist/paris/Paris

# Optional rebuild: installed compiler, CMake, SDL3 runtime, OpenSSL development
# files, Python, NumPy, SciPy and Pillow. The bundle includes .deps/*.src.
bash studies/paris/render.sh --rebuild
# Optionally pass the original 1045 × 1568 JPEG as the last argument to render.sh.
```

`generate.py` only writes `assets/generated/paris.glb` and its JSON manifest. `rr cook --scene paris --spp 40` writes the matching light stream and metadata. `compare.py` is the only step that imports the original JPEG; `verify.py` optionally checks that local copy against the two-panel sheet. The GLB, its textures and both camera images are independent of the photograph. The shared `tools/geometry.py` packs the scene. Paris adds Python-authored limestone grain, openwork, leaves, dials, surface geometry and instanced carving. No external texture scans are used by this scene.

## Interpretation and limitations

* Right-handed, Y-up metre coordinates. Camera at (0, 1.65, 0), pitched up 16.541617°, 32.727955° vertical field of view, near/far 0.35/1200 m. `spec/paris.json` contains the approach. The centre of the 324 m tower is about 780 m ahead. Its height includes the earlier antenna configuration to fit the photograph. The tower has four rotated trusses, structural cross braces, lift shafts, galleries, aerials, feet and lower arches. Lattice and platform construction are simplified.
* The CPU BVH integrates the local visibility of a diffuse sky out to 6 m, weighted toward upward directions. Broad faces use a 2048² R8 atlas with a filtered border, small opaque details use R8 per vertex. Shared ornaments reuse a representative mount. The shader estimates the wider view of the sky, warm reflected fill, distance haze and the opposite façade in glass. This is an overcast approximation. No directional sun shadows or multi-bounce path tracing are used here.
* The reference and render share a framing and pixel grid; details will differ. The largest differences are in the nearest right cornice and pipe, the regularity of the windows and balconies, tree shapes, inscriptions and the ironwork. The side and return streets are less detailed. Thin rail curls, leaf sprays and clock printing use procedural alpha masks. Multiple camera samples improve the stability of these details and the distant truss. The PNG and linear EXR come from the same accumulated sensor response.
* The memory cap covers the renderer's tracked mesh, sampled image and target allocations. CPU cooking, file I/O, transient host memory and driver overhead are outside that figure. Only `--scene paris` and the matching generated path opt into the exterior profile. Editing geometry requires a new bake. Hash mismatches are rejected. `--unlit-preview` is for checking geometry before the bake and disables local occlusion.

## Verification commands

```sh
OPENBLAS_NUM_THREADS=1 python3 studies/paris/verify.py --outputs
build/paris/rr check --scene paris --width 480 --height 720 --optics --prepass --out runs/paris/settle
ctest --test-dir build/paris --output-on-failure
```

The full workspace also provides `studies/paris/check_release.py` for Canal Court v1 replay against the archived data, `validate.cjs` for Khronos glTF validation (Node with `gltf-validator`), and `ui_test.py` for the comparison controls (Python Playwright and Chromium). See `evidence/paris/` in the project for the measured results. The original Court benchmark measures a different route; Paris fixed-pose timings measure a single camera only.
