# Architecture · Rendering and runtime

## 05. Runtime boundaries

Keep authoring data, frame decisions and graphics handles separate. Only the GL backend owns object names and touches the context. Keep the initial pass list explicit and small enough to inspect in one capture.

```text
Source GLB + metadata  ->  offline cook  ->  versioned local packages
                                                |
SDL input + clock  ->  scene snapshot  <-  ready asset handles
                              |
                cull + LOD + lights + draw lists
                              |
                ordered passes + resource requests
                              |
         GL 3.3 backend  ->  display / capture / timing records
```

### Data and ownership

| Boundary | Contract |
| --- | --- |
| platform / app | Own SDL lifecycle, drawable pixels, event queue, clocks, camera and mode requests. Coalesce resizes. Suspend drawing at zero drawable size. |
| scene / assets | Use stable object IDs and generation-checked handles. A snapshot contains current and previous transforms, world bounds, material index, mesh LOD ranges, visibility flags and change counters. |
| renderer | Build immutable view data, one light list per visible batch, sorted draw packets and pass descriptions. Include explicit read/write targets, viewport, clear, depth, blend and cull state. |
| gfx/gl | Validate layouts, allocate targets, compile programs, bind resources, submit commands and retire objects after fences signal. No GL types cross into asset files. |
| diagnostics | Store pass labels, timers, workload counts, target bytes, reasons for cache misses, device identity and frame IDs. Emit the same schema in the viewer and headless runner. |

### Scheduling

Use a 60 Hz fixed simulation tick with interpolated presentation and a bounded catch-up count. Replays evaluate prescribed times directly. The main thread owns rendering. Start with two background workers for file reads, decompression and preparation. Publish immutable results through a bounded queue; install them at frame boundaries in a stable order for tests.

Use three rotating upload regions tracked by fences, with at most two outstanding submissions. Reuse signaled regions only. Defer optional transfers when full; count time waiting for required data. Keep immutable meshes resident. A resize creates a new target generation, resets history and retires the old allocation safely. Account for both generations during the transition.

## 06. Surface and color contract

### Space, normal maps and texture inputs

Use meters, a right-handed world, +Y up and a camera looking down local −Z. Preserve glTF asset orientation. Use column vectors, clip = P × V × M × position, OpenGL depth in [−1, 1] before viewport mapping, clear depth 1 and test LESS. Start with conventional depth and a bounded far plane.

- Transform normals with the inverse transpose. Preserve supplied tangents; otherwise build MikkTSpace tangents from the correct UV set. Account for negative determinant in winding and tangent sign. Test both backfaces and mirrored UVs.
- Decode base color and emissive RGB from sRGB. Treat factors, vertex colors, alpha, normal, occlusion, metallic and roughness as linear. Read roughness from G and metalness from B. Occlusion uses R of its own binding. Pack channels only for matching UVs, transforms and sampler policies.
- Handle OPAQUE, MASK and BLEND separately. Honor authored cutoffs. Shade in linear space, premultiply blended output once and composite back to front. Document intersecting-transparency limits. Use the same mask and UV rules for shadow casters.

### Reference material

Start with glTF metallic-roughness, Lambert diffuse and a Cook–Torrance microfacet lobe: GGX distribution, height-correlated Smith visibility and Schlick Fresnel. The visibility term includes the geometric denominator. Guard grazing angles and zero-length vectors.

```text
alpha = max(perceptualRoughness², 0.0025)   # provisional precision floor
F0    = mix(0.04, baseRGB, metallic)
kD    = (1 − F) × (1 − metallic)
Lo    = (kD × baseRGB / pi + D × V × F) × incident × max(N·L, 0)
```

Accumulate unoccluded and shadowed contributions consistently in linear Rec. 709 RGB using RGBA16F. Apply exposure once, then Khronos PBR Neutral, then one sRGB encoding. When the actual destination is sRGB, enable framebuffer conversion and output linear values. Otherwise encode explicitly and disable conversion. Keep linear EXR export upstream of the display transform.

