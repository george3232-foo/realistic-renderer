# Verification · Canal Court

## 12. Physical benchmark

Canal Court is a proposed original test scene. It isolates lighting, material response, transparency, occlusion and motion in one continuous outdoor space. Dimensions below are design inputs. M1 uses simple geometry; M4 requires the dressed scene and an immutable content manifest.

### Layout in meters

Use X east, Y up, Z south. The paving surface is y = 0. The site spans x = −12…12 and z = −12…8. The northern wall has a shaded central entrance. The sun is behind the approaching viewer and to the right.

| Feature | Specification and reason |
| --- | --- |
| Pool | x = −3…3, z = −3…3. Surface y = −0.07, bed y = −0.55. Use a 0.12 m solid rim. Reflections must meet the far edge. |
| Portico | x = −8…8, z = −8…−4.5. Soffit 3.6 m, roof top 3.9 m. Six 0.4 m square columns at x = ±1.8, ±4.4, ±7.0; z = −4.8. |
| Door | Opening 2.0 × 2.4 m at z = −8. Hinge axis through (−0.99, 0, −8). Closed leaf extends 1.98 m along +X and 0.05 m along +Z, from y = 0.01 to 2.39. Rotate +90° about Y into the clear rear bay. Verify swing and jamb gaps. |
| Surface detail | 0.6 m paving modules, 5 mm joints and 3 mm edge bevels on close stone. Use sparse worn edges. Add a sheltered 1 m reference panel and narrow openings for leak tests. |
| Repetition | Two side arcades, 48 railing modules, 24 planters and 120 tree crowns in perimeter and background strips. Use a fixed seed. Track visible batches and alpha overdraw. |

### Material and light cards

Use starting linear base RGB / roughness / metalness: limestone (0.52, 0.45, 0.34) / 0.78 / 0; wet paving (0.12, 0.14, 0.15) / 0.22 / 0; brass (0.91, 0.69, 0.32) / 0.32 / 1. Water uses an IOR of 1.333 and roughness 0.08. These are artist inputs, subject to a neutral-light review.

Sun direction toward source (0.48, 0.80, 0.36), normal-incidence RGB irradiance (4.0, 3.7, 3.3) in relative linear units. Begin with uniform sky radiance (0.16, 0.21, 0.30). Lock exposure at 0 EV compensation. Archive any approved replacement sky and exposure before comparing runs.

## 13. Camera and replay

Use a 55° vertical field of view, aspect 16:9, near plane 0.10 m, far plane 180 m and eye height 1.65 m. A yaw of 0° sees −Z; +90° looks toward +X. Positive pitch looks up. For the benchmark interpolate position and unwrapped angles linearly. Interactive control is independent of the replay.

| Time (s) | X, Z (m) | Yaw, pitch (°) | What to inspect |
| --- | --- | --- | --- |
| 0 | 0, 6.5 | 0, −6 | A · opening view, aligned columns and reflection. |
| 4 | 4.5, 4.5 | −38, −12 | Glancing water edge and wet stone. |
| 10 | 4.5, −3.8 | −48, 2 | B · side view, repeating geometry and masks. |
| 14 | 0, −3.8 | 0, 3 | Cross the clear strip south of the columns. |
| 16 | 0, −6.2 | 0, −8 | C · sheltered entrance, start door movement. |
| 19 | 0, −6.55 | 0, −8 | D · open doorway, contact and indirect approximation. |
| 22 | 0, −6.55 | −180, −3 | E · reverse view, exposure and sky. |
| 24 | 0, −3.8 | −180, −9 | Exit the portico between the center columns. |
| 28 | −4.5, −3.8 | −215, −15 | Opposite side of the pool. |
| 30 | −4.5, −1 | −250, −14 | F · final still, reflection restored. |

Evaluate 900 moving frames at t = i / 30, i = 0…899. Capture the endpoint separately. From 16 to 18 s, the door angle follows 90° × u²(3 − 2u), u = clamp((t − 16) / 2, 0, 1). Leave it open. Seed procedural content with 630. Sample water analytically from t. Fix wind for cache comparisons.

### Route geometry check · completed during planning

Sampling the proposed keys at 30 Hz, including the endpoint, gives a 30.52 m path with a maximum segment speed of 1.40 m/s. The eye path stays at least 0.68 m from the specified pool rim, columns and wall lines. After allowing the 0.25 m walking radius, the minimum free gap is 0.43 m. This checks the layout only. Repeat against the dressed meshes and continuous swept volumes at M4.

