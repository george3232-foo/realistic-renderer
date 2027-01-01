# Realistic Renderer · Engineering brief

## 01. Release contract

**Build a native C++20 renderer that can walk through a physically plausible outdoor scene on integrated graphics, settle into a high-quality still, and reuse the same scene for film frames.** Start with Linux, SDL3, OpenGL 3.3 Core and GLSL 330. Keep asset data and scene state independent of the graphics API.

> The first release passes when Canal Court completes three repeatable 1280 × 720 runs on a verified Intel UHD 630, each meeting the frame, memory and image gates in §§14–17, including the return to the approved still. The target is 30 fps. This is a design goal awaiting measurement.

### What a viewer should see

Direct sun casts sharp contact shadows under the columns. Pale masonry stays readable inside the portico. Brushed metal reflects its surroundings. A moving door changes its shadow without leaving a trail. The pool reflects the opposite building from a low angle. A turn back toward the entrance must hold up as well as the opening view.

| Mode | Product promise | First delivery |
| --- | --- | --- |
| Interactive | A responsive 720p walk with stable silhouettes, shadows, material identity and predictable pacing. | M4 measures a fixed baseline; M5 adds explicit optional adaptation. |
| Stationary | Restore full output resolution and the approved reflection after motion. Accumulate only valid samples; stop submitting unchanged frames. | M5, including idle power behaviour. |
| Cinematic | Evaluate the same scene at exact times with adjustable sampling. Preserve linear output and deterministic frame numbering. | M6, after interactive acceptance. |

### Scope and priority

Own visibility, materials, lighting, pass ordering, resource policy and diagnostics. Use established libraries for the window, parsing, compression and math. Include a small viewer, capture tool and offline asset preparation. Start with rigid objects, one sun, a sky, one horizontal pool and limited local lights.

Prioritize image correctness, then frame stability, then wider content coverage. Keep an approved reference and isolate changes. A fast result obtained by hiding visible work or silently reducing resolution fails the fixed test.

Reserve a full editor, physics, skeletal animation, ray tracing, continuous time of day, Vulkan and platform releases for separately measured milestones. Ashen informs the design; this is an independent implementation.

**Next:** [runtime design](docs/ARCHITECTURE.md) · [acceptance protocol](docs/VERIFICATION.md) · [evidence](docs/RESEARCH.md)

## 02. Delivery sequence

Each milestone ends with a reproducible artifact and a decision. Implement in order through M5. M6 and M7 can proceed independently once M5 passes. Measure M0 build and iteration times before estimating later work.

| Gate | Implement and keep | Exit evidence |
| --- | --- | --- |
| M0 · Device | Create the project, device probe, window, framebuffer tests and a latency-safe timer ring. | Debug and Release build on Linux. Intel identity, signed-off formats and a valid timing trace. Wrong-adapter requests fail clearly. |
| M1 · Truth | Load a GLB, render a test chart, add a directional light, linear HDR, neutral output, camera and replay. | Material, normal, alpha and color-ramp tests pass. Same pose reproduces the same image on one driver. |
| M2 · Lighting | Build the court at scale. Add visibility bake, sky diffuse, reflection probes, indirect bake and sun shadows. | Lit floor, column base, door gap, sheltered wall and reflected-object tests pass. Cache invalidation is visible in counters. |
| M3 · Work reduction | Add indexed meshes, instancing, cell culling, mip residency, optional LODs and per-pass measurements. | Matched A/B captures quantify each win. Camera-only motion leaves static vertex uploads at zero. |
| M4 · Fixed walk | Complete water, masks, foliage, camera controls and scripted movement. Freeze the first reviewed visual baseline. | Three full native runs, resource ledger and image suite pass. Record any misses before attempting quality adaptation. |
| M5 · Settle | Add the motion policy, history invalidation, idle wakeups and explicit adaptive comparisons. | Re-run M4. All rest views converge, no stale frame follows a cut, idle work ceases, and input wakes the next draw. First release. |
| M6 · Film | Add bounded accumulation, optional shutter and lens sampling, linear stills, display copies and restartable sequences. | A short sequence resumes identically with locked seeds; exports match the reference transform. |
| M7 · Reach | Retest on verified GTX 1650, then Windows; prototype GLES and WebGL paths on real devices. | Per-platform report with explicit missing features, visual differences, power and performance. |