**Calibration:** isolate the Lambert term with zero ambient, a perpendicular white source of irradiance pi and reflectance 0.18. Expect outgoing linear RGB (0.18, 0.18, 0.18) within 0.001. This catches a missing pi factor independently of the display curve.

**Diagnostic views:** base color, geometric normal, mapped normal, roughness, metalness, direct, indirect, pre-exposure HDR, display output and clipped values. Validate reference math before introducing approximate shader variants. See §§20–21.

## 07. Lighting and asset preparation

### Separate the light contributions

| Term | First implementation | Validity boundary |
| --- | --- | --- |
| Direct sun | One directional source with filtered depth comparisons. | Reproject shadow maps on changes to sun direction, coverage or casters. Color and intensity affect shading. |
| Diffuse sky | Nine RGB spherical-harmonic coefficients with cosine convolution, evaluated on the surface normal. | Represents low-frequency distant irradiance. Visibility and nearby bounce need separate data. |
| Indirect bounce | Static UV1 irradiance atlas and sparse local irradiance probes for moving objects. | Fixed bake inputs only. A moving door receives approximate bounce; it changes direct shadows immediately. |
| Specular environment | Prefiltered local HDR cubemap and a two-channel BRDF integration table. Use roughness to choose mip. | Parallax-correct against an authored box where practical. Rebuild on capture-content changes. |
| Local lights | Cull light spheres against cells, choose up to four unshadowed lights per batch using a stable contribution bound. | Log overflow. If clipping is visible, split the cell or revisit light assignment. |

### Two explicit diffuse paths

**Lightweight path:** bake cosine-weighted sky visibility on static vertices from 20 upper-hemisphere directions as an initial experiment. Compare with 64 directions offline. Weight by the vertex normal, normalize by the unblocked sum and guard a zero denominator. Quantize to UNORM8 after comparison. Test coarse meshes for interpolation artifacts. Multiply the sky term only; sky visibility does not model bounce.

**Reference court:** bake diffuse irradiance from the sky and indirect sun bounces, excluding the direct solar disk and direct sun term. Bake per UV1 texel without the receiving albedo. Start with a Cycles diffuse bake: sky-only direct plus indirect, and sun-only indirect. Disable the receiver color contribution. Calibrate units with a white card. Start at 32 texels/m, dilate chart borders before mip generation, inspect seams at a grazing angle. Multiply irradiance by diffuse reflectance divided by pi. Omit the separate diffuse sky term on baked surfaces. Do not apply duplicate broad occlusion.

Store source units, normalization and whether irradiance includes the cosine integral. Test against a uniform white environment. Keep the solar disk out of the lighting cubemap when the explicit sun supplies the same energy.

**Rebake rule:** key by static mesh, transforms, UVs, materials, sky, lighting and baker version. On mismatch expose a stale-bake warning and use the validated sky fallback. A reference run requires the correct bake. Continuous day/night transitions are outside the first release.

## 08. Shadows and cache invalidation

### Preserve shadow detail without redrawing the town

Start with fixed world-space orthographic bounds for the finite test court. Use a 1024² near map across 24 m in light space and 512² far coverage across 64 m. These yield nominal texel widths of 23.4 mm and 125 mm. Fit the depth range separately with a guard band. Include off-camera casters whose projected shadows can reach visible receivers.

Use a second 1024² near map for moving casters, sharing the exact near projection. Keep the test door inside its valid region. In each near filtering tap take the nearer of the two depths, compare with the receiver once, and average the binary results. Blend toward the far result over a coverage band. For a larger world, add dynamic coverage or explicitly restrict supported moving casters.

Start with a 2 × 2 kernel and bounded slope/normal bias in texel units. Compare 3 × 3 and receiver-plane correction using the thin-wall test. Avoid increasing bias until shadow contact disappears. If following a camera, quantize the light-space origin to full texels, keep scale fixed and move only across a margin. Sun rotation invalidates both projections.

