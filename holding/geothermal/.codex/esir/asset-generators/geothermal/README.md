# Geothermal asset replay

Shipping ownership: **Graphics 7**, including geothermal feature sounds. On
November16 the user accepted the existing lance shadows as placeholder quality
and deferred further rendering. See `render-deferral.json`: preserve completed
frames, do not rerender the lance shadows, and defer additional Bloom/machinery
asset renders until reopened by the user. Continue non-render work. Historical
render commands and Graphics 6 references below describe earlier work only.
Use `ei_graphics_7_path` and the current exporters for every new promotion.

Sterile Barrier connection repair reuses five existing alpha sheet sets. Their
historical end labels are reversed relative to Factorio's wall slots; shipping
`geothermal-graphics.lua` swaps them and composes south-going bridges for corners
and T-junctions. Native north links belong to the neighbour above. The export
declaration excludes the old corner/T/filling sets; all 12 PNGs are retained in
the completion dossier before retirement. Dense interiors use native ground
filling. A later bespoke wall render must update the adapter and source geometry
together; do not replay the obsolete nine-slot mapping as a connection fix.
See the native `--asset barrier-matrix` workflow in the presentation QC README.

The completed lance motion may be packed with
`pack-render.py --render-region-exception thermal-lance-r3-placeholder.json`
(use the actual path to that declaration alongside the normal source/output and
visibility arguments). This is a narrowly bound acceptance of the existing
right-edge shadow defect, not a successful clipping check. The record binds the
user's decision, original completion receipt, 384 exact pass-image hashes, render
manifest and 128-frame diagnostic. Source-frame/crop margins, body/glow bounds,
other assets and other edges retain their ordinary guards. The crop manifest,
export witness and private native candidate all carry the placeholder exception;
the raw images and original failure receipts remain unchanged.
`machinery_export.py` independently rechecks raw render-region bounds in addition
to pixel equality and registration. `test_machinery_export.py` covers normal
rejection, exact acceptance, changed pixels/evidence, expanded scope, incomplete
replay, real pack/export CLIs and propagation into the native fixture. These host
checks do not constitute native composition or continuous-motion acceptance.

The November16 quench request is **on hold** after the user rejected its geometry
and requested a replacement-model prompt. That prompt was supplied. The latest
requested layout has exactly three front ports beneath the cross-handled valves,
no side/rear ports, and no assigned gameplay role for the third port. Continue
other work; do not resume this candidate or promote it. The following describes
the retained, unaccepted experiment only.

`prepare-quench-compact.py --input <retained prepared.blend> --output <new revision>`
preserves the body/vessels and authored motion, removes obsolete baked plumbing,
and prepares a compact5x3 candidate with a4.7x2.7 native-grid foundation. Native
assembler2 pipe pictures and covers own its two functional mouths in the private
`quench-assembly` presentation fixture. Native fit must pass before promoting the
geometry and artwork together. Current shipping art remains unchanged.

`render-machinery-batch.py --source-overrides <json> --roles base` permits final
base alignment before the full motion render. Overrides require explicit source
hashes and footprints; the ordinary batch still renders both base and motion.
Do not reuse old frames after geometry/occluder changes. The interrupted r4
thermal-lance render is a separate unchanged source. Its base and 59 original
motion frames were retained; recovery r2 added 18 before another interruption.
R3 completed all128frames by adopting77 and rendering only78-128. Its current
shadows are accepted as placeholder art; no correction render is required. Read the handoff and
`output/geothermal-completion-r1/lance-recovery-current.json` for authoritative
live state; never restart from the original 59-frame boundary.

The deferred five-organ Bloom correction uses regular final quality; its root
frames are retained, and the other four are unrendered. The remaining
14 machinery families keep their selected Ultra quality, excluding the lance and
held quench. Both use `blender_process.py` with Blender's fixed14-worker setting
and the documented child-local OIDN thread limit. The user rejected continuous
affinity polling; that watcher is stopped and the old polling code is archived.
The live lance keeps its already-bound14-thread renderer. The automatic r1
handoff was cancelled before Bloom admission; read the current handoff before
starting a replacement queue. Render manifests still own GPU/quality evidence.

The queued Bloom launcher also supports `-PlanOnly` to recheck the exact five
source/metadata/prior-manifest triples and selected settings without starting
Blender. `validate-bloom-pulse-render.py` gates each completed organ before the
next begins: prepared-source identity, actual child command, native14-thread
CUDA-only resources, regular-final quality, retained projection, and all32
original16-bit PNG frames per pass. Its synthetic host suite has10checks. These
receipts do not replace visibility, native composition or user pulse acceptance.

The user approved keeping current geothermal work on C: and archiving three
historical folders on D:. `archive-historical-work.ps1` is the narrow adapter for
the exact resumed/ultra NeXus dossiers and standalone multiplayer engine named
in its allowlist. Run `-Phase Plan`, then `Copy`, `Cutover`, `Retire`, and `Verify`
in order. Read `output/geothermal-completion-r1/storage-archive-r1` before retrying
an interrupted phase. Source identities, copied hashes, current render inputs,
original registrations and free-space observations are retained there.