**Stop rule:** a failed gate stays red. Record the failing pose, evidence and proposed correction. Recheck affected earlier gates after a fix. Advance visual references through a reviewed change with a reason and paired captures.

## 03. First implementation backlog

### M0 work items, in dependency order

1. Create CMake presets for GCC Debug, GCC Release and Clang diagnostics. Require C++20, warnings on project code, CTest and an out-of-tree build. Use the installed Make generator. Bound local parallel builds to two jobs initially.
2. Record the exact source, revision, checksums and licenses for each dependency. Resolve installed development packages first. Prepare a pinned local fallback. Configuration must work offline once dependencies are provisioned. Check available disk space before caching tools or media.
3. Bring up SDL3 video and one main-thread GL context. Load GL functions after creation. Log actual vendor, renderer, chosen video driver, profile, drawable size, encoding, swap interval, extensions and limits. Support hidden diagnostics and a visible window.
4. Validate depth-only and mixed HDR targets, linear and sRGB ramps, resize, driver errors and cleanup. Compile the minimum shader set in a 3.3-restricted run. Reject adapters that fail explicit selection. Store the probe as JSON even on failure where possible.
5. Draw a known triangle and an overdraw grid. Confirm GPU timestamps are available and ordered, report CPU work separately, then exercise a resize, minimize, restore and 100 context/resource lifecycles. No uncaught GL errors or live handles after teardown.

### Proposed interface once M0–M4 exist

```text
cmake --preset linux-release
cmake --build --preset linux-release --parallel 2
ctest --preset linux-release --output-on-failure
rr-probe --expect "UHD Graphics 630" --out runs/device.json
rr-cook scenes/canal-court/scene.gltf --profile uhd720
rr-view --scene canal-court --mode interactive
rr-bench --spec spec/targets.json --profile uhd720 --runs 3
```

The commands define a future interface. No binaries or dependency installs are part of this plan. Pass the device expectation through to the benchmark process itself. A separate successful probe cannot certify a later context.

### M1 handoff

Prepare one asset per failure mode before assembling the court. Commit a generated gray ramp, unit cube, sphere grid, mirrored tangent seam and thin alpha cutout with expected numeric samples. Add the three Khronos test cases in §20 through an attributed fixture manifest. Run the same material code in the viewer and image tests.

## 04. Decisions and failure policy

### Baseline decisions

| Decision | Reason to start here | Reopen when… |
| --- | --- | --- |
| Forward rasterization, one primary HDR color target | A sun and a handful of nearby lights fit short per-object lists. A multi-target G-buffer increases attachments and traffic. | Time in local lights dominates a representative workload. Compare tiled or clustered lighting first. |
| Desktop GL 3.3 Core | Verified on the Intel runtime with the required targets. Instancing, uniform buffers and sync objects cover the initial design. | Profiling isolates driver submission cost after batching; compare an optional newer GL path before a second backend. |
| Static indirect lighting | Stable light in a fixed environment; small recurring cost. | Editing or time-of-day changes require a measured relighting solution. |
| One graphics thread | Easy ordering, predictable ownership, fewer synchronization points on a four-core host. | A trace shows independent CPU work on the critical path. |
| Linux first | The available machine provides an integrated test target. | The fixed release test passes and a real second target is available. |

### Risk register