**Additional views:** put a diagnostic camera at (0, 0.40, 3.6) looking across the pool, inspect a stone edge at 0.5 m and check a downward view of the hinge. Test free movement with a 0.25 m collision radius, walking at 1.5 m/s. Check corners, blocked input, the pool rim and minimization. The scripted route must clear obstacles without collision correction. At 0°, 45° and 90° inspect door clearance and the moving shadow. Ramp through the full swing and validate the swept volume against both jambs.

Numeric source: [targets and route](../spec/targets.json).

## 14. Performance envelope

These are provisional engineering budgets for the dressed benchmark. No engine frame rates have been measured. The release gate applies to the integrated GPU. Other rows are experiments to run independently.

| Profile | Output | Goal | Condition |
| --- | --- | --- | --- |
| uhd720 | 1280 × 720 | 30 fps / 33.33 ms | Verified Intel UHD 630, fixed native walking profile. |
| gtx1080 | 1920 × 1080 | 60 fps / 16.67 ms | Stretch goal. Verify a real GTX 1650 GL context first. |
| mobile540 | 960 × 540 | 30 fps / 33.33 ms | Exploratory. Name a physical handset and test sustained operation. |

### Intel frame allocation

| GPU category | Initial allowance | First diagnostic if exceeded |
| --- | ---: | --- |
| Dynamic shadow refresh | 3 ms | Count updated texels, dirty maps and casters. |
| Opaque forward and sky | 10 ms | Flat material vs full; inspect early depth and overdraw. |
| Masked foliage | 3 ms | Check projected card area, overlapping leaves and mip coverage. |
| Water and blended surfaces | 3 ms | Isolate probe, mirror and fragment costs. |
| Output and edge treatment | 3 ms | Measure target traffic and redundant full-screen work. |
| Upload and GPU copy work | 1 ms | Check bytes changed and resource lifetime. |
| GPU reserve | 3 ms | Keep for variability. Planned GPU envelope: 26 ms. |

**Hard gates for each valid run:** mean throughput at least 30 fps; whole-loop p95 ≤ 1000/30 ms, p99 ≤ 1000/24 ms, worst ≤ 2000/30 ms. GPU frame p95 ≤ 26 ms, CPU active p95 ≤ 8 ms. CPU and GPU overlap. Never add their percentiles or use the sum of pass percentiles as the measured GPU frame cost.

**Investigation thresholds:** 150 main draws, 240 draws across all passes, 350,000 main triangles and 650,000 total per moving frame. Count instances, masks and shadow work. Exceeding a threshold requires explanation and per-pass data. It does not justify dropping visible geometry. Capture cold-start time and every shader compilation. Zero unexpected compilation during the measured walk.

If the fixed profile misses, publish the miss and the limiting pass. Use a separate run ID for any adaptive or reduced-content comparison.

## 15. Memory and bandwidth ledger

For the Intel test, cap application-controlled GPU allocations at **320 MiB** and process peak RSS at **768 MiB**. The GPU shares system memory. Track both views of consumption separately; mapped pages can overlap. Report OS and driver overhead independently where visible. These limits are starting hypotheses for the specified scene.

| GPU allocation class | MiB | Includes |
| --- | ---: | --- |
| Sampled assets | 160 | All resident mip levels, cubemap faces, LUTs, baked light and noise. |
| Meshes | 64 | Vertex/index buffers, LODs and any separate position streams. |
| Render targets | 48 | Depth, HDR, planar reflection, accumulation and owned output. |
| Streaming and dynamic | 16 | Three rotating regions, frame constants, readbacks when enabled. |
| Reserve | 32 | Retirement, replacements and in-flight peak. Enforce 320 MiB total. |

### Worked example at 1280 × 720, one sample

| Image allocation | Calculation | MiB |
| --- | --- | ---: |
| HDR color + D24 | 921,600 × (8 + 4) bytes | 10.55 |
| Two linear history targets | 921,600 × 16 | 14.06 |
| Owned SDR capture | 921,600 × 4 | 3.52 |
| Half-size mirror + depth | 640 × 360 × 12 | 2.64 |
| Two near and one far depth | (2 × 1024² + 512²) × 4 | 9.00 |
| Nominal total | Sum before rounding | 39.76 |

Assume four bytes for D24 accounting. Real padding, tiling, compression and window-system buffers vary. The same list at 1080p is 78.21 MiB. Rebudget that profile explicitly. On a constrained resize, retire old history before rebuilding it. Avoid a second complete set.

A 2048² BC7 image with the full mip chain uses 5,592,432 bytes. Sum ceil(w/4) × ceil(h/4) × 16 at every level including 2² and 1². A 64³ R8 field uses 256 KiB before mips. Budget the GPU representation, independent of download size.

