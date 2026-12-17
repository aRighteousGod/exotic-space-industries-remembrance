# FLIP fluid assets

Use this workflow for coherent simulated liquid, foam, spray and impact motion.
It is optional; mechanical animation continues through the existing procedural
renderer. Keep scene construction and art direction in the asset's maintained
generator. Shared helpers own isolation, cache transfer and verification only.

## Toolchain and custody

New work uses `flip-1.8.9-blender-5.3.0`: the public GitHub source build with
Blender 5.3.0 for baking, geometry preparation and rendering. Its pinned source is
`838988ed13ad46114fec2168d7a94723bdfc4d9a`; the `v1.8.9` tag points to a separate
demo commit and must not substitute for this source. The local verified profile
is `output/flip189/toolchain-profile.json`. Build and rollback instructions are in
[the 1.8.9 build record](flip-1.8.9-build.md).

Keep `flip-1.0.9b-blender-2.93.18` for historical reproduction: portable Blender
2.93.18 bakes/freezes and Blender 5.1.1 verifies/renders. Other combinations need
their own native evidence; the launcher rejects unsupported version declarations.
Demo outputs retain their watermarks and are never shipping sources.

Use an ignored local JSON profile, supplied explicitly with `--profile`. Paths
resolve relative to that profile; job paths resolve relative to its `workspace`.
Required fields are `schema_version: 1`, an explicitly supported `backend`,
`package_type` (`full`, `source`, or `demo`), `workspace`, `managed_roots`,
`addon_root`, `executables.bake`, `executables.render`, `verified_files`, and
`evidence`. Executables have `path`, `sha256`, and exact `version`; verified files
and evidence entries have `path` and `sha256`. `threads` defaults to six.

Preserve approved downloaded sources. Use a separately verified addon working
copy for its installation marker. Record archive/extracted scan and provenance
references; clean malware scans do not authenticate unsigned native libraries.
The current local 1.0.9b source was explicitly accepted by the user after those
limitations were disclosed. That does not authorize unrelated downloads.

The launcher supplies process-local Blender config/scripts/data paths and disables
embedded scripts. It never saves global preferences or changes the parent's
environment. This is application isolation, not an OS security sandbox. Do not
invoke addon update buttons or incidental launchers. Keep paths short enough for
the legacy Windows toolchain; the launcher rejects overlong job paths.

## Plan and run

Shared scripts are under `scripts/flip/` in this skill. Host-side launcher commands
use the current Python interpreter; bake/freeze scripts use the selected backend's exact Blender.
Use new output revisions. Managed output ownership must already be established.

```powershell
python <skill>/scripts/flip/run_flip.py --profile <local-profile.json> `
  --stage bake --script <asset-builder.py> --output <managed-output> --plan `
  -- --output <managed-output>
```

Remove `--plan` to run. The builder receives `ESIR_FLIP_ADDON_ROOT` and
`ESIR_FLIP_PACKAGE_TYPE`. It owns scene setup, simulation parameters, bake invocation
and completion checks. `example_drop.py` is a small independent reference: a
translated domain with distinct foam/spray scales and materials, not a shipping
asset or a compulsory recipe. Bake success requires complete cache frame inventory,
not merely exit code zero.

Use `example_modern.py` for the bounded modern impact fixture, adding `--lifetime`
for solver-driven liquid removal. It authors native GN instancing with separate
foam/spray materials and scales; modern GN values use RNA properties through
FLIP's compatibility helper, not the removed modifier ID-property API.

Freeze modern scenes with `freeze_modern.py`, or legacy scenes with
`freeze_cache.py`, followed by `--input <scene.blend> --output <frozen.blend>
--poses 1,12,20 --components surface,foam,spray --prefix fluid_`, passed through
the same launcher with `--stage freeze`. Roles may be a subset of `surface`,
`foam`, `spray`, `bubble`, `dust`; the matching simulation components must exist.
Preserve authored final-render percentages and per-component settings. An asset
may explicitly override them before transfer, recording the override.

Verify with `verify_transfer.py --input <frozen.blend> --output <verification.json>`,
using `--stage verify --engine render`. This opens ordinary geometry without FLIP.
Feed the verified blend to the Factorio preset renderer's `--input` option. It
appends objects with their animation/material dependencies into the preset scene.
For a single-direction pose sequence, set `--frames` and `--animation-frames` to
the pose count and `--directions 1`; selected source-frame timing remains explicit
in the transfer manifest. General multi-direction animation remapping belongs in
the asset generator. If an
asset-specific renderer selects a naming prefix, pass that prefix when freezing.

`run_flip.py` records commands, hashes, exit status, elapsed time, output and log
locations. A zero exit and existing output are launcher checks only; each job's
manifest establishes its own stronger completion contract. `--plan` is read-only.