- **Bandwidth or fill cost:** vary internal pixel count in diagnostic runs and keep all draw lists fixed. If GPU time follows pixels, inspect overdraw, render-target traffic and large shaders before reducing the approved look.
- **Submission or geometry cost:** hold resolution fixed, then replace fragment shading with flat output. Compare draw merging, spatial batches and visible index counts independently. Inspect CPU recording time and GPU time.
- **Shadow leaks or flicker:** log projection bounds, caster sets and cache keys. Reproduce on a slope, thin blocker and open gap before adjusting bias.
- **Residency or thermal pressure:** publish peak bytes including retired resources, then test a ten-minute loop. Trim optional caches first. Record sustained slowdown even when the first run passes.
- **Unreliable comparison hardware:** a failed GTX context blocks that comparison only. Keep work on the verified Intel path. No driver or desktop changes are required for this plan.

**Decision record:** for each experiment write the hypothesis, exact baseline, changed variable, image difference, CPU/GPU distributions, peak bytes and accept/reject reason. A feature without a measurable benefit or a required visual contribution stays out of the default path.

### Implementation record · 31 Dec 2026

GCC 15.3 / CMake 4.3 / SDL 3.4.4 runtime; 7.5 GiB free before the build. Both GLX devices verified again on AC, 59.98 Hz. Use project-local pinned headers and glad 2.0.8, Python for deterministic geometry and textures, a native offline ray integrator for the diffuse bake and reference views. Use explicit decoded mip allocations for the small fixed scene; defer KTX2 transcoding until distribution requires it. Treat fixed admission and film verification as separate results: the user requested implementation through M6 even if an earlier acceptance result stays red.

## Implementation amendments · M0–M6

Revision 01 remains the design record. [Operator guide](docs/USAGE.md), [runtime details](docs/IMPLEMENTATION.md) and [measured results](docs/RESULTS.md) describe the implementation. Use `./tools/build.sh` for the first build. Current commands replace the proposed interface above. `rr cook` consumes the generated court GLB; run `python3 tools/court.py` after changing an asset recipe.

- M0 uses generated glad 2.0.8 and the system SDL3 shared object with matching pinned development headers. Builds have no system installation step. Context creation now verifies exact benchmark and capture dimensions, including borderless output for the native panel size.
- M1 uses the three attributed Khronos fixtures and generated GLBs. Numeric material calibration includes independent, analytic probes. Explicit final quantization on manually encoded targets addresses a measured 8-bit rounding discrepancy. The viewer still queries actual backbuffer encoding.
- M2 uses the native static BVH estimator described in the implementation notes. Principal receivers use a UV1 atlas, with local irradiance for other surfaces. Constant sky radiance reduces diffuse SH to the constant term. The visible sky has a horizon gradient. A fixed warm fill and two bounded unshadowed lights accompany the wall lanterns. A box-filtered mip chain is the first approximation to a roughness-prefiltered cubemap. The optional CPU reference omits local lamps, specular materials and animated ripples.
- M3 uses static indexed buffers, groups of up to 48 transforms, and fixed residency. Two pot surfaces have opt-in analytic LOD. The comparison for the folded tree cards adds three layers per crown to stress alpha shading. The cold streaming test exercises eviction and recovery using paving; a general out-of-core scheduler remains future work. The explicit barrier on replacement is measured separately.
- M4 uses deterministic local asset recipes. Railing and planter counts, signed door motion and collision are tested against the generated data. The six reference views, their walking and eight-sample equivalents and three inspections form the first project baseline. The original architectural design and numerical reference were selected during implementation and remain open to aesthetic review.
- M5 uses 120 Hz movement substeps, static-event waits, optional manual motion controls and the prescribed quiet delay. A reduced-resolution warm start and synthetic high/low timing sequences exercise transitions even on a device that stays at full resolution throughout the walk. The ten-minute endurance run applies to the M4 baseline; final-build capacity and pacing runs are identified independently.
- M6 uses bounded FP32 film averages, 2 PBOs, uncompressed linear EXR, PNG, and progress records. The 48-frame restart check uses 24 fps, 8 samples, 180° shutter and a 6 mm aperture radius. The separate 900-frame MP4 uses 30 fps and 4 samples at 720p. Both are silent. The exact benchmark replay excludes extra head movement; free walking adds a small vertical step motion.