This is separate from managed QC storage relocation. These three legacy records
are released through the existing housekeeping API and pinned as protected
evidence. The archive preserves historical C: readers with exact junctions only
after copy verification. Retirement removes individually verified originals
from a temporary sibling directory; it never recursively deletes a junction.
Old render/native verdicts remain unchanged. Do not place new work in an archived
dossier or use this adapter for compact managed runs, active sources, source mod
folders or the current lance. Fresh jobs retain the C:-first allocator and its
10 GiB reserve; the current lance stays on D: through completion.

`integrate-machinery-motion.py --declaration <candidate.json> --output-dir
output/meshy/geothermal/<fresh-revision>` stages only the selected candidates and
merges their catalogue rows, preserving every unselected installed row verbatim.
The declaration uses the same fields as `motion-assets.json`; that older file is
a historical survey selection, not the default for a new batch. Existing staging
must not be reused. `--execute` remains the explicit shipping-copy switch.

`machinery_export.py` checks the complete raw input inventory and every atlas
frame at original8/16-bit channel precision, including PNG color metadata. It
also checks native1x1/8x4 layouts, crop shifts, source hashes and matching recorded
base/motion projection, lighting and quality. These manifests do not record full
camera transforms: composed native review remains necessary. The accepted survey
entry and its earlier8-bit sheets are retained; do not re-export them solely to
pass the newer lossless gate. Run `python -B
.codex/esir/asset-generators/geothermal/test_machinery_export.py` for synthetic
mutation checks and a complete draft CLI export without touching shipping media.

Source prompts and the sequential Meshy catalogue live in
`../../art-prompts/geothermal/`. The local task and credit ledger lives in
`output/meshy/geothermal/meshy-ledger.json` under the repository root.
That staging tree is protected by asset run `40e2124259794403938358dd4c923979`.

## Current alpha integration

The user deferred pipe artwork and strict visual review in favor of completing code
and usable rendered sprites with placeholder models. `alpha-assets.json` selects
complete retained render sets; `integrate-alpha.py` packs them, builds icons through
the existing 128/64/32 workflow and stages a generated Lua catalogue. Pass `--execute`
to promote only its declared PNGs and catalogue. It does not spend Meshy credits.

`pack-render.py --alpha` still rejects incomplete passes, empty body frames, clipping,
inconsistent dimensions and oversized atlases. Its receipt explicitly records
`alpha_placeholder=true` and `visual_acceptance=false`; unreviewed empty effect
frames do not acquire approval. Partial lance motion remains excluded. The native
purge turret and mobile Bloom artwork remain functional placeholders.

## Deferred strict review workflow

The older survey/rig commands below are historical replay records, not current
appearance approval. Read `../../art-prompts/geothermal/review-standard.md` and
`review-findings.md` before reuse. Survey revisions r1/r2 retain the user-rejected
rooftop tube; r3 also exposed a cabinet-wall triangle during region removal.
`survey-station/native-overlay-r4` splits crossing faces before the local removal
and retains the cabinet, separate mast, tripod, recorder and probe.

1. Create a new immutable staging revision. `dependency-manifest.py` records the
   preparation/shared helpers, renderer/shared renderer and preset hashes.
2. Supply `--dependencies <manifest>` to `prepare-survey.py` and
   `render-geothermal.py`. The preparation receipt binds the paid source and saved
   blend; the render receipt binds that blend and dependency graph.
3. Use `geometry_review.py`/`audit-retained.py` for raw and evaluated topology,
   then `render-assembly-review.py` for clay and component-ID views. Diagnostics
   do not replace production cameras or native appearance checks.
4. `pack-render.py --visibility <json>` requires an exact pass/frame matrix and
   `render_manifest_sha256`. Each entry is `{"state":"visible"}` or a reviewed
   `occluded`/`not-present` exception with component-specific reason and proof.
   An exception needs a receipt for that render/pass/frame and a separate
   visibility/depth view. Empty ownership-mask frames are legitimate only when
   this evidence explains them. `ColorMask` has its own export role.
5. `scripts/qc/geothermal-presentation/render.py --draft-bundle <crop-directory>
   --connector-matrix` loads unpromoted graphics in a private native fixture.
   It captures regular pipes, disconnected caps and pipe-to-ground across six
   terrains/day-night. It does not certify untested frozen states or animation.
6. The persistent helper independently reviews actual evidence. `review_gate.py`
   checks the mandatory profile/view matrix, source/dependency/provenance chain,
   raw/evaluated component coverage, classifications and unresolved findings.
   A valid record requires real inspection; the checker cannot infer appearance.

`prepare-sockets.py` builds three procedural fallback families with straight and
downturn forms and frozen derivatives. Their current scenes remain uncalibrated.
No new Meshy request is needed for this kit. `test_review_gate.py` and
`test-geometry-blender.py` verify rejection/classification and non-mutating
geometry diagnostics, not acceptance of any production asset.

## Survey station geometry review

Preview task `01a1ab71-a378-70aa-ba96-9a7f384109e4` completed on November 5.
Its GLB is retained as `output/meshy/geothermal/survey-station-preview.glb`.
Four cardinal preset renders show the tripod, ground probe, enclosed instrument
housing and front cylindrical instrument. The silhouette is suitable for the
texturing pass. Mechanical part separation, port fitting and animation follow
after the textured source arrives.