Two extra full-screen passes, each reading and writing one RGBA16F image, imply 1280 × 720 × 32 × 30 = **0.885 GB/s** of nominal image traffic. Cache and compression change physical traffic. This estimate motivates pass fusion experiments; measure the result.

## 16. Measurement protocol

### A valid performance run

1. Record commit, dependency lock, fixture manifest, adapter and driver strings from the active context, OS, display refresh rate, drawable size, mode, power source and thermal state. Reject software rendering, wrong adapters, active competing renders and silent fallback. Never close other applications automatically.
2. Use a Release build. Disable debug overlays, synchronous callbacks and captures. Preload the fixed scene. Record cold preparation separately. Prewarm variants, then run one unmeasured traversal. Reset simulation, visibility state, histories and procedural seeds consistently. Keep prepared static resources.
3. **Capacity test:** request swap interval zero, verify it and check for compositor throttling. Keep the full output pass. Submit the 900 prescribed poses without intentional waits for presentation pacing. Allow at most two submissions outstanding. Repeat three times; publish each run. If uncapping fails, label the data paced and leave the capacity gate open.
4. **Pacing test:** separately run the route in 30 seconds of wall time. Use two refresh periods where a 60 Hz display permits. Log actual swaps and missed deadlines. Target ≥99% of swap intervals within ±2 ms of the intended cadence. Distinguish swap timing from displayed scanout. Follow with a ten-minute loop; compare first and last full minutes and flag >10% p95 deterioration.
5. Run still convergence and cold streaming separately. No readbacks, image comparisons or PNG writes enter the performance sample. Retain startup and thermal failures alongside the successful runs.

### Clocks and evidence

Use a monotonic clock for start-to-start loop intervals including driver waits. Measure CPU preparation and submission separately from explicit waits. Include the drain of outstanding GPU work when calculating sequence throughput. Use timestamp pairs around the whole GPU frame and selected passes. Read available results several frames later from an eight-frame ring. Skip unresolved slots without blocking. Associate results with their original frame IDs. Missing, disjoint or wrapped measurements invalidate the affected GPU gate; rerun with a larger ring if necessary.

Publish nearest-rank p50/p95/p99, mean, maximum and sample count. A run directory contains device/config JSON, per-frame CSV, per-pass GPU timings, memory peaks, cache changes and the separate visual capture manifest. Keep raw outliers. Driver capture tools belong in explanatory runs. Compare A/B in alternating order, with identical cameras and content. Repeat a claimed win in at least three pairs beyond observed run-to-run noise.

## 17. Image and behavior gates

### Build a reference before optimizing

Produce independent high-sample reference views for A–F and the three close inspections. Use the same geometry, camera, material intent and light direction. Compare linear output before exposure and matched display copies. A path-traced still guides the lighting review; the reviewed fixed renderer becomes the numeric baseline for regression tests. Record all deviations and retain image crops. Do not use cross-renderer pixel equality as a realism test.

| Test | Acceptance observation |
| --- | --- |
| Color path | Before tone mapping, compare linear patches 0, 0.18, 0.5, 1 and 2 with expected values. With tone mapping bypassed, 0.18 and 0.5 encode to 118 and 188 ±1 code; the HDR target retains 2. |
| Materials | Check roughness progression, grazing highlights, metallic response, mirrored tangent seam and all alpha cutoffs. A constant white environment must have no NaNs or unexplained energy gain. |
| Shadows | Project a 1 m pole onto level ground: tip offset (−0.60, −0.45) m in XZ. Require agreement within two local shadow texels. Test contact, tilt, a thin wall and a real gap. Compare shadow-on/off masks. |
| Reflections | Change a bright object outside the direct view but inside the mirror. Require a response in the reflected mask, no duplicate water and no stale image after a camera cut. |
| Stability | Compare every named pose with culling disabled and caches forcibly refreshed. Inspect a slow pan at LOD boundaries for popping, halos, crawling edges and ghost trails. |
| Rest and wake | At fixed time, fully restore the still within 1 s after motion, including the 200 ms delay. Require zero new draws over the next 2 s without changes. Input invalidates before the next presented frame. |

**Numeric rule:** target exact display bytes for changes that preserve arithmetic and order on one driver. For a documented rounding-only change, allow maximum one 8-bit code and ≤0.1% changed pixels per view, with no failing feature mask. Report absolute maximum, changed fraction, heat map and the worst crop. Any deliberate approximation needs its own side-by-side approval and motion review. Never silently replace goldens.

**First controlled trials:** cached vs refreshed shadows; probe vs planar water; structural prepass on/off; vertex visibility vs atlas; full trees vs folded crowns. Change one variable per pair and keep rejected evidence.