## Photorealism pass · 31 Dec 2026, 09:07 IST

**Goal.** Improve the sense of material, depth and actual sunlight across all six camera stops and the close inspections of Canal Court. Retain the entrance, colors, room dimensions, travel, silhouettes of the main structures, 55° vertical lens, sun direction, door animation, collision contract, frozen still mode and deterministic film output. Use the 30 fps native Intel gate in the original contract. No adaptive reduction, retimed route, offline paint-over or post-processing outside the renderer for comparisons. Preserve the first release and its 21 visual references.

**Observations.** The verified host still has SDL 3.4.4 + GLX, UHD 630 and GTX 1650 available on AC, 8 GiB disk free. In the old 8-sample 720p images median display luma is 85 at A, 47 at C, 91 at E and 81 at F. A shows repeated masonry, high-contrast banding at the waterline, fully sharp recesses and disconnected tree trunks. C shows planar brass plates, wood without pores, and highlights that change abruptly. F shows uniformly saturated checkerboard water. The previous worst p95 GPU time was 14.06 ms versus the 26 ms gate. Spend up to about 10 ms extra on the highest-value detail while protecting full resolution. Check peak controlled GPU bytes against 320 MiB and process RSS against 768 MiB.

**References.** The [Palais Sebban photograph by Moussa Idrissi](https://www.pexels.com/photo/interior-of-the-riad-palais-sebban-marrakesh-morocco-15531325/) shows nested arch relief, small shaded perforations, pale carved plaster and warm recessed timber contrasted with fine tile. The [Riad Rim gallery](https://www.riadrim.com/es/gallery) documents the use of shaded arcades, lanterns and foliage around still water. These are construction and lighting references only. Choose original geometric ornament for this court. [Poly Haven's asset terms](https://polyhaven.com/license) permit CC0 use of texture and HDR files; take only required maps, retain checksums, licenses and artist links and verify the offline path. [Realistic Water Volumes in Real-Time](https://evasion.inrialpes.fr/~Fabrice.Neyret/images/fluids-nuages/waves/Jonathan/articlesCG/RealisticWaterVolumesInRealTime%20-%20Galin%2006.pdf) motivates tracing refracted rays to their boundary and attenuating transmitted light by path length. The existing GGX, linear capture and PBR Neutral tests remain applicable.

1. Replace uniform surfaces with scans processed to court-scale albedo, OpenGL tangent normals, varying roughness and worn edges. Keep local UVs on moving hardware. Break up adjacent straight edges with actual reveals, turned handles, bronze latticework, detailed arch mouldings, cornices and hand-set tesserae. Preserve door clearance at every angle. Use plaster and fired clay in the sun, warm timber and blue-green paint in the shadow.
2. Use scanned leaves and flowers on branching vegetation at multiple scales, visually anchored pots, irregular hanging foliage and a real sky. Improve bounce, contact shading and sky visibility. Keep the solar disk separate from the direct light. Limit mask cost and retain independent shadow, reflection and camera culling.
3. Refract through a 0.48 m water column, resolve side-wall intersections, vary RGB extinction with path length and add band-limited ripples and sunlight caustics. Keep the true mirror for rest and film. Examine the horizon, far rim, grazing angle and reverse shot for leaks. No display-only grading that would disagree with the linear export.
4. Cook and compare the same nine poses, including the door from both sides. Review movement, silhouette detail, material scale, joins and 0/45/90° door poses. Run the placement sweep, GLB validator, CTest, culling/cache parity, rest/wake and film repeatability checks. Record the new visual reference in a separate directory. Publish the measured per-pass cost, 3 × 900 fixed frames, paced run and any misses. Verify an extracted package, offline generation and fresh playback. If a trial hurts visibility or misses budget, isolate the cost, tune it and keep the limitations visible.