Run this command from the repository root to reproduce the geometry review.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.1/blender.exe' --background --threads 6 --python-exit-code 1 --python .codex/skills/meshy-blender-spritesheet/scripts/render_factorio_preset.py -- --preset-blend factorioRenderingPreset_v4.blend --input output/meshy/geothermal/survey-station-preview.glb --asset-name geothermal-survey-preview --output-dir output/meshy/geothermal/survey-station/geometry-review --passes object,shadow --quality smoke --samples 16 --frames 4 --directions 4 --animation-frames 1 --initial-angle 0 --ortho-scale 5 --tile-size 64 --resolution 320 --grid 4x1 --pack-sheets --auto-prep --prep-origin-mode ground --prep-target-size 2.8 --prep-alpha-mode force-opaque --material-report --footprint-tiles 3x3
```

The render exits successfully with all four frames and separate shadows.
Blender reports an unavailable optional HIP library and a non-writable OptiX
cache in the restricted session. The retained manifest owns framing evidence.
Final render invocation should select a verified compute device explicitly.

Refine retry `01a1abe0-671d-7245-bd06-778662aa4e11` produced the retained textured
source. The first refine failed with a refunded service error. The request is
`../../art-prompts/geothermal/survey-station-refine.json`.

## Survey station final render and export

`prepare-survey.py` preserves the downloaded UV mesh and supplies separate
recording-drum, probe, inlet and status-light components. Its albedo adjustment
keeps the enclosing steel legible under the preset lighting. Prepared and
four-direction review files live under `output/meshy/geothermal/survey-station/`.

`render-geothermal.py` delegates camera, compositor and lighting to the shared
preset. It preserves parented mechanical components and tests all animated poses
against both signed edges of the centered camera. Tall ground-origin models can
otherwise fit the total projected width while extending beyond one frame edge.
The rig review needs `--auto-ortho-max 24` to admit the required fit. Framing risk
is a failing condition for final renders. The packing step also checks actual
rendered alpha margins.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.1/blender.exe' --background --threads 6 --python-exit-code 1 --python .codex/esir/asset-generators/geothermal/prepare-survey.py --
& 'C:/Program Files/Blender Foundation/Blender 5.1/blender.exe' --background --threads 6 --python-exit-code 1 --python .codex/esir/asset-generators/geothermal/render-geothermal.py -- --preset-blend factorioRenderingPreset_v4.blend --input output/meshy/geothermal/survey-station/prepared.blend --asset-name geothermal-survey-station --output-dir output/meshy/geothermal/survey-station/final-native-ports --passes object,shadow,light-alpha --quality final --samples 64 --cycles-compute-device cuda --frames 128 --directions 4 --animation-frames 32 --initial-angle 0 --ortho-scale 5 --auto-ortho-max 24 --tile-size 64 --grid 8x16 --pack-sheets --no-normalize --preset-world-strength-scale 3 --preset-sun-energy-scale 1.15 --material-report --footprint-tiles 3x3 --fail-framing-risk
python -B .codex/esir/asset-generators/geothermal/pack-render.py --source output/meshy/geothermal/survey-station/final-native-ports --output output/meshy/geothermal/survey-station/cropped-native-ports
python -B .codex/skills/esir-factorio-asset-export/scripts/export_factorio_asset.py render-bundle --asset-name geothermal-survey-station --output-dir output/meshy/geothermal/survey-station/native-port-export --filename-root geothermal-survey-station --factorio-var ei_graphics_6_path --target-prototype-type assembling-machine --target-prototype-name ei-geothermal-survey-station --prototype-mode machine --snippet-template assembling-machine --bundle output/meshy/geothermal/survey-station/cropped-native-ports --frame-width 250 --frame-height 235 --line-length 8 --frame-count 32 --direction-count 4 --animation-speed 0.18 --scale 0.4994595271674584 --shift 0.38239870048758534,-0.2497297635837292 --light-layer glow --light-source light_additive
python -B .codex/skills/esir-item-icon-prep/scripts/build_factorio_item_icon.py --source output/meshy/geothermal/survey-station/final-native-ports/Object/0001.png --output output/meshy/geothermal/survey-station/inventory-icon-native-ports.png --preview output/meshy/geothermal/survey-station/inventory-icon-native-ports-preview.png
```

The exporter emits a draft layout. Shipping registration uses explicit native
`Animation4Way` bands and additive blending for its black-based light pass.
The packed station uses 250 by 235 pixels per frame and 33.1% of the original
canvas area. Its native scale and shift come from the crop manifest.
Only the three final PNG passes and the 128/64/32 inventory strip are promoted.
Native run `db5798be1be34d78857919747a771387` captures four directions across all
six planets by day and night. All twelve captures have been visually inspected,
and all 96 native connection checks pass. Menu layout, minimum zoom and the
encyclopedia GUI retain separate acceptance gates.

The user's subsequent close-zoom review identifies excessive south-facing port
projection, a housing-side gap and a disconnected square frame that the earlier
visual review missed. Survey station appearance is therefore open for revision.
Native connectivity evidence remains valid. Proposed underground-style edge
connectors and the mesh inspection are recorded in
`../../art-prompts/geothermal/port-design-review.md`. That proposal has not been
promoted or selected as a final replacement.

## Rig derivatives