### Dependency table

| Change | Recompute | Retain |
| --- | --- | --- |
| Camera moves inside fixed bounds | Visibility, screen projection, water view and sample history. | Sun maps, static buffers, baked light and local cubemaps. |
| Door opens or closes | Bounds, dynamic caster map, reflection if visible, affected image history. Clear the old silhouette. | Fixed sun map and authored indirect approximation. |
| Opaque color changes | Material constants, affected reflection and history. Flag an indirect contributor for rebake. | Depth maps if opacity and displacement stay unchanged. |
| Leaf mask, wind or geometry changes | Caster data for the changed region and both old and new bounds. | Unaffected cells. For the idle test, use fixed foliage. |
| Resize, camera cut or exposure change | Rebuild affected targets or projection; discard accumulated display history. | Valid world-space data. A cut draws the new view immediately. |
| Context loss | Recreate backend resources from versioned CPU packages, discard queries. | Asset identities, camera and simulation state. |

Use monotonically increasing versions and record the invalidation reason. A cache hit must reproduce the same view as a forced refresh within §17 tolerances.

## 09. Geometry, visibility and residency

### Offline asset contract

Validate glTF 2.0 before conversion. Resolve buffers and images relative to a declared root. Initially accept triangle primitives, rigid node transforms, positions, normals, tangents, UV0/UV1, colors and supported material channels. Produce explicit errors for missing required extensions or unsupported deformation. Store bounds, materials, per-LOD index ranges, geometric errors, texture metadata, source attribution and a versioned manifest.

Build indexed geometry preserving hard edges, UV seams, material boundaries and tangent discontinuities. Generate LODs from the source with boundary constraints. Optimize each for vertex reuse, benchmark optional overdraw ordering, then reorder vertices for fetch locality. Quantize only after comparing positions, normals and silhouettes. Reject malformed indices and degenerate geometry before upload.

### How much geometry earns a pixel?

```text
focalPx = outputHeight / (2 × tan(verticalFov / 2))
errorPx ≈ objectErrorMeters × maxScale × focalPx / nearestViewDepth
```

Convert the simplifier's relative error to object units exactly once. Use the nearest positive depth of conservative bounds. Select the finest LOD if the bounds cross the near plane. Start with a 1 px target; coarsen below 0.8 px and refine above 1.2 px. At 720p and 55°, a 1 cm error at 10 m projects to about 0.69 px. Use output pixels so internal scaling cannot trigger two quality reductions.

Frustum-cull spatial cells, then instances. Batch opaque survivors by compatible shader, material, mesh, LOD and coarse depth band. Preserve useful culling granularity. Draw masked items in their own pass. Trial folded 12-triangle crowns beyond the silhouette threshold. Measure coverage and overdraw; low triangle counts can still shade many pixels. Defer hardware occlusion queries to a controlled experiment.

### Texture policy

Use authored mip chains, alpha-coverage preservation and normal renormalization. Prefer KTX2 with ETC1S for suitable colors and UASTC for sensitive data. Transcode to a verified GPU format or budget the decoded fallback explicitly. Publish coarse mips first for optional distant assets. In GL 3.3, hiding mip levels alone does not release their storage. Replace textures with smaller allocations to reclaim bytes; count the old and new objects until retirement. Pin required court assets during the fixed benchmark.

**Streaming experiment:** begin with 2 MiB or 1 ms of new uploads per frame, whichever stops work first. Prioritize missing visible data, then anticipated views, then optional refinements. Split large transfers. Record stalls for mandatory data and prevent cyclic eviction by keeping a reserve for the next visible cell.

## 10. Frame passes and bandwidth

Use a forward pass as the default. Set a complete state description for each pass. A target cannot be sampled while it is attached for writing. Record lifetime and last reader before any storage reuse. A diagnostic build rejects feedback loops and invalid framebuffer combinations.

