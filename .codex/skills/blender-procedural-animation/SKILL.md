---
name: blender-procedural-animation
description: "Use when Codex should create, inspect, or render Blender procedural animations for non-human assets, ESIR machines, crystals, gates, orbitals, props, Meshy GLBs, animation spritesheets, or Factorio-ready transparent frame sheets."
---

# Blender Procedural Animation

Use this skill when an asset should move without relying on humanoid auto-rigging. It is the preferred path for ESIR machines, gates, crystals, reactors, drones, orbitals, ritual mechanisms, environmental motion, and Meshy-generated props that need readable animation.

## Options

- **NeXus simulations**: use `$blender-nexus` and the [ESIR handoff](../esir-asset-pipeline/references/nexus.md) for particles, smoke/fire, MPM, fracture and cached effects. Ordinary mechanical motion stays on this skill's existing path.

- **Simulated liquids and foam**: use the asset pipeline's [FLIP workflow](../esir-asset-pipeline/references/flip-fluids.md)
  for real liquid/spray motion and cache transfer. Keep ordinary mechanical animation
  on this skill's existing procedural path; FLIP is optional.

- **Import and animate**: load a `.glb`, `.gltf`, `.obj`, or `.fbx`, apply a procedural motion preset, then render transparent animation frames.
- **Generated test asset**: create a Blender-only test rig for machine, crystal, gate, or orbiting-part motion.
- **MCP-assisted tuning**: use the configured Blender MCP server for scene inspection, material edits, object naming, and motion experiments, then use the deterministic renderer for final output.
- **Factorio handoff**: send the rendered sheet and manifest to `$esir-factorio-asset-export`.
- **Motion review**: open the rendered ESIR loop in [Open RV](../esir-asset-pipeline/references/native-motion-review.md#open-the-review-in-open-rv) at its intended playback rate to inspect pose transitions and the last-to-first seam.
- **Local Factorio preset**: default ESIR animation-export contract, including quick verification. Use `factorioRenderingPreset_v4.blend` conventions for manual work and pass `--factorio-preset-defaults` for scripted exports unless the user explicitly requests a non-preset experiment or the task is debugging the renderer itself.

## Hard Rules

- For a new final job/batch, follow [final quality and the timed choice](../meshy-blender-spritesheet/references/render-quality.md): ask regular final or ultra asynchronously; default to regular final after 60 seconds without a reply. An explicit choice or a choice for the same batch satisfies the question; smoke/preview work does not ask. Pass `--quality final` or `--quality ultra` explicitly.
- Both final tiers use the shared Cycles profile, while ultra returns 2x internal renders to the requested frame size. The offset silhouette shadow generator remains a **draft shadow**, not a ray-traced shadow; use the Factorio preset for final shadow passes.

- Apply the shared [render resource policy](../meshy-blender-spritesheet/references/render-resources.md). The procedural renderer selects a Cycles GPU by default, keeps CPU co-rendering off, and reserves 10% of logical CPUs (14 workers on this 16-thread workstation). Windows process affinity and Below Normal priority cover CPU work outside Cycles too. Use `--cpu-threads` for a lower limit; inspect manifest `render_resources` before starting long batches.

- Follow [housekeeping](../esir-dev/references/housekeeping.md) for new render output. Preserve procedural sources, authored scenes, specifications and QA/final outputs; register only reproducible intermediates. Reconcile superseded sheets and partial promotion copies during authorized replacements, keeping backups and previews outside mod folders. Leave root `models/` outside housekeeping.

- Keep generated `.blend`, frame, sheet, and manifest outputs under ignored `output/meshy/` or `tmp/` unless the user explicitly gives a shipping path.
- Keep durable procedural generator scripts or asset-specific reproduction notes under `.codex/esir/asset-generators/`, not under `output/`.
- Do not edit ESIR prototypes or replace mod graphics from this skill. Use `$esir-factorio-asset-export` first.
- Prefer procedural transforms, object naming, constraints, drivers, and simple generated helper geometry before trying creature auto-rigging.
- Keep animation loops readable at Factorio scale: strong silhouette, limited micro-motion, clean frame count, no tiny detail as the only motion cue.
- Use Factorio-style lighting by default: highlights come from the upper-left of the rendered sprite and generated draft shadows fall lower-right.
- Keep shadows as separate staged sheets for Factorio-bound animation exports so `$esir-factorio-asset-export` can emit `draw_as_shadow` layers. Omit them only when the user explicitly asks for no shadow.
- If an animated asset needs force/player-colored regions for owner-readability, animate and render the `team_color`, `force_trim`, or `color_mask` parts as a separate neutral mask sheet with the same frame count, direction count, frame size, shift, scale, and loop timing as the base. Do not add runtime-tint masks to neutral environmental/alien forms or deliberately baked ESIR chromatic assets.
- Keep enough orthographic margin for all animated poses. The procedural renderer auto-fits `--ortho-scale` against per-frame alpha bounds by default, including extra margin for generated lower-right shadow sheets. Inspect manifest `warnings` and `alpha_bounds`; use `--no-auto-ortho-scale` only for deliberate manual tests.
- For main-pack shipping graphics, use no-prefix render/staged names such as `example`; pass `ei-*` later as explicit prototype metadata when exporting or promoting.
- Treat Blender MCP as an inspection/tuning surface; deterministic background rendering should produce final sheets.

## Presets

- `spin`: rotate the whole asset.
- `bob`: vertical sine motion.
- `pulse`: scale/emphasis pulse for the whole asset or named core objects.
- `orbit`: rotate named orbiters or generated orbiting parts.
- `machine`: counter-rotating rings, pulsing core, orbiting details.
- `crystal`: slow spin, float, and pulse.
- `gate`: opening/closing side parts plus rotating rings.
- `all`: broad combined motion for stress-testing.
- `none`: render frames without procedural motion.

Read `references/procedural-patterns.md` when choosing motion design, object naming, Factorio preset usage, or sheet layout.

## Command

Run from the repo root with Blender:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background `
  --python .codex/skills/blender-procedural-animation/scripts/procedural_animation_sheet.py -- `
  --base-dir . `
  --input output/meshy/MODEL.glb `
  --preset machine `
  --output-sheet output/meshy/MODEL/MODEL-animation.png `
  --quality final `
  --frames 16 `
  --frame-size 256 `
  --columns 4 `
  --factorio-preset-defaults `
  --ortho-scale 2.8 `
  --min-alpha-margin 16 `
  --fail-alpha-margin `
  --shadow-sheet output/meshy/MODEL/MODEL-animation-shadow.png
```

Keep `--factorio-preset-defaults` for ESIR Factorio-bound animation sheets, including smoke checks. Drop it only for an explicitly requested non-preset draft or when debugging the procedural renderer itself.

No-credit preset-default verification:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background `
  --python .codex/skills/blender-procedural-animation/scripts/procedural_animation_sheet.py -- `
  --base-dir . `
  --test-asset machine `
  --preset machine `
  --output-sheet tmp/blender-procedural-animation/test-machine.png `
  --factorio-preset-defaults `
  --frames 8 `
  --columns 4 `
  --shadow-sheet tmp/blender-procedural-animation/test-machine-shadow.png
```

## Output

The script writes:

- individual transparent frame PNGs
- packed animation sheet PNG
- `.manifest.json` with frame size, frame count, direction count, columns, preset, camera, and render settings
- `alpha_bounds`, `auto_ortho_attempts`, final `ortho_scale`, and margin warnings when any pose approaches a frame edge
- lower-right transparent shadow sheet when `--shadow-sheet` is provided; Factorio-bound runs should provide it unless explicitly no-shadow
- optional `.blend` if `--save-blend` is provided

For ESIR, inspect the sheet, then stage it with:

```powershell
python .codex/skills/esir-factorio-asset-export/scripts/export_factorio_asset.py machine `
  --asset-name example `
  --sheet output/meshy/example/base.png `
  --working-sheet output/meshy/example/example-animation.png `
  --working-manifest output/meshy/example/example-animation.manifest.json `
  --target-prototype-name ei-example `
  --working-frame-count 16 `
  --working-line-length 4 `
  --scale 0.35 `
  --shift 0,-0.2
```