`prepare-rigs.py --asset <name>` builds the basic and advanced families from
`boring-rig-textured.glb`, and the lance and abyssal families from
`thermal-lance-rig-textured.glb`. Fixed UV geometry is retained. Named
`geo_motion_` components identify the carriage, spindle, lance, shields and
sealing jaws. The basic rig has reviewed fixed and moving passes under
`boring-rig/final-base` and `boring-rig/final-motion-region`. Its layered gallery
is `boring-rig/layered-review.png`. Native worker-layer integration follows the
current lifecycle acceptance run. The remaining three variants are rendering.

Render the public body with `--asset-role base --frames 4 --animation-frames 1`.
Render its worker with `--asset-role motion --frames 128 --animation-frames 32`.
Both use four directions, 64 samples, CUDA, the existing Factorio preset and a
64-pixel tile target. The motion render computes a region spanning all animated
poses and their projected sun shadows. It retains the original canvas origin.
The packer rejects alpha touching either the full frame or the motion region.

Pack each role with `pack-render.py --split-directions`. Each direction receives
its own `.Sheets` bundle. Static sheets use one column. Animated sheets use eight
columns and four rows. Each bundle passes through `export_factorio_asset.py
render-bundle` before promotion. The body and moving layers keep their respective
crop shifts, which align them to the same native entity origin.

## Shared machinery derivatives

`model_parts.py` owns source normalization, retained UV materials, named mechanical
parts and native-grid pipe collars for the remaining machinery families.

- `prepare-wells.py` derives production, reinjection, sealed-loop and heat-export
  completions from the shared pressure-wellhead source. Blind inspection covers
  distinguish the original flange from the connected manifolds.
- `prepare-processors.py` fits the exchanger, binary turbine, condensing turbine
  and service skid. Primary and secondary exchanger circuits have separate visible
  manifolds. Fans, the turbine shaft and dosing piston are named motion components.
- `prepare-support.py` derives the relief stack and captured-vent hood from one
  valve-block source, and prepares the pylon's rotating field rings.

Each command accepts `--asset <name>` after Blender's `--` separator and writes
`output/meshy/geothermal/<name>/prepared.blend` with a source-hash sidecar.
Four-direction review images remain in `family-review` or `connected-review`.
These staged families require final frame export and native visual acceptance.

## NeXus foam source comparisons

The current completion batch selects **ultra**, four landing variants and explicit
`all-available` GPU memory use. Six CPU workers and sequential heavy jobs remain.
`render-purge-nexus.py` accepts a clean-verified presentation derivative, binds its
inputs and uses the maintained preset. Pass quality and memory policy explicitly;
its fixed camera must pass framing before rendering. `render-purge-cycles.py`
accepts the same quality/policy choices for the replacement model. The shared
PNG crop/packer preserves8/16-bit channels and metadata; production equality is
checked at original precision rather than through an8-bit review image.

`spine-lobed-dense` is an unapproved structural candidate: unequal aperture lobes
retain a connecting web, change its opening smoothly and start limited sheeting
within the retained axial span. Sampling stays72000/s. Earlier swept/convex
sources and their evidence stay immutable; source success is not native approval.

`purge-nexus.py` owns the task scenes, native cache custody and generator-disabled
replay. `prepare-purge-nexus-flight.py` makes a translation-only source comparison;
it does not turn a finite capped jet into an accepted looping stream.

The retained 14-degree `flow-probe-free` / `flow-probe-apic` pair isolates random
birth divergence from fluid solving. `spine-convex-dense` and its packet counterpart
instead emit from a shallow oval surface with spatially correlated outward normals.
Optional `flow_viscosity` is an explicit comparison input, not a silent change to
the earlier candidates. Inspect age/distance bands and original-bake witnesses
before spending time on an unchanged source render.

`spine-swept-dense` and `packet-swept-dense` keep the dense constant-rate emission
while animating only the convex source's normals with declared correlated motion.
The sweep uses a 32-frame period. Inspect downstream widths and center movement;
a wider sampled envelope can still contain a waving tube. The swept profile also
declares a paler, less transmissive material, so rendered comparisons are not
motion-only. Keep the stationary turret and native transport unchanged.

`split_secondary=True` is an explicit source probe routing native Foam and Spray
to separate emitters. It preserves flow/emission settings, includes both outputs
in cache witnesses/transfer inventories, and shares the authored secondary
material. Measure the actual class populations before choosing travelling detail.
Uniform radii in the older combined output do not establish class membership.
The baseline split-output probe has no Spray or sheet particles at the sampled
production frames. `spray_probe=True` (requires split outputs) disables Foam and
tests documented Spray air/crest/vorticity creation terms with the fluid unchanged.
It is a qualification experiment, not an accepted travelling-detail source.
Two short `secondary_probe` controls record native per-emitter witnesses every
frame through25: `foam-to-spray` sends working Foam into the dedicated Spray
destination; `spray-unbounded` sends Spray through the working overall output
with domain containment disabled. Both explicitly pin class transition to None.
They diagnose routing/creation/removal without claiming complete tails or art.
The completed routing control admits15,888 Foam particles to the Spray-named
destination; the unbounded Spray-creation control remains empty through25.
`foam-auto` instead enables native class conversion with a one-frame hold and
zero color-blend delay, explicitly in Frames. Diagnostic red Foam / green Spray
shows conversion **within the original emitter**, with unchanged radius. Never
infer the later class from emitter ownership or radius alone.

