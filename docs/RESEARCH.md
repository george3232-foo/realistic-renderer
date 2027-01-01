# Research · Evidence and decisions

## 18. Local capability checks

**Observed 31 December 2026.** The laptop runs Kali Rolling 2026.1, Linux 6.18.12, X11, with an i5-9300H (four cores, eight logical CPUs), approximately 7.6 GiB of system memory and a 1920 × 1080 display at 59.98 Hz. About 6.4 GiB of disk space was available. Keep early fixtures small. Intel reports shared memory; its reported graphics-memory figure cannot be treated as dedicated VRAM.

**Post-login update · 01:36 IST:** Restoring the missing package-owned `libglxserver_nvidia.so` link and starting a fresh Xorg session resolved the GLX failure. [Both adapters passed direct GLX and SDL3 rendering tests](../evidence/prime-offload-20261231.json). The requested 3.3 Core context on NVIDIA returned a linear default framebuffer and 256-byte uniform-buffer alignment; Intel returned sRGB and 32 bytes. Query both at runtime. The table below preserves the original preflight.

### Initial graphics results

A 64 × 64 hidden SDL 3.4.4 window requested desktop OpenGL 3.3 Core, sRGB and double buffering. Loaded GL functions from the active context. Checked framebuffer completeness and read one cleared pixel per color target. This exercised allocation and conversion only.

| Check | Observation |
| --- | --- |
| Default adapter | Mesa Intel UHD Graphics 630 (CFL GT2), Mesa 26.1.2, OpenGL 4.6 / GLSL 4.60. |
| Restricted Mesa run | Reported GL 3.3 / GLSL 3.30 with version overrides. Same target results. Extensions may still be present. Test a true minimum driver later. |
| Limits | 16 vertex attributes, 32 fragment texture units, 65,536-byte uniform block, 32-byte offset alignment, 16,384 max texture edge, 64-bit timestamp and elapsed counters. |
| Target tests | D24 alone, RGBA16F + D24, and sRGB8 alpha + D24 all complete. Back-left encoding sRGB. No GL error recorded. |
| Clear (0.18, 0.5, 2, 1) | Float readback (0.179932, 0.5, 2, 1). Encoded byte readback (118, 188, 255, 255). |
| NVIDIA | GTX 1650, 4096 MiB, driver 620.70.10 reported by nvidia-smi. PRIME GLX failed with BadValue. Forcing EGL selected Intel. NVIDIA-only EGL failed to get a display. |

### Toolchain readiness

GCC 15.3 passed a C++20 syntax check. Clang 21.1.8, CMake 4.3.1, GNU Make 4.4.1 and Python 3.13.12 are available. SDL3 runtime is present; SDL3 and GLM headers were absent from standard locations. Ninja, RenderDoc, glslangValidator and KTX CLI were absent from PATH. Plan dependency provisioning at M0. No packages, drivers or desktop settings were changed.