## Transfer contract

- Interpret scene units and time explicitly in the asset recipe; record simulation
  FPS, FPS base and source-frame-to-sprite mapping. Do not silently stretch a splash into a jet.
- Legacy whitewater is vertex-instanced child geometry. Realize actual dependency-
  graph instance matrices and compare counts to the loaded cache; do not apply
  domain/particle scale twice. Preserve original material datablocks rather than
  temporary evaluated references, which can become invalid.
- Modern whitewater must be authored in GN **Instancing** display mode. The adapter
  evaluates the complete modifier stack, adds a temporary Realize Instances node,
  and copies the resulting mesh with all data layers. Point Cloud and Volume modes
  are explicitly rejected; converting those render primitives to meshes would
  change their representation. Record GN inputs, component scales and material
  references. Public named attributes, including `flip_lifetime`, receive type,
  domain, count and value hashes; unsupported types fail instead of being discarded.
- Save a new scene containing only frozen meshes and dependencies. Do not destroy
  live cache objects under legacy material/dependency handlers. Keep source files
  untouched. The output contains no FLIP requirement, drivers or embedded text.
- Record geometry/topology/UV/material-index hashes, transforms, world bounds,
  material witnesses, source hashes and declared empty poses. Material witnesses
  normalize known Principled/Mix socket renames and Blender 5's inert default Thickness
  socket. They verify selected shared shader inputs and links, not arbitrary renderer
  equivalence; native/preset appearance still requires inspection.
  Transparent BSDF's unlinked zero Weight is internal and unavailable in the
  [5.1.1 node declaration](https://github.com/blender/blender/blob/v5.1.1/source/blender/nodes/shader/nodes/node_shader_bsdf_transparent.cc),
  so it is excluded from the cross-version witness.
- Preserve packed image dependencies. Asset-specific material preparation belongs
  in the caller's `prepare_frame` hook and is described in the transfer manifest.
- Nested shader groups receive recursive image/dependency checks. Shader object
  references, material animation/drivers and custom normals are rejected until an
  adapter supports them. Legacy custom color attributes remain rejected; modern
  supported color attributes are included in named-attribute verification.
- 1.0.9b lacks modern per-fluid lifetime. A deliberate offline drain can provide
  a VFX tail, but its timing can erase the connected body prematurely. Effective
  parameter clamps must be recorded, not inferred from requested values.

## Private licensed libraries

Licensed legacy assets live separately under `output/flip189/private-assets/`.
The 19 converted materials in `materials-v3/` are registered as a private Blender
asset library; originals and licenses remain in `originals/`. Keep contact sheets
and appearance comparisons outside the material asset folder. Blender 5.3 Cycles
can differ visibly from 2.93, particularly for glass/water; conversion is not a
promise of identical old renders.

All 19 files have individual GPU render evidence. `FF Water (ocean volumetric)`
exceeds the Cycles shader-closure limit (67 > 64); its production use is deferred
pending a shader revision. The other 18 rendered without that warning. See the
private library README for the contact sheet, old-renderer comparison and the
per-material verdicts; do not treat every converted shader as visually equivalent.

`migrate_presets.py` writes explicit setting mappings and private scene templates.
Fourteen named presets were translated and reopened with 540 setting checks. Their
reports enumerate deferred legacy display/timing fields and the removed smooth-
interface meshing property. The old global Default preset is deferred in favour
of current FLIP defaults. Templates are starting points, not newly validated fluid
recipes: author modern whitewater styling and perform an asset-specific bake.
Never include these raw licensed assets in the public source-build ZIP or mod packs.

## Review, recovery and verification

Keep bake, transfer, raw appearance, native appearance, performance and package
verdicts separate. Review complete cycles and composition at gameplay scale.
Verify source contact, loop/exit seams, useful frame occupancy, alpha edges and
intentional blank endpoints. No successful solver run approves visual quality.

Before retrying an interrupted job, inspect processes, receipts and frame/cache
inventory. Reuse completed immutable inputs only when their dependencies match;
keep failures as evidence and use a new output revision. Register and retire
reproducible intermediates through the existing housekeeping owner after consumers
finish. Keep installers/source packages separate from disposable caches.

Run `test_launcher.py` with `ESIR_FLIP_TEST_ROOT` set to the task's managed scratch.
It covers paths with spaces, relocated workspace resolution, changed/missing tools,
output protection and environment preservation on child failure/success. Then run
the independent drop, freeze both empty/nonempty poses, verify in clean Blender,
and inspect a small preset render. These checks establish reusable-tool behavior;
each actual game effect still needs its native behavior and appearance gates.