`secondary_transition=True` retains that class metadata in a complete finite
packet with baseline creation terms. Authored materials do not consume its RGB.
`inspect-purge-nexus-secondary.py` compares every original-bake channel witness
before examining class colors and same-emitter ID continuity. Use native emitter
identities, not generated PointCloud names; empty diagnostic maps must fail.
Particle preparation's `--secondary-class spray --secondary-witness <receipt>`
selects the converted breakup through per-point visibility. It verifies the
frozen IDs/RGB against the bound native receipt and preserves raw components.
This is a new travelling-detail candidate, not approved appearance.

Keep revision/object names short: one retained native cache write failed with a
259-character body path before longer secondary paths could be written. A short
retry later completed after resource recovery; path length is the supported
hypothesis, not a separately isolated engine limit. Retained test scenes also
hold native pipelines. Finish jobs, save owned work, then release only explicitly
identified task-scene pipelines before another heavy job; never release the
arrival scene or all pipelines indiscriminately. Keep the1GiB guard unchanged.

Landing preparation now records `--pore-seed` (default11011, never zero).
Blender vector-noise offsets otherwise depend on process start time. Run
`check-purge-nexus-landing.py --input <independent-poses.blend> --output <fresh.json>`
in two clean Blender processes to compare actual source54 opacity functions.
The fixture also checks direct/warm evaluation and an alternate-seed control.
It does not replace production-CLI, clean-transfer or rendered acceptance.

`prepare-purge-nexus-spine.py` extracts one fixed interior interval, straightens
its shared ballistic centerline, and transforms retained velocity consistently.
Supply33 consecutive poses:32 production frames and the natural next-frame
reference. `review-purge-nexus-spine.py` compares the loop transition with ordinary
neighbors. `pack-purge-nexus.py` retains all33 in provenance but only packs32.
This does not establish appearance when native stream links overlap/stretch.

`prepare-purge-nexus-particle.py` separates the finite packet's bulk travel from
its local breakup. Source8..10 serves the existing native three-frame loop;
11..39 serves the exit. The body's source24..30 fade precedes mesher disappearance;
secondary spray fades at30..39. Both velocity and position use the same track.
Body opacity is an explicit preparation input; zero retains the primary geometry
in provenance but makes it invisible, isolating secondary travelling breakup.
Transparent-pose declarations follow the actual component populations/opacity.
Keep source/replay qualification,
clean material/attribute reload, rendered exit review and native accumulation
as separate gates. Never change transport timing to conceal a source defect.

The native landing catalogue accepts `splash` plus contiguous `splash-2`,
`splash-3`, `splash-4` packed directories. Pack each with `--family splash`; each
retains independent preparation, raw pixels and verification custody. The staging
adapter records the later entries as `additional_splashes`. Native explosion
animation variations select one whole animation per cosmetic event, with the
same complete inventory for full and softer sustained hits. Promotion now requires
three or four reviewed variants. This count alone does not prove distinct motion,
native selection or appearance; review every footprint and collapse, plus repeated
native impacts. Do not vary gameplay radius or duplicate gameplay actions.

New staging records `purge.impact_radius` from the sole gameplay configuration
owner and pins that file's hash. This is the intended comparison radius, not a
review result. Final promotion also requires `impact_footprint_receipt`, included
in the `impact_footprint` gate's evidence. `validate_impact_footprint` defines its
schema: catalogue/owner hashes, exact-engine run and input identity, native
config/damage/guide observations, and every landing atlas with paired clean and
diagnostic peak/collapse captures. Two reviewers must accept the stated method
and substantial-radius interval, excluding stray droplets and mist. Do not use
the sprite canvas or offline shell-area proxy as a native footprint measurement.
The private renderer's `--foam-footprints` mode instantiates each exact landing
atlas separately over an ordinary machine at ages14/15 and32/33, retaining its
catalogue identity, scale, shift and actual circle radius. Promotion cross-checks
each unique capture against the native marker and retained image hashes. This
isolated appearance evidence complements the ordinary mixed-variation firing
matrix; it does not prove targeting, transport or random-selection behavior.

Completed footprint captures can survive a benchmark-only tooling correction.
The new review must pin the original captured catalogue as `native_catalogue`
and provide a two-reviewer `tooling_reuse` record with both catalogue hashes and
the exact changed implementation and source paths. `footprint_native_catalogue_hash`
requires complete catalogue equality except `implementation`, `completion_binding`
and the one binder source hash. Source inventory, ordering and every other source
record remain identical. Implementation inventory must be unique and identical,
with hash changes confined to `visual-purge-performance.lua`, `performance.py`
and `integrate-purge.py`; only `bind-purge-completion.py` may change among source
hashes. Art, gameplay, the footprint fixture, renderer and native client remain
identical. All
ordinary radius, variant, age, guide and retained-image checks still apply.
The original report keeps its original catalogue/run/input hashes; never relabel
an old execution as a new capture. This exception preserves completed evidence
when only benchmark activation or validator custody changes.

Keep the original radius log available until promotion consumes it. A task-owned
run may be pinned through the normal housekeeping helper while that consumer is
pending. Export byte-identical report, marker, catalogue and log evidence with
their hashes before normal unpin/compaction; an exported audit receipt is distinct
from replaying a report whose embedded original log path has been compacted.

