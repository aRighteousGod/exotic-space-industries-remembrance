---
name: meshy-blender-spritesheet
description: "Use when Codex should turn Meshy-generated models or existing Blender-compatible 3D assets into Factorio/ESIR-ready transparent sprite frames, directional spritesheets, preview renders, or Blender inspection workflows using Meshy MCP, Blender MCP, and deterministic background Blender rendering."
---

# Meshy Blender Spritesheet

Use this skill for the Meshy -> Blender -> Factorio-preset spritesheet path. It assumes Meshy MCP is configured as `meshy`, Blender MCP is configured as `blender`, and tested Blender 5.3.0 is installed at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`.

## Options

- **NeXus effects**: use `$blender-nexus` and the [NeXus adapter](../esir-asset-pipeline/references/nexus.md) to freeze and verify particles, curves, meshes or volumes before preset rendering.

- **Full pipeline**: use `$meshy-api` or Meshy MCP to create/download a GLB under `output/meshy/`, then render it with this skill.
- **Blender-only**: start from an existing `.glb`, `.gltf`, `.obj`, or `.fbx` and render through the local Factorio preset.
- **MCP-assisted**: open Blender 5.3; the matching MCP 2.2.7 add-on starts its localhost listener automatically. Inspect or tune through Blender MCP, then use the deterministic renderer for final output.
- **Local Factorio preset**: default ESIR render path, including quick verification. Use `render_factorio_preset.py` to drive `factorioRenderingPreset_v4.blend`; use `render_spritesheet.py` only for explicit non-preset requests or renderer-tool debugging.

For an ESIR turntable or animated render review, open the clip or ordered frame sequence in [Open RV](../esir-asset-pipeline/references/native-motion-review.md#open-the-review-in-open-rv). Keep directional atlas coverage and playback timing as separate checks.

## Hard Rules

- Follow [housekeeping](../esir-dev/references/housekeeping.md). Register new reproducible render intermediates only after identifying retained source/specification, final sheets and QA evidence; preserve original downloads and manual work. Keep frames until export and QA finish, then retain compact receipts and selected captures rather than another complete frame tree. During authorized shipping replacements, retire the exact superseded asset family after consumer checks. Leave root `models/` outside housekeeping.

- Never store Meshy keys in Blender files, repo files, scripts, or Codex config.
- Use `MESHY_API_KEY` through Meshy MCP or the `$meshy-api` REST helper.
- Treat Meshy generation as credit-consuming unless explicitly using a documented test mode.
- Keep generated models and render outputs under ignored `output/meshy/` or `tmp/` unless the user specifies a shipping path.
- Keep reusable generator scripts, asset-specific replay notes, and hand-written prompts out of `output/`: use `.codex/esir/asset-generators/` for generators/notes and `.codex/esir/art-prompts/` for prompt provenance.
- Do not replace production sprites in `exotic-space-industries-remembrance-graphics-6/graphics/` until the user approves the generated sheet.
- For ESIR Factorio-bound spritesheets, do not invent camera, lighting, shadow, or pass layouts. Use the local Factorio preset conventions for final, draft, smoke, and preflight work unless the user specifically requests a non-preset render or the task is debugging the non-preset renderer itself.
- For main-pack shipping graphics, render and stage with no-prefix asset names such as `threshold-array`; keep `ei-*` for prototype hints passed later to `$esir-factorio-asset-export`.
- Add runtime-tint mask regions only for owner-readability: turrets, vehicles, rolling stock, train stops/remotes, force-facing logistics/control devices, and ownership-critical entities. Preserve baked ESIR color for neutral terrain, decoratives, resources, ruins, pure environmental/alien forms, and deliberately chromatic assets.
- When a runtime-tint region is needed, keep it as named material or object groups such as `team_color`, `force_trim`, or `color_mask` and render it through the preset `mask` pass as a separate sheet. Do not merge it into base, shadow, glow, or light output.

## Workflow

1. Generate or locate a GLB. Prefer GLB because Meshy embeds textures and Blender imports it cleanly.
2. If Blender inspection is needed, open Blender 5.3 and check MCP `get_addon_status` and `get_scene_info`. Its enabled add-on starts localhost port 9876; do not add a second custom autostart script. Use the sidebar's Start Server control if it was stopped manually.
3. Render the preset sheet from the repo root:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background `
  --python .codex/skills/meshy-blender-spritesheet/scripts/render_factorio_preset.py -- `
  --preset-blend factorioRenderingPreset_v4.blend `
  --input output/meshy/MODEL.glb `
  --asset-name MODEL `
  --output-dir output/meshy/MODEL/Render `
  --quality final `
  --auto-prep `
  --prep-origin-mode ground `
  --frames 64 `
  --directions 4 `
  --animation-frames 16 `
  --passes object,shadow,light-alpha-reduced,light-alpha,mask `
  --material-report `
  --warn-alpha-materials `
  --pack-sheets
```

4. For dark vehicle-like models, run the asset pipeline lighting comparison before committing to a final render. The comparison renders preview variants only and never locks the final profile; choose the final `--lighting-profile` explicitly after visual/metric review:

```powershell
python .codex/skills/esir-asset-pipeline/scripts/run_asset_pipeline.py compare `
  --spec output/meshy/MODEL/asset.pipeline.json
```

