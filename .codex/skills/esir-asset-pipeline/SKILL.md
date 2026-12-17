---
name: esir-asset-pipeline
description: "Orchestrate reproducible ESIR assets from Meshy, existing models or FLIP fluid simulations through Blender rendering, Factorio export, visual review and evidence-bound integration."
---

# ESIR Asset Pipeline

For NeXus particles, fluids, volumes, MPM or fracture, use the global
`$blender-nexus` skill and [NeXus adapter](references/nexus.md). Keep FLIP and
mechanical animation on their existing paths.

## Native test integration

At authorized shipping integration, plan `qc-quick -ChangedPath <task files> -PlanOnly`, iterate with quick checks, then run `qc-targeted` on the same shipping scope for asset checks and mapped fixtures. Follow [native testing](../esir-dev/references/native-testing.md) and entity presentation; full QC is explicit/release-only. Draft-only art, Meshy and Blender work retain staged-art validation. Native functionality does not establish rendered quality.

For animated asset reviews, [open the clip or timed frame sequence in Open RV](references/native-motion-review.md#open-the-review-in-open-rv). For defects in native motion, inspect the original PNGs at recorded simulation ticks. The shared [media-review workflow](../../../scripts/media-review/README.md) also supports crops, comparisons, persistent findings and the lightweight HTML viewer.

Use this skill when an asset needs a reproducible end-to-end dossier instead of isolated commands. It coordinates `$meshy-api`, `$meshy-blender-spritesheet`, `$blender-procedural-animation`, and `$esir-factorio-asset-export`.

For requested indexed PNGs or 256-color derivatives, use [esir-png-quantize](../esir-png-quantize/SKILL.md) as an optional staged conversion and comparison step. Keep related layers/frames in shared palette groups and special layers unchanged by default; PNG compression alone does not imply permission for lossy conversion.

## Hard Rules

- Before a new final-render job/batch, follow [final quality and the timed choice](../meshy-blender-spritesheet/references/render-quality.md). Ask regular final or ultra using the asynchronous question tool; after 60 seconds without a reply, announce and use regular final. An explicit or already-made batch choice satisfies the question. Smoke/preview checks and requested quality comparisons do not ask. Set the selected render section's `quality` explicitly; the CLI never blocks for input.
- Final/ultra settings, overrides, internal/output dimensions, denoising paths and actual resource/timing receipts flow into render manifests and the pipeline dossier. Use `estimate` as a workload comparison, not a duration promise. Keep existing lighting profiles separate from quality selection.

- Keep GPU rendering enabled and CPU co-rendering off. All maintained render helpers enforce the [shared render resource policy](../meshy-blender-spritesheet/references/render-resources.md): 10% CPU reserve, fixed worker limit, and Windows process affinity/Below Normal priority. Render sections accept `cycles_compute_device`, `cpu_reserve_percent` and `cpu_threads`; do not run heavy renders concurrently.

For simulated liquid, foam, splash or spray motion, read [FLIP Fluids](references/flip-fluids.md).
The shared launcher, cache freezer and clean-Blender verifier live in `scripts/flip/`.
New work uses the tested Blender 5.3.0 workflow and the separately identified
`flip-1.8.9-blender-5.3.0` source backend. Keep the legacy backend/profile for
historical reproduction. Licensed material/preset libraries remain private and
outside public add-on ZIPs and shipping mod folders.
They preserve authored simulations; asset-specific emitters, materials and timing
remain with the asset generator. FLIP is optional, not a dependency for ordinary
mechanical animation. Successful transfer is not visual or native-game acceptance.

- Follow [housekeeping](../esir-dev/references/housekeeping.md): protect source downloads, specs, dossiers and review state; register only new reproducible intermediates with retained QA/final-output evidence. Keep intermediate frames until their final render and QA consumers finish, then retain compact receipts and selected evidence without duplicate output trees. During authorized replacement, reconcile the touched shipping asset family and retire proven-superseded files, including partial promotion copies after failure. Automatic retention never prunes actual mod folders; leave `models/` alone.

- Default generated artifacts to ignored `output/meshy/<asset>/`.
- Keep durable asset-specific generators, replay scripts, and generator notes under `.codex/esir/asset-generators/`; keep hand-written prompt notes under `.codex/esir/art-prompts/`. Do not make `output/` the only home for source material worth committing.
- Use `plan` or `--dry-run` before any credit-spending Meshy step.
- Never store, print, or request Meshy API keys. Meshy helpers read only `MESHY_API_KEY`.
- Do not copy assets into ESIR graphics folders or edit prototypes unless the user explicitly asks after staging.
- Keep Factorio preset assumptions intact by default: orthographic camera, upper-left baked light, lower-right staged shadows, separate base/shadow/glow/light/mask layers, and preset-compatible sheet layout.
- Use the local `factorioRenderingPreset_v4.blend`, `render_factorio_preset.py`, and `Render.zip` conventions for Factorio-bound spritesheets unless the user explicitly asks for a non-preset experiment.
- Use [`esir-rolling-stock-render`](../esir-rolling-stock-render/SKILL.md) for train or rolling-stock body sprites that use `rolling_stock_template.blend`, Susanne precedent, sloped frames, or Spritter packing.
- For main-pack shipping graphics, keep staged filename and destination directory roots free of leading `ei-`; use `prototype_name`/`--target-prototype-name` for `ei-*` prototype identity.
- Classify every preset render output before promotion as base, shadow, glow/light, runtime color mask, water reflection, manual mask source, unused evidence, or baked color. Do not treat `object_mask_0.png` as wired just because it was staged.
- Runtime color masks default to owner-readability only: turrets, vehicles, rolling stock, train stops/remotes, force-facing logistics/control devices, and ownership-critical entities. Preserve baked ESIR color on neutral terrain, decoratives, resources, ruins, pure environmental/alien forms, and deliberately chromatic assets.
- Preserve every command and artifact path in the dossier so the pipeline can be replayed.

## Workflow

1. Create or update an asset spec.
2. Run `plan` to inspect commands and inferred paths.
3. Run `compare` before expensive dark-vehicle final renders. It previews `preset-default`, `rail-fill`, and `gamma-rescue`, writes metrics/HTML under `lighting-compare`, and never auto-selects the final profile.
4. Run individual steps until the output looks good. `render_preset` is the default final render path for Factorio-bound static or directional spritesheets. Auto ortho fitting is still required for static, procedural, and scripted preset renders; keep `min_alpha_margin`/`preflight_margin` enabled before export so the render expands only as much as needed to avoid clipping.
5. Run `qa` and inspect previews/bbox overlays. Enable `style` to compare staged PNGs against the local ESIR graphics baseline. Treat low frame occupancy, weak silhouette contrast, or black-material detail loss as a rerender cue rather than a promotion candidate.
6. Stage Factorio snippets and previews with the export step. Multi-sheet exports remain staged as Factorio `stripes`; runtime color-mask layers still require explicit classification and prototype wiring.
7. Enable `gallery` to write an HTML approval page with previews, warnings, snippets, and dossier links.
8. Enable `registry` to update the manifest-backed asset index with hashes, roles, QA status, and manual review fields; use the `registry` command to browse or mark queue status.
9. Use `batch` for sequential variant runs and `estimate` before expensive render batches.
10. Use the disabled-by-default `promotion` step only for dry-run copy/patch plans unless the user explicitly approves execution. `promotion` is excluded from `--steps all`; run it by name when needed.
11. When shipping entity assets or integrating prototypes is authorized, use [esir-entity-presentation](../esir-entity-presentation/SKILL.md) to reconcile custom death effects, hit effects, interaction sounds, Factoriopedia scenes, and variant inheritance. Draft-only work ends with staged evidence and integration notes; it does not trigger gameplay edits.
12. If authorized integration adds or changes Lua modules or modeled source ownership, complete the [header checks](../esir-dev/SKILL.md#runtime-script-comments) and [blueprint checks](../esir-conceptual-blueprints/SKILL.md), including companion-pack code. Keep machine-local evidence locations distinct from repository-owned handoffs. Native graphics or package checks do not verify these structural contracts; draft-only asset staging does not require new Lua ownership.

## Commands

Create a full example spec:

```powershell
python .codex/skills/esir-asset-pipeline/scripts/run_asset_pipeline.py sample `
  --asset-name threshold-array `
  --output output/meshy/threshold-array/asset.pipeline.json
```

Plan the run:

```powershell
python .codex/skills/esir-asset-pipeline/scripts/run_asset_pipeline.py plan `
  --spec output/meshy/threshold-array/asset.pipeline.json
```

Run selected stages:

```powershell
python .codex/skills/esir-asset-pipeline/scripts/run_asset_pipeline.py run `
  --spec output/meshy/threshold-array/asset.pipeline.json `
  --steps render_procedural,export,qa
```

Dry-run any execution:

```powershell
python .codex/skills/esir-asset-pipeline/scripts/run_asset_pipeline.py run `
  --spec output/meshy/threshold-array/asset.pipeline.json `
  --steps all `
  --dry-run
```

Compare lighting profiles before final preset renders:

```powershell
python .codex/skills/esir-asset-pipeline/scripts/run_asset_pipeline.py compare `
  --spec output/meshy/threshold-array/asset.pipeline.json
```

Estimate render weight:

```powershell
python .codex/skills/esir-asset-pipeline/scripts/run_asset_pipeline.py estimate `
  --spec output/meshy/threshold-array/asset.pipeline.json
```

Run declared variants:

```powershell
python .codex/skills/esir-asset-pipeline/scripts/run_asset_pipeline.py batch `
  --spec output/meshy/threshold-array/asset.pipeline.json `
  --steps render_preset,export,qa `
  --continue-on-error
```

Render a registry browser or mark a staged asset:

```powershell
python .codex/skills/esir-asset-pipeline/scripts/run_asset_pipeline.py registry `
  --path output/meshy/asset-index.json `
  --html output/meshy/asset-index.html
```

Stage the preset bundle through the orchestrator by setting `export.mode = "render-bundle"`. If `export.bundle` is omitted, it consumes `render_preset.output_dir`; pass `export.pack_raw_frames = true` to pack raw `Render/Object/*.png` folders.

Read `references/pipeline-spec.md` before authoring a complex spec or changing defaults.

## Dossier

Each run writes `asset.pipeline-dossier.json` beside the spec or under the asset output directory. The dossier includes:

- resolved spec
- commands planned or executed
- return codes and captured output tails
- discovered artifacts
- image dimensions and alpha bounds
- warnings and QA findings
- optional style reports, regression reports, approval gallery, render-cost estimate, and asset registry updates

Generated dossiers, manifests, galleries, and previews stay in ignored `output/` by default. Promote only deliberately curated provenance into `.codex/esir/asset-generators/` or another checked-in ESIR manifest path.