The landing source comparison `impact-sheet-dense` retains112,000 samples/s,
.0125 particle radius and.04 APIC grid, while lowering its source to.55, using
a-.45-radian downward angle and ending emission at10. This reduces offline
application volume; native consumption and damage are unchanged. Qualify the
shallow control before running `impact_layout='fan'`, `'split'` or `'tongue'`:
one smooth lateral sweep, a rounded off-center floor relief, or an area-preserving
wider/thinner aperture with an opposite sweep. The relief is offline collision
geometry and never exported. Keep a connected spread, one common impact center
and scale; select each useful peak from evidence rather than always holding18.
These are authored source variations, not rotations of the same round splash.

`check-purge-terminal-visibility.py` can reconcile a retained landing render whose
terminal declaration missed native body extinction and already-zero secondary
alpha. Run in clean Blender against the exact prepared source and completed raw
render. Its receipt inventories every component's shader alpha input and rendered
zero alpha. `pack-purge-nexus.py --terminal-visibility` accepts only a contiguous
terminal run with matching source/preparation/render hashes; the catalogue pins
that receipt. Interior blanks remain fatal. This changes neither source pixels
nor geometry and is not appearance approval. New preparations declare endpoint
visibility from their actual attributes rather than only the requested fade end.

The shallow control can declare spreading readability openings with
`--opening-start 16 --opening-coverage .13 --pore-softness .12`, holding source21
and using `--spray-tail 6`. A bounded solve targets area-weighted shell-projection
opacity, with world-fixed pores continuous into collapse. Receipts distinguish
missing eligible area from measured coverage. This proxy does not establish
native visible union area, connected appearance or gameplay radius. Keep the
source solve unchanged and review the derivative before baking other layouts.

`spine-lobed-dense` reaches a median2.22x projected nozzle width in its first
complete preview, but main/independent review rejects the flat tapered strip.
`spine-folded-dense` retains that source/material and introduces the qualified
Simplex acceleration inside the retained segment: call with explicit
`disturbance_strength=8`. Its box is centered at(0,1.65,1.9), size(1.4,1.6,1.4),
axis factors(.65,0,1). Primary/sheet groups receive it; secondary particles do
not. These are native coefficients, not qualified physical acceleration units.
Require fresh original-bake replay, transfer, local-width, loop and appearance
evidence. The earlier force box atY3.35 lay beyond most of the opaque segment.

Folded R1's complete33-pose review also rejects its bright flat strip. The next
structural candidate, `spine-rolling-dense`, replaces the20/6-degree lobed fan
with a fixed oval and an animated positive-definite curvature field. Only source
depth changes: the measured aperture X/Z envelope and72000/s rate remain fixed.
Its18/16-degree principal divergences and cross term rotate the birth-normal
field over32frames. Keep explicit `disturbance_strength=8`, material and render
inputs unchanged. Source-key normals must remain forward, below35degrees, and
close after32frames. These mathematical bounds do not qualify native evaluated
motion or appearance; require new bake/replay, interior cross-section witnesses,
clean transfer and visible rolling depth before native admission.

`measure-purge-landing-anchor.py` measures the held largest grounded primary
component in clean Blender. It projects the absolute XY face-area centroid at
Z=0 through the source preset; secondary spray is excluded. A fresh receipt pins
preparation, render, packing, atlas and generator. `integrate-purge.py
--landing-anchors <receipt>` adds `(canvas_center-anchor_pixels)*scale/32` to
the preserved crop shift for every pose. Pixels and scale remain unchanged;
every staged landing variant needs a measurement. The private fixture anchors
its burst/guide/camera to the witness machine's actual position. Neither a
centroid measurement nor four successful captures approves visible coverage.
Evaluate the owning scene at the reference pose before reading any hidden-object
matrix. Initial anchor R1/R2 proved that opening a library blend alone can leave
an identity matrix until evaluation. New receipts pin the evaluated matrix/pose
against preparation metadata. `check-purge-render-anchor.py` traces the actual
preset setup and can render isolated primary/secondary/combined diagnostic stills;
its initial matrix-only trace cannot independently validate a claimed centroid.

Landing preparation accepts explicit `--ground-scale X Y` and `--height-scale`
presentation transforms. Defaults preserve prior geometry. Apply them uniformly
to every component around the recorded source center; original solve, topology
and attributes remain immutable. New matrices, owning scene and visibility are
bound in the preparation. A changed transform invalidates the old render/anchor
and requires native footprint review; it cannot silently change gameplay radius.

`review-purge-native.py --run <closed-id> --video` adds a silent lossless60fps
review derivative beside the retained PNG/HTML evidence. Each screenshot is held
for its recorded tick interval; there is no interpolation, and the last sample
has an explicit two-tick hold. Source hashes, encoder identity and mapping are
retained. Video creation does not establish actual playback acceptance.