[Raw graphics observations and test method](../evidence/graphics-probes.json) · [SDL context attributes](https://wiki.libsdl.org/SDL3/SDL_GL_SetAttribute) · [EGL selection](https://wiki.libsdl.org/SDL3/SDL_HINT_VIDEO_FORCE_EGL)

## 19. Lessons from two renderers

### Ashen Engine

Reviewed [main at 5a0eb6f](https://github.com/nkieswetter/ashen-engine/tree/5a0eb6f0e22d82a620698693332431eca6b8cefa) and the [Bridge 0.1.0rc6 release](https://github.com/nkieswetter/ashen-engine/releases/tag/v0.1.0rc6). Core and Bridge use distinct drawing paths. The Bridge references below name files inside the release archive under Bridge/reach. These were source inspections; no Ashen benchmark was run on the laptop.

| Evidence | Design consequence |
| --- | --- |
| [Core renderer](https://github.com/nkieswetter/ashen-engine/blob/5a0eb6f0e22d82a620698693332431eca6b8cefa/Ashen%20Core/src/ashen_core/renderer.py#L99-L173) transforms and packs per-instance geometry per render, draws an optional half-size planar view and reads back RGB. | Keep static buffers resident. Limit mirror coverage. Reserve readbacks for tests and exports. |
| [Ordered passes](https://github.com/nkieswetter/ashen-engine/blob/5a0eb6f0e22d82a620698693332431eca6b8cefa/Ashen%20Core/src/ashen_core/ordered_v1.py#L79-L115) separate one-time setup and per-sample stages, then average RGB8 captures. | Preserve named stages. Accumulate linear HDR on the GPU before display conversion. |
| ambient.py:7–36 and passes.py:44–47, 90–112 prepare 20-direction visibility and upload a scalar per vertex. | Compare offline caching with a separate indirect atlas. Test interpolation on coarse walls. |
| passes.py:138–163 prepares fixed 4096² far and 3072² near shadows. | At four bytes per texel those maps alone imply 100 MiB. Reuse the static work with smaller projections. |
| planting.py:6–13 uses three folded surfaces, four triangles each. passes.py:238–268 bounds plumes; shaders/volume.frag:8–22 limits integration by depth. | Trial distant crowns and restricted smoke coverage separately. Do not assume lower shading cost from geometry counts. |
| [Shadow tests](https://github.com/nkieswetter/ashen-engine/blob/5a0eb6f0e22d82a620698693332431eca6b8cefa/Ashen%20Core/tests/test_shadow_receivers.py#L23-L91) and [reflection tests](https://github.com/nkieswetter/ashen-engine/blob/5a0eb6f0e22d82a620698693332431eca6b8cefa/Ashen%20Core/tests/test_core.py#L63-L79) examine known image regions. | Use world-space landmarks and matched controls in §17. |

The [Linux report](https://github.com/nkieswetter/ashen-engine/blob/5a0eb6f0e22d82a620698693332431eca6b8cefa/contrib/linux/LINUX.md#L28-L57) records about 58 seconds for 120 exported 720p Meridian frames on Iris Xe. This includes offline processing. It cannot predict interactive frame time on UHD 630. Core has [separate software and artwork terms](https://github.com/nkieswetter/ashen-engine/blob/5a0eb6f0e22d82a620698693332431eca6b8cefa/Ashen%20Core/NOTICES.md#L1-L17). No source or artwork is incorporated.

### Bellwether · local evidence

The [earlier plan](../../bellwether/web/PERFORMANCE_PLAN.md) recorded 544 draws / 10.9 M triangles for the main view and 1,023 / 19.5 M with the planar mirror. Its GPU was contended. Use the workload counts only. The [later evaluation](../../bellwether/web/PERFORMANCE.md) found one pixel differing by one code value across 11,750,664 pixels in 33 comparisons. The browser and readback method differ from this project. Reuse the paired-image method and isolate the reflected view in every report.

## 20. Graphics and asset references

Primary references reviewed for this plan, with decisions they support. Hardware observations in §18 apply only to the tested sessions. The numeric performance budgets are engineering proposals.

### API and portability

- [OpenGL 3.3 Core](https://registry.khronos.org/OpenGL/specs/gl/glspec33.core.pdf) and [GLSL 3.30](https://registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.3.30.pdf) define the desktop baseline. Use vertex arrays, instancing, std140 uniform blocks and sync objects. Keep per-draw blocks within 16 KiB, align ranges using the queried device value and assert host/shader layouts. Use a fragment budget of 16 samplers or fewer. Bind uniform blocks through the API.
- [ARB timer queries](https://registry.khronos.org/OpenGL/extensions/ARB/ARB_timer_query.txt) allow zero usable counter bits and provide an availability check. [GL sync objects](https://registry.khronos.org/OpenGL-Refpages/gl4/html/glFenceSync.xhtml) protect reuse of busy buffers. Provide a timing-unavailable state and delay measurement collection. Treat [persistent buffer storage](https://registry.khronos.org/OpenGL/extensions/ARB/ARB_buffer_storage.txt), compute and multi-draw indirect as optional enhancements.
- [SDL3 context creation](https://wiki.libsdl.org/SDL3/SDL_GL_CreateContext), [swap control](https://wiki.libsdl.org/SDL3/SDL_GL_SetSwapInterval) and [CMake integration](https://wiki.libsdl.org/SDL3/README-cmake) guide the Linux and Windows path. Use SDL function lookup with a pinned [glad2](https://github.com/Dav1dde/glad/tree/glad2) loader. Keep graphics calls on the context-owning thread. Verify selected attributes and actual adapter strings.

### Import and compression

- [glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html), [MikkTSpace](https://github.com/mmikk/MikkTSpace), [cgltf](https://github.com/jkuhlmann/cgltf) and the [Khronos validator](https://github.com/KhronosGroup/glTF-Validator) anchor import semantics. Test normalized accessors, mixed index sizes, mirrored transforms, channel packing and material defaults. Use the [sample viewer](https://github.com/KhronosGroup/glTF-Sample-Viewer) for independent inspection under matched conditions.
- The [meshoptimizer reference](https://github.com/zeux/meshoptimizer/blob/f098fa617d9e063e47b1729a05bd15ba6e1db9e7/README.md) documents error conversion and vertex processing order. Validate boundary preservation and pixel error. Its overdraw pass is optional, especially on mobile tilers.
- [KHR_texture_basisu](https://raw.githubusercontent.com/KhronosGroup/glTF/main/extensions/2.0/Khronos/KHR_texture_basisu/README.md), [KTX tools](https://github.com/KhronosGroup/KTX-Software) and [BPTC](https://registry.khronos.org/OpenGL/extensions/ARB/ARB_texture_compression_bptc.txt) distinguish distribution payloads from GPU blocks. Under this glTF extension use base dimensions divisible by four and prepare a full mip chain for minification. Confirm the device supports the chosen internal format.

### Fixture selection at revision 6927e3f

[MetalRoughSpheres](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/6927e3f720516e33929f0361d564a2c075f4b3d2/Models/MetalRoughSpheres) has five meshes and one texture-driven material. [AlphaBlendModeTest](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/6927e3f720516e33929f0361d564a2c075f4b3d2/Models/AlphaBlendModeTest) has six materials including cutoff 0.25, default 0.5 and 0.75. [NormalTangentMirrorTest](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/6927e3f720516e33929f0361d564a2c075f4b3d2/Models/NormalTangentMirrorTest) compares supplied tangents with geometry. All three include CC BY 4.0 credit requirements. Retain per-model attribution and changes if redistributed. No models are bundled here.

## 21. Shading and low-power research

### What transfers to this renderer

- **Surface response.** [Filament's material model](https://google.github.io/filament/main/filament.html) describes GGX, Smith visibility, Schlick Fresnel and a split-sum approximation for indirect specular. Compare a high-sample integration with the prefiltered lookup at the roughness extremes. Treat single-scatter energy loss as a known approximation.
- **Diffuse sky.** Ramamoorthi and Hanrahan, [An Efficient Representation for Irradiance Environment Maps](https://graphics.stanford.edu/papers/envmap/), show why nine coefficients can represent low-frequency diffuse irradiance under distant light. Nearby occlusion and reflected detail need additional information. Validate a shaded recess against the atlas path.
- **Display.** The [Khronos PBR Neutral operator](https://github.com/KhronosGroup/ToneMapping/blob/main/PBR_Neutral/pbrNeutral.glsl) accepts nonnegative linear Rec. 709 values and returns bounded linear RGB. Test the sRGB conversion separately using the [framebuffer encoding rules](https://registry.khronos.org/OpenGL/extensions/ARB/ARB_framebuffer_sRGB.txt). Preserve unclipped scene values before the display pass.
- **Shadows.** Microsoft's [shadow map guidance](https://learn.microsoft.com/en-us/windows/win32/dxtecharts/common-techniques-to-improve-shadow-depth-maps) connects light-space fitting, quantization and bias to edge stability. Apply those geometric principles using OpenGL clip conventions. Use the moving-camera and open-gap tests to balance contact and self-shadowing.
- **Temporal reuse.** Yang, Liu and Salvi, [A Survey of Temporal Antialiasing Techniques](https://leiy.cc/publications/TAA/TemporalAA.pdf), describe invalid and stale history. Begin with stable-view accumulation and explicit resets. Require a moving-foreground disocclusion test before reprojection enters the default pipeline.

### Portability experiments after M5

1. [GPU Gems 2: occlusion queries](https://developer.nvidia.com/gpugems/gpugems2/part-i-geometric-complexity/chapter-6-hardware-occlusion-queries-made-useful) describes hiding latency and the importance of scene structure. Try coarse queries only in an occluder-heavy route. A stale hidden result cannot justify suppressing a newly visible object.
2. Arm's [render-pass guidance](https://support.arm.com/documentation/101897/0304/Fragment-shading/Efficient-render-passes-with-OpenGL-ES) and [draw ordering](https://support.arm.com/documentation/101897/0304/Optimizing-application-logic/Optimizing-the-draw-call-render-order) motivate minimizing attachment traffic and alpha overdraw. A desktop prepass needs an independent result on a tile-based GPU. Preserve depth until its last consumer.
3. Target [OpenGL ES 3.0](https://registry.khronos.org/OpenGL/specs/es/3.0/es_spec_3.0.pdf) with separate shader precision, texture formats and [half-float renderability checks](https://registry.khronos.org/OpenGL/extensions/EXT/EXT_color_buffer_half_float.txt). Measure sustained cadence with [Android frame pacing](https://developer.android.com/games/sdk/frame-pacing) and [thermal data](https://developer.android.com/games/optimize/adpf). Desktop GLES capability cannot qualify a handset.
4. For WebGL 2, test [float color attachments](https://registry.khronos.org/webgl/extensions/EXT_color_buffer_float/) and [disjoint timers](https://registry.khronos.org/webgl/extensions/EXT_disjoint_timer_query_webgl2/). Invalidate disjoint results. If HDR targets fail, label the reduced path separately and withhold HDR and film parity claims.
