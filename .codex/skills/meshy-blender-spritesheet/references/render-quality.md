# Final render quality

Use this policy for the maintained preset, procedural and diagnostic renderers.
Quality affects sampling and image formation, not the chosen camera, lighting,
materials, color transform or animation. Use the actual Factorio preset for final
Factorio passes. Procedural offset silhouettes remain **draft shadows**, even
when their object frames use final or ultra quality.

## Ask once per final job or batch

Before launching a new final render, use `request_user_input_async` to ask:

> Use regular final or ultra? Regular final is the default; I'll proceed with it after 60 seconds without a reply.

Offer **Regular final (default)** first and **Ultra** second. Record the start
time and continue preflight/preparation while waiting. Allow the full 60 seconds
unless an answer arrives; preselection is not a reply. An explicit choice in
the request, spec the user selected, or an answer for the same batch already
satisfies this question. Do not re-ask for each frame, pass or retry.

At the deadline, announce the regular-final default, then start once preparation
is ready. This is an optional quality preference, not a permission gate. A late
reply affects unstarted work; do not cancel or restart an active render without
a request. Preserve an explicit user timing preference if one was supplied.
Smoke tests, previews and an expressly requested final/ultra comparison do not
need this question. Scripts are noninteractive: pass `--quality final` or
`--quality ultra` explicitly after the choice. Never introduce blocking stdin.

## Profiles and overrides

`scripts/render_quality.py` is the single source of executable defaults.

| Setting | final | ultra |
|---|---:|---:|
| Maximum samples | 1024 | 4096 |
| Noise threshold | 0.01 | 0.003 |
| Minimum samples | 64 | 128 |
| Internal width and height multiplier | 1 | 2 |
| Total bounces | 12 | 16 |
| Diffuse / glossy / transmission | 4 / 8 / 12 | 8 / 8 / 16 |
| Transparent / volume bounces | 16 / 2 | 32 / 4 |

Both tiers use High OpenImageDenoise with Accurate prefiltering and albedo/normal
inputs, Light Tree, full indirect illumination, no render simplification, no time
limit, and no direct/indirect clamp or glossy filter. Authored caustics settings,
camera, view transform, light direction, DOF, motion blur and seed are preserved.
Selected final layers inherit scene samples instead of the preset's old 2-sample
shadow/reflection overrides. The scene and compositor must not denoise the same
contribution twice. `--no-denoise` bypasses both paths.

JSON keys match CLI options with underscores: `quality`, `samples`,
`noise_threshold`, `min_samples`, `supersampling`, `max_bounces`,
`diffuse_bounces`, `glossy_bounces`, `transmission_bounces`,
`transparent_bounces`, `volume_bounces`, `clamp_direct`, `clamp_indirect`,
`filter_glossy`, `use_denoising`. The last maps to `--denoise`/`--no-denoise`.
Explicit values override profiles and appear in receipts. If only samples is
lowered, the profile minimum is capped to that sample count; an explicit minimum
greater than maximum is rejected. Supersampling is 1 or 2.

The preset CLI still defaults to smoke (16 samples). Omitted quality in older
procedural/diagnostic calls preserves their 64-sample or preset-inspired
256-sample behavior. Explicit quality selects Cycles when engine is omitted;
final/ultra with explicit EEVEE is rejected. Existing `--quality final` calls
intentionally receive the upgraded final profile. Remove old explicit sample
limits from new final specs unless the override is intentional.

Ultra reduces floating-point, scene-linear, premultiplied render passes with
bicubic filtering after denoising and before native-pixel compositor effects.
Output sizes, sheet layout, alpha margins and shifts remain in delivered pixels.
Authored pass-specific resizes, such as the preset water reflection, remain intact.
PNG frames are color-managed once; packing preserves encoded channel values
and PNG color metadata losslessly, without alpha reinterpretation or bit-depth
conversion. Final outputs
use 16-bit PNGs. Retain device/settings/timing receipts and inspect native-size
details, alpha edges and loops; more samples alone do not establish acceptance.

