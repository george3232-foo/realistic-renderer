# Realistic Renderer · Canal Court

A native C++20 / SDL3 / OpenGL 3.3 Core renderer for integrated GPUs. The Linux build includes a walkable 24 × 20 m courtyard, material and lighting tests, a benchmark, progressive stills and restartable film export. All geometry and textures in Canal Court were authored for the project.

**[Walkthrough](dist/Canal-Court.mp4)** · **[Full-size still](dist/Canal-Court.png)** · **[Linux viewer](dist/CanalCourt-Linux-x86_64.zip)** · **[Offline source](dist/CanalCourt-source-offline.zip)**

![Six in-engine views](evidence/visual/Canal-Court.jpg)

## Run

```sh
./start.sh            # free walk
./start.sh --tour     # 30-second scripted route
```

The launcher uses the prepared build when present. For a fresh source directory, run `./tools/build.sh` first. In the Linux binary ZIP, extract and run `./Play.sh`. For NVIDIA on the development laptop, add `prime-run` before the launcher. The desktop defaults to Intel.

**WASD** walks. **Click** to look with the mouse, or turn with the arrow keys. **E** operates the door, **R** toggles the tour, **1–6** jump to the six views and **Space** toggles live water. **Esc** releases the pointer or exits. The viewer normally freezes the clock when stationary, restores full resolution, accumulates eight samples and waits for input.

## Evidence and reproducibility

- [Measured results, acceptance checks and limitations](docs/RESULTS.md) · [Commands, controls and export settings](docs/USAGE.md) · [Implementation map](docs/IMPLEMENTATION.md)
- [Hardware and timing data](evidence/performance/) · [Visual evidence](evidence/visual/) · [Film checks](evidence/film/) · [Credits](third_party/README.md)
- [Engineering brief and amendments](BUILD_PROMPT.md) · [Architecture](docs/ARCHITECTURE.md) · [Test specification](docs/VERIFICATION.md) · [Research](docs/RESEARCH.md) · [Machine-readable targets](spec/targets.json)
- [Original 23-page plan](RENDER_PLAN.pdf) records the pre-implementation state. [PRIME offload verification](evidence/prime-offload-20261231.json) supersedes the failed preflight in that edition.

The visible scene uses baked indirect lighting, cached sun shadows, texture-based foliage and approximate reflections. These choices limit how lighting reacts to changes. Performance is specific to the supplied scene, driver and hardware. The first visual baseline was reviewed during development. Treat it as a reproducible regression target, with artistic approval left to the viewer.

`build/`, `.deps/`, `assets/generated/`, `assets/fixtures/`, `runs/` and `dist/` are local outputs. Distribution links above refer to the prepared workspace. Recreate render outputs with the commands in the operator guide; `python3 tools/package.py` writes the two ZIPs after setup. Use `./tools/qa.sh` to repeat the major gates on the verified Intel desktop. Add `SUSTAINED=1 REFERENCE=1` for the long pacing test and CPU lighting references.

## Riad interior study

The native riad interior study has a labelled [comparison page](studies/riad/README.md), a [full render](dist/riad/Riad.png), a [salon view](dist/riad/Salon.png), a [linear EXR](dist/riad/Riad.exr) and an [offline Linux bundle](dist/riad/Riad-Renderer-Linux.zip). It uses a separate named scene and build tree, leaving the Canal Court v1 release and baseline evidence in place.

## Paris street study

[Walk the street](studies/paris/README.md) · [Compare with the photograph](dist/paris/compare.html) · [Portrait render](dist/paris/Paris.png) · [Second camera](dist/paris/Avenue.png) · [Linear EXR](dist/paris/Paris.exr) · [Offline Linux bundle](dist/paris/Paris-Renderer-Linux.zip)

Run `./studies/paris/view.sh` for the portrait street view or `./studies/paris/view.sh --tour` for the camera route. The `paris` scene has a separate generated asset, overcast lighting bake and build directory.