Use `--lighting-profile rail-fill` as the normal dark vehicle starting point. Reserve `--lighting-profile gamma-rescue` for assets that stay too dark after safer previews, and reject or rework profiles that push `clip250_pct` near the comparison reject threshold.

5. Use the lower-level scripted renderer only when the user asks for a non-preset experiment or the task is debugging/import-isolating that renderer. This is not the ESIR smoke-test path:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background `
  --python .codex/skills/meshy-blender-spritesheet/scripts/render_spritesheet.py -- `
  --base-dir . `
  --input output/meshy/MODEL.glb `
  --output-sheet output/meshy/MODEL-sheet.png `
  --factorio-preset-defaults `
  --min-alpha-margin 16 `
  --fail-alpha-margin
```

6. Inspect the sheet visually before shipping it. If the model reads as zoomed out, too low-resolution, or black-on-transparent with weak contrast, render at least one tighter/brighter preset variant before staging.
7. If it is destined for Factorio, stage it through `$esir-factorio-asset-export` `render-bundle` before any mod wiring.

## Render Defaults

- Before a new final job/batch, follow [final quality and the timed choice](references/render-quality.md): ask regular final or ultra asynchronously, default to regular final after 60 seconds without a reply, and honor an explicit/already-made batch choice. Smoke/preview checks do not ask. Pass the selected `--quality final` or `--quality ultra` explicitly.
- The shared quality helper owns sampling, light bounces, denoising and ultra's 2x internal render with native-size output. Preserve Factorio lighting and color treatment. Inspect `render_quality` and timing receipts; `--no-denoise` bypasses compositor denoising too.

- Use the shared [render resource policy](references/render-resources.md): GPU rendering by default, CPU co-rendering off, and a 10% CPU reserve (14 of 16 logical CPUs here). The maintained scripts apply fixed threads plus Windows process affinity and Below Normal priority, and record the actual settings in each manifest. Keep long render jobs sequential.

- `factorioRenderingPreset_v4.blend` uses transparent Cycles output, 384px frames, 64-frame/8x8 sample sheets, upper-left lighting, lower-right shadows, and object/shadow/light/mask passes.
- The preset's embedded `Factorio` script provides a `Set Resolution` operator: it sets render resolution to `camera.data.ortho_scale * factorio_tilesize`. It does not auto-fit object bounds by itself; scripted preset renders now auto-raise ortho from preflight unless `--no-auto-ortho-scale` is passed.
- `render_factorio_preset.py` opens the preset, imports GLB/GLTF/OBJ/FBX, links meshes into `Object > Normal`, sets the preset props, replaces the rotator driver with the documented direction formula, unmutes selected compositor file-output passes, renders into `output/meshy/<asset>/Render/`, and can pack `.Sheets`.
- Compositor outputs use legacy `base_path` or Blender 5's `directory`, with `file_name` empty and pass item names retained. Never encode the output directory in `file_name`: a C: preset must also support managed D: scratch. The manifest records the actual output directory. `test_file_output_paths.py` covers both APIs and cross-drive routing; the first real output still needs its inventory checked.
- The preset `mask` pass produces `object_mask_0.png`/ColorMask-style output. Treat it as evidence until export review classifies it as a runtime-tint mask, manual post-processing source, or unused mask sheet.
- Use `--preflight-only` before expensive renders to check preset collections, selected compositor outputs, light groups, framing margins, footprint estimates, and material alpha/emission risks. Add `--fail-framing-risk`, `--fail-missing-light-group`, or `--fail-alpha-risk` when the gate should be strict.
- Use `--lighting-profile rail-fill` for the rail-car-inspired dark vehicle profile: moderate sun scale, strong world fill, rough non-metallic material lift, and no exposure/gamma shift. Use `gamma-rescue` only as a reviewed exception for assets that remain too dark; it can wash out black shells, glass, or high-emission surfaces.
- Use `--auto-prep` for conservative imported-model cleanup before preset placement: remove imported cameras/empty meshes, optionally delete named or unmaterialed helper meshes, normalize origin/size, optionally apply scale, and record the cleanup in the manifest. It does not decimate, join, rebake, or rewrite silhouettes.
- The optional `water-reflection` pass writes `WaterReflection.png`; stage it through `render-bundle` and emit it only when the target prototype should include `water_reflection`.
- The companion `Render.zip` is not a model source; stage its `.Sheets` output, or raw `Render/Object/*.png` folders, with `$esir-factorio-asset-export` `render-bundle` mode.
- `render_spritesheet.py` is a secondary diagnostic renderer for explicit non-preset requests, renderer-tool debugging, or import isolation. When it is used around ESIR assets, pass `--factorio-preset-defaults`, keep auto-ortho fitting enabled, and do not treat it as the smoke or final art path.

## Verification Command

Use the preset test cube to verify Blender rendering without Meshy credits:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background `
  --python .codex/skills/meshy-blender-spritesheet/scripts/render_factorio_preset.py -- `
  --preset-blend factorioRenderingPreset_v4.blend `
  --test-cube `
  --asset-name test-cube `
  --output-dir tmp/meshy-blender-spritesheet/test-cube-Render `
  --passes object,shadow,light-alpha-reduced,light-alpha,mask `
  --quality smoke `
  --pack-sheets
```