The private `render.py --foam-density-probe` comparison changes only premultiplied
spine alpha from.20 to.35. Eight turrets start together in four grass/snow,
near/far cardinal/oblique contexts; both members of each pair are captured on the
same33 ticks. Native assertions require matching discharge age and final damage/
fluid debit; retained per-sample deltas disclose native trajectory variation.
Complete resolved stream/attack inputs stay in the engine log.
`--foam-packet-probe` instead compares full, quarter and disabled travelling
detail at the current spine opacity across12 turrets and396 captures. Shutdown
drains every `LuaEntity.fluids_count` storage, including the turret ammunition
buffer. Twelve zero-fluid/quiet-tail checks precede the paired terminal damage
and consumption checks. Native speed variation remains visible in intermediate
impact ages.

`render-purge-nexus.py --preset-world-strength-scale` forwards an explicit
non-emissive fill override to the existing preset renderer. Its default is1.
The bound command and final render manifest record the selected value. Retain
the same prepared geometry, camera and source timing for lighting comparisons.
Use this once to diagnose attenuation, not to claim that opacity fixes geometry
or replaces full playback. The older six-balance comparison changes packet alpha
as well and cannot isolate this question.

`--foam-onset-probe` captures the authored spine and a same-sized UV strip at
19 matched debit ages for east/southeast launch. Actual source events, measured
lip positions and the separate launch age remain in the native receipt. The
strip preserves the original texture dimensions, scale, shift and native
transport. It isolates longitudinal placement before any source-offset change.

The ordinary purge matrix uses inverse projection to visit every authored head
once and verifies its actual native orientation. `--foam-moving` records96 frames
of a commanded carrier crossing north, with launch, debit and damage telemetry.
`--foam-rescue` records a supplied cannon destroying a real owner-registered
cocoon around an assembler. Contact preparation is accelerated and disclosed;
death attribution, original identity, recipe, inventory and flags are checked.
`--cold-states` captures32 actual Aquilo cold/thaw views, recording whether the
unchanged cannon can freeze separately from its connected stock pipes. These are
separate private runs. `--asset scenes --draft-bundle <purge>` applies that exact
catalogue before executing the authored encyclopedia scenes.

`measure-purge-landing-anchor.py --variant splash|splash-2|splash-3|splash-4`
names the independently measured atlas row. Combine rows only when their method,
coordinates, generator and clean-Blender identity agree, preserving every bound
source path/hash. Each atlas still needs its own substantive-footprint review.

`prepare-purge-nexus-particle.py --secondary-radius-scale` scales copied native
whitewater radii after the original-bake class/identity checks. Positions, IDs,
source timing and native transport remain authoritative. The explicit multiplier
is recorded in the preparation manifest and checked by clean reload. Default1
reproduces the earlier treatment.

Rolling source `rolling_profile='bounded'` is the next structural comparison,
preserving the baseline default for retained reproduction. Its normalized normal
field uses24/22-degree coefficients,8% modulation and.06 cross curvature instead
of18/16,18% and.16. The actual normalized principal slope range is approximately
19.69–26.29 degrees, not22–24. This raises the source spreading floor and reduces
anisotropy while retaining the fixed nozzle,72000/s,32-frame period and force8.
Clean aperture preflight checks all33 source poses for the bounded profile.
Fresh native solve/replay, transferred local width and appearance remain required.
The .35 spine tint is provisionally selected from native `e7f56dec`, with packet
unchanged; those stills do not approve the remaining necks or full motion.

Replacement turret rendering now writes a frame journal after each successful
Blender frame and all requested PNG passes. `render-purge-cycles.py --resume`
reopens the exact output with the same arguments, checks source/preset/renderer/
quality/resource hashes, and skips only journalled, unchanged frames. An interrupted
uncommitted frame is rendered again. Completed roles also retain manifest hashes.
No-journal historical frames remain evidence; do not adopt them as completed work.
This changes job recovery only, not camera, geometry, lighting or quality. Keep
heavy jobs sequential, and inspect live process identity before resuming.
The replacement launcher's common camera now rounds upward to an even delivered
canvas at64 pixels/world unit. Actual ultra output rounded the odd617 target to618;
the journal rejected it. The corrected scale9.65625 gives exactly618 delivered/
1236 internal pixels without changing model scale. Keep failed R2 evidence and
start a fresh revision; no mismatched or unjournalled frame is adopted.

Purge NeXus renders use `render-purge-nexus-preset.py` around the shared preset.
It evaluates every nonempty declared pose and checks signed camera edges about
the fixed effect origin. Width/height alone missed sparse off-centre spray in
ground landing R1 pose15. Explicit inadequate framing now fails before rendering
and leaves `purge-framing.json`; widening the canvas keeps the same pixels per
world unit but invalidates the old packing/anchor. The clipped R1 is retained as
rejected packing evidence, never silently trimmed or admitted as an unclipped atlas.

Object-only purge renders validate the active compositor's complete ancestry and
disable view layers absent from that output. A common region covers all visible
poses and requests one world unit of filtering margin, retaining the full transparent
canvas, camera, source scale and selected quality settings. Its bounds and layer
flags, requested margin and actual minimum padding live in `purge-object-render.json`
and the render manifest. The canvas limits padding for already tightly framed
inputs; the three qualified landing sources preserve the complete margin. The retained
full-canvas/region/Object-only ultra comparison records tiny pixel differences
with identical silhouette bounds. Final per-frame edge checks and native review
remain required. Other pass combinations retain their existing rendering path.

