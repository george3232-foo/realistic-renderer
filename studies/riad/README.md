# Riad interior study

This is the furnished two-storey riad study rendered by Canal Court's native C++20 / GLSL renderer. The comparison uses the photograph at `/tmp/opencode/court-ref/study-s.jpg` as an observation source. The photograph is never loaded by the scene, used as a texture, or composited into the render.

## Open the result

From the repository root:

- [Interactive comparison](../../dist/riad/compare.html)
- [Native 1890 × 1257 render](../../dist/riad/Riad.png)
- [Salon close view](../../dist/riad/Salon.png)
- [Labelled comparison PNG](../../dist/riad/Comparison.png)
- [Linear EXR](../../dist/riad/Riad.exr)
- [Offline Linux bundle](../../dist/riad/Riad-Renderer-Linux.zip)

The comparison page labels the original photograph and the renderer output separately. It includes side-by-side, slider and render-only views.

## Reproduce the native capture

The prepared build and generated scene can be used directly:

```sh
cd realistic-renderer
bash studies/riad/render.sh /tmp/opencode/court-ref/study-s.jpg
```

The script writes the final render, EXR, salon view, diagnostic captures, telemetry, placement evidence and comparison sheet. The main capture is equivalent to:

```sh
build/riad/rr capture \
  --scene riad --prepass \
  --width 1890 --height 1257 --spp 32 \
  --optics --aperture .0056 --focus 5.9 \
  --exr --out dist/riad/Riad
```

To regenerate the scene and bake its native transport data from source:

```sh
python3 tools/bootstrap.py --core
cmake -S . -B build/riad -DCMAKE_BUILD_TYPE=Release
cmake --build build/riad --parallel 2
OPENBLAS_NUM_THREADS=1 PYTHONPATH=tools:studies/riad \
  python3 studies/riad/architecture.py
build/riad/rr cook --scene riad --spp 72
bash studies/riad/render.sh /tmp/opencode/court-ref/study-s.jpg
```

The camera pose is `(-0.131, 9.06, 2.43)`, yaw `0°`, pitch `-56.44°`, with the existing `55°` vertical lens. The final still uses 32 deterministic subpixel samples. The bake uses a 2048² atlas, three diffuse transport bounces, 40 patch samples, 32 gather samples and 64 vertex samples. The scene contains 142 mesh instances, 92,434 triangles in the authored GLB bake inventory and 187,840 vertices.

## Verified measurements

Evidence is stored in `evidence/riad/`.

- Final still: `1890 × 1257`; the EXR is finite and the PNG is the display encoding of the same frame. The maximum EXR-to-PNG display-rounding difference is 1 code value.
- Final capture telemetry: 260 main draws, 174,512 main triangles, 16,136,408 bytes of mesh upload, 33 textures and a charged peak of 235,406,426 bytes (224.5 MiB), below the 320 MiB ceiling.
- Device: `Mesa Intel(R) UHD Graphics 630 (CFL GT2)`, OpenGL `4.6 (Core Profile) Mesa 26.1.2-1`.
- Fixed-pose 720p benchmark with `--prepass --optics`, 900 frames per run: 63.74, 64.77 and 67.66 FPS; p95 loop times of 17.56, 17.71 and 16.49 ms; p95 GPU times of 17.23, 17.61 and 16.45 ms. The benchmark's charged peak was 167,748,378 bytes (160.0 MiB).
- Placement QA: 322 support samples, maximum support residual 0.0059 mm, minimum tested separation 45.17 mm, zero lantern ceiling residual and zero wall-lamp bracket residual.
- Khronos glTF validation: 0 errors and 0 warnings. The validator reported informational and hint messages for unused objects, missing buffer-view targets, unused tangents and NPOT images.
- CTest: 8 of 8 tests passed in `build/riad`.
- Original Canal Court v1 assets and release binary continue to pass `sha256sum -c runs/riad/original.sha256`.

## Visual scope and limitations

The riad is built from procedural architecture, original tile and plaster motifs, cedar millwork, furnished chairs, a marquetry table, plants, ceramics and lanterns. Material inputs use the verified CC0 scans recorded in `spec/scans.json`.

The render is a close native reconstruction of the observed composition. It does not reproduce the photograph pixel for pixel: the carved motifs, tile pattern, furniture shapes and reflection response are authored approximations, and the interior illumination combines the baked transport solution with calibrated finite-source and probe terms. The broad comparison statistics are evidence for review, not a claim of measured photographic identity.

The reference JPEG is intentionally omitted from the offline renderer bundle. It is needed only when making the optional comparison page.