| Order | Work and targets | Skip or reduce when… |
| --- | --- | --- |
| 0 | Consume upload budget. Build camera, light and reflection lists independently. | Unchanged instances keep prior buffers. |
| 1 | Refresh dirty shadow maps, D24 depth only. | Valid light-space coverage and caster versions match. |
| 2 | Optional mirrored camera into half-width, half-height HDR + depth. Clip below water, invert winding and exclude water. | Water is invisible, the view is valid, or the selected profile uses a probe. |
| 3 | Opaque forward surfaces to HDR + D24, front to back within batches. Then masks and sky in uncovered pixels. | An optional structural depth prepass survives only a measured A/B win. |
| 4 | Shade water using the selected reflection path, then sorted transparent objects. Integrate simple distance haze. | Skip empty lists. Avoid a scene-color copy unless refraction is enabled. |
| 5 | Optional localized effects, then stationary or film accumulation in separate linear targets. | No contributing region or invalid history. |
| 6 | Exposure, neutral tone curve, spatial edge treatment if enabled, final transfer and present. | With an unchanged, converged image, wait for events. |

### Water and atmosphere

The walking profile samples a prefiltered probe with animated normal perturbation and Fresnel. On settling, render the planar view at 640 × 360 for the 720p test. Use the same sun and static shadows. A half-size mirror has one quarter of the pixels, yet still submits reflected geometry. Use its own frustum and draw ledger. Key the cache on the unjittered pose, plane, lighting and reflected objects. Animate ripple UVs separately.

Begin with analytic height/distance haze. For a future smoke plume, project a conservative box, scissor to the visible rectangle and bound ray integration by opaque depth. Use early termination, a shared 64³ R8 noise field and a separate reduced-resolution experiment. Supply a read-only depth copy or detach depth while sampling. Measure edge halos before enabling it. No full-screen volumetric march in the initial walk.

## 11. Motion, settling and film output

### State transitions

| State | Entry and action | Invalidate or exit |
| --- | --- | --- |
| Walking | Input or camera motion. Use the fixed walking profile. Evaluate optional adaptive controls only in labeled runs. | After 200 ms of stable pose and no active motion intent, evaluate the full-quality view. |
| Settling | Restore approved geometry and output size. Refresh the planar view. Add one of eight subpixel samples per frame into a linear running mean. | Reset on motion, streaming completion, light change, resize or cut. Show a fresh frame immediately. |
| Still | All inputs stable and eight samples complete. Keep the final image. Wait for events with a bounded wake interval. | Input, window exposure, changes or pending work wake drawing. |
| Live animation | Camera still, but water, foliage or a door changes. Use full output size with fresh shading; disable invalid whole-frame averaging. | When all contributors stop, start a fresh sequence. Never freeze animation to claim idle savings. |

Use deterministic centered Halton offsets in bases 2 and 3. Ping-pong HDR targets to avoid reading a live attachment. Set the first sample weight to 1, then use 1/n. An explicit bookmark jump skips walking quality. Idle tests freeze scene time by request. Reprojected temporal antialiasing is a later experiment requiring previous transforms, depth validation, disocclusion handling and a responsive mask for water and alpha edges.

### Optional control experiment

Track a rolling 60-frame window of resolved GPU costs. If the GPU p95 exceeds 28 ms for two full windows, first remove optional passes; then try internal scales 1.0, 0.9 and 0.8 one step at a time. Recover after four windows below 22 ms. Reset on resize or tier change. Hold scale for CPU bottlenecks, missing timers and fixed tests. Log every transition. Use a separate comparison for reduced-resolution images.

### Film mode

Evaluate absolute time from frame index, shutter interval and sample number. Lock scene versions, seeds and exposure. Accumulate linear samples with sufficient precision, preferably FP32 for long runs. Read back completed frames through a small fenced queue. Write linear EXR and optional transformed PNG with atomic completion records. Resume only matching manifests. Render a 48-frame, 24 fps validation sequence before increasing resolution or sample count. Film timing is reported in seconds per output frame.