`scripts/qc/geothermal-presentation/render.py --asset purge --draft-bundle <fresh>
--foam-performance 1|8|32 --engine <2.1.24>` runs one private graphics benchmark.
Use `--plan` first. The fixed32-body/target scene,1600x1000 camera,daylight and
zoom.4 remain identical; only the selected supplied population changes. Actual
stream impacts refresh native sterile-ground accounting. No screenshot work runs
during measurements. After600 uninterrupted firing ticks the fixture writes its
warm marker; after3000 ticks it writes its terminal report but continues refill,
healing and firing until the engine's3600-tick clean exit.

The shared native client retains the fully flushed `--output-perf-stats` CSV,
source identity, command and observed marker times. Require at least20 observed
seconds from warm to terminal and host polling gaps below2 seconds. The analyser
selects a contiguous10-second gameplay tail after excluding the final1 second;
it never joins loading gaps, discards slow frames or rejects legitimate zero
timing counters. CSV rows have no game tick: this is steady-state frame-cost
evidence, not tick-aligned combat tracing. Report CPU/GPU drawing costs separately
from flip/sleep/presentation waits. Repeat matching baseline/candidate scenes at
least three times per population with all other heavy jobs paused.
The optional `--foam-performance-night` uses actual frozen midnight for a matched
nozzle-light cost comparison. Record the native daytime/darkness alongside each
result; keep matched trials on the same setting.

Before the warm marker, a private export profiles the bounded sterile cleanup
owner on copies of the native-generated ledger and queue. Three warm-up drains,
twelve measured drains and an empty-queue control retain per-dispatch timings.
The synthetic cleanup tick is the snapshot's latest expiry. Copying, assertions
and logging stay outside each timer, and the live ledger must remain unchanged.
Report this owner-cost measurement separately from graphics frame cost. The
single-front native fixture checks expiry after the real ten-minute interval.

`--foam-night-cycle` captures the production light across eight chassis bearings,
head turns and a240-tick stopped tail. It uses actual frozen midnight with no
screenshot daytime override and cycles all six terrain artworks. The near/far
matrix assigns its six terrains independently of the64-heading sample stride.
The older `--foam-night-light-probe` retains the
three-way experimental comparison. Both require independent appearance review.

`--foam-parity` measures two finite30-unit supplies against one healed native
Bloom target, with starvation, restart and settled projectile tails. It retains
exact debit/launch times, consumed fluid, damage, ground/sterilization events and
cosmetic birth counts without screenshots. Run matching baseline and final
catalogues under the same implementation, then compare their receipts; a single
passing run does not establish cross-catalogue parity. The graphical performance
window remains a separate unchanged workload. This private unregistered target
proves treatment-effect delivery, not changes to the owner's sterility/member
ledgers; the registered Bloom and multiplayer fixtures cover that behavior.
A stationary stream may consume many paid shots per launch. Both finite-supply
windows must launch, and both quiet tails must stop damage, arrivals and cosmetics.

`scripts/qc/geothermal-presentation/compare-purge.py --baseline <run>
--candidate <run> --output <fresh-json>` compares the identity-bound native
traces. `summarize-purge-performance.py --trials <trial-folder> --output
<fresh-folder>` retains all24 matched trials, paired timing differences,
expiration profiles and compressed atlas sizes. Its summary needs a performance
review; file sizes do not measure VRAM and sampled timing does not approve motion.

After reviewed promotion, use `scripts/qc/geothermal-presentation/render.py
--asset purge --shipping-bundle <accepted-bundle> --connector-matrix
--foam-matrix --foam-playback --engine <2.1.24>` for actual shipping-path captures.
The accepted catalogue supplies the64-heading capture inventory, but its draft
graphics are never applied. The verifier hashes installed Graphics7 media and
asserts that the loaded shipping catalogue and native prototype paths match.
Private presentation probes cannot be combined with this mode. `--asset scenes`
also accepts it for the authored native Factoriopedia scenes. Draft and shipping
receipts remain separate; a planning-only success does not establish promotion.

The final spine export can use `pack-purge-nexus.py --endpoint-feather .2
--crop-reference <reviewed crop-manifest.json>`. It retains original render frames,
an untreated atlas and its crop manifest, then creates a separately verified alpha
derivative through `spine_alpha.py`. RGB bytes, PNG color metadata, native scale
and shift remain fixed. The reviewed rectangle must contain every rendered pose
with two clear pixels at its edges. The final catalogue validates the original
packing evidence and the declared transform independently. A new crop requires
another native alignment comparison.

`inspect-purge-motion.py --run <native-run> --kind foam-playback --samples 12 48
--output <fresh-output>` provides direct frame inspection without a desktop player.
It checks the native receipts and every original image hash, retains exact ticks,
and writes neighboring frames at their original pixel size. `--ticks` selects exact
captured times instead; `--crop left top right bottom` focuses an explicitly chosen
region. Omit selection to inspect the four largest measured image changes. Flags
locate intervals for review and carry no automatic defect or appearance verdict.
`--zoom 2` uses nearest-neighbor enlargement for the display panels; metrics still
use original pixels. The shared playback page supports previous/next frame and
loop-start/end controls, with exact recorded ticks and normal/quarter speed.
The original native image sequence and tick-paced playback remain authoritative
for timing. Continuous playback acceptance must still identify its actual viewer
or human observation; contact sheets cannot silently satisfy that requirement.