Use `png_frames.pack_frames(..., crop=(left, top, right, bottom))` for a common
cropped atlas. It preserves encoded 8/16-bit channels and color metadata; bounds
must be valid in every frame. Do not route production frames through an 8-bit
Pillow RGBA canvas. Display-only contact sheets may use reduced precision.

## Resources and research

Research reviewed 2026-11-11; settings were checked against installed Blender
5.3.0. These are ESIR defaults, not universal optimum settings. Preserve the
[resource policy](render-resources.md): GPU path tracing, no CPU co-rendering,
bounded CPU work, sequential heavy jobs. On the detected GTX 1080, CUDA/OptiX
are available but dedicated RTX ray-tracing cores and GPU OIDN are not. The high
profiles deliberately select CPU OIDN for Cycles within the existing CPU budget;
the compositor execution device is recorded separately. This does not
enable CPU path tracing. Manifests report the actual selected rendering backend.

- [Blender sampling](https://docs.blender.org/manual/de/latest/render/cycles/render_settings/sampling.html): lower adaptive thresholds increase convergence effort; High OIDN and Accurate prefiltering prioritize detail. Do not substitute viewport DLSS for final rendering.
- [Light paths](https://docs.blender.org/manual/it/5.3/render/cycles/render_settings/light_paths.html): clamping/filtering trade accuracy for less noise; caustics can be expensive. Asset-specific overrides need comparison evidence.
- [GPU support](https://docs.blender.org/manual/en/5.4/render/cycles/gpu_rendering.html) and [NVIDIA hardware comparison](https://www.nvidia.com/en-us/geforce/graphics-cards/compare/): OptiX availability is distinct from dedicated RT hardware; GPU path guiding is unsupported. The online GPU page describes 5.4; use local 5.3 capability checks for execution.
- [Scaling](https://docs.blender.org/manual/en/5.3/compositing/types/transform/scale.html) and [premultiplied alpha](https://docs.blender.org/manual/en/3.4/compositing/types/converter/alpha_convert.html): filter before encoding, preserving edge colors and transparency.
- [Color spaces](https://docs.blender.org/manual/ar/5.3/render/color_management/color_spaces.html): keep intermediates linear/high precision and data maps non-color. AgX is an artistic display choice, not a mandatory quality switch.

The estimator is a maximum-sample, pass-weighted workload proxy, not predicted
seconds: ultra has four times the pixels and four times the maximum samples.
Adaptive stopping, shared render layers, scene complexity and VRAM alter elapsed
time. Use a small representative pilot before a long batch and retain measured
timings; do not promise a fixed multiplier.

## Verification helpers

Run `python -B -m unittest discover -s .codex/skills/meshy-blender-spritesheet/scripts -p 'test_render*.py'`
for profiles, JSON/CLI parity, invalid inputs, estimates, resource limits and
lossless 8/16-bit RGB/RGBA packing. The policy-text check is not an automated
execution of ChatGPT's asynchronous question UI; review the timeout/late-answer
scenarios when changing those instructions.

`scripts/verify_render_quality_blender.py` builds a small dark-metal, glass,
volume, emissive and neutral-trim fixture in the real preset. Run its baseline,
final and ultra variants sequentially with Blender factory startup and an
explicit Python exit code; baseline requires the preserved pre-change renderer
in the chosen ignored output root. It renders four directions and a repeated
first pose for loop-boundary comparison. `--preflight-only --no-denoise` checks
the denoising bypass without a heavy render.

`scripts/review_render_quality.py --output-root <that-root>` checks actual PNG
dimensions, 16-bit packing equality, positive light/mask output, composition
signatures and visible loop deltas, then writes comparison images/HTML/GIF and
JSON receipts. Inspect the media too. Reflection outputs are preset data passes;
their encoded colors are not photographic beauty renders.

The orchestrator starts clean background Blender with `--factory-startup` and
`--python-exit-code 1`, so private interactive add-ons do not influence final
jobs and Python exceptions cannot be mistaken for successful renders. It does
not save or alter the user's preferences.
