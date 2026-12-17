# Bullet impacts

SALVO owns the current 88 impact sheets in `graphics/bullet-impacts/` and their
atlas table in `lib/bullet-impact-assets.lua`. ESIR retains its Original bursts.

## Flight-to-contact production

The flight-to-contact work uses the accepted `nexus-vivid-r1` flight and
impact manifests as its comparison baseline. Its render and review directory
is `output/bullet-impacts/coherence-r1`. Each selected source identifies the
native scene and its Ultra render independently, so an unselected experiment
can remain available for comparison.

The impact recipes live in [coherent_impacts.py](../bullet-visuals/coherent_impacts.py).
One native pose supplies each game tick. ExplosiaFX supplies the chemical gas
and heat fields. Separate, time-aligned native generators supply the wet
surface, flakes and cinders. Piercing reuses the original 16-bit passes and
grades their color and opacity at the existing positions.

Lean uses 12 ticks for every family. The Standard duration follows the material.

| Standard duration | Families |
| --- | --- |
| 24 ticks | Firearm, piercing, uranium, arc |
| 36 ticks | Compound, cryo, oxyfluoride, morphium, neutron |
| 48 ticks | Corrosive, hexafluoride |

[coherence_worker.py](../bullet-visuals/coherence_worker.py) takes a run root,
an explicit JSON task list and a fresh batch name. It launches one private
normal Blender session per source, waits for the cache, verifies the exported
components and runs the Ultra renderer. A stopped task keeps its receipts.
The optional `--after` argument waits for the named predecessor to complete.

[coherence_viewer.py](../bullet-visuals/coherence_viewer.py) builds the
self-contained three-way comparison. Use repeated `--preview` arguments for
individual candidate render directories or supply the packed run root for
all eleven families. Open the [viewer launcher](viewer.html) to compare the
same incoming round against Original, previous custom and revised custom
impacts. Original reproduces its burst texture. Its in-game smoke, light
and placement come from Factorio. The final run also includes
`media/ESIR-Flight-to-Contact.webp` for an eight-second view of both
Standard variations.

[coherence_pack.py](../bullet-visuals/coherence_pack.py) packs the selected
native poses and both graded piercing layers. Its `audit`, `dry-run` and
`promote` actions bind acceptance to the selected sources, packed manifest
and replacement inventory. The archived full-set production below reproduces
the earlier art.

## Original custom set

The approved **Industrial + anomalous** impact set covers all eleven magazine
families. The accepted firearm, corrosive and morphium pilot is reused unchanged;
eight additional families complete the set. SALVO owns the shipping atlases.

Arc's subsequent [vivid corona revision](../bullet-visuals/VIVID.md) replaces its
eight atlases with local branching discharges. The other ten families remain
unchanged. Both tiers still advance one frame per game tick and end transparent.

## Selected contract

- Initial contact burst and local impact smoke only. Preserve damage, slows, DOT,
  attached statuses, muzzle flashes, target-native `activate-impact`, scorchmarks,
  offsets, probabilities, repeat counts and trigger gates.
- Startup `ei-bullet-impact-style`: **Original**, **Custom (Lean)** and
  **Custom (Standard)**, with Standard as default. Original retains the existing
  effects, including their smoke, light and timing.
- Independent `ei-bullet-impact-scale`: default 1.0, range 0.25–2.0, inactive for
  Original. Bullet body and flight-effect scales remain independent. Impacts also
  work with flight visuals Off.
- Lean: 12 frames / 0.2 seconds. Standard: 24 frames / 0.4 seconds. Two variations
  per family and tier, separate base/glow layers, 60 fps, Ultra, 256 px output /
  512 px internal. The complete set contains 88 lossless 16-bit atlases.
- Compact contact signatures with solid shaded faces and restrained interior
  highlights. No outline geometry, broad shock rings, false area-of-effect cues
  or chain lightning.
- Native explosion animation playback; no runtime controller, scheduler, custom
  dynamic lights or sounds.
- Offline asset/source checks only for this task. No new Factorio/native QC,
  version bump or installed ZIP deployment.

| Family | Motion and material |
| --- | --- |
| Firearm | Amber contact and short solid metal spall; approved pilot |
| Piercing | Orange-white puncture and narrow steel splinters |
| Uranium | Green-white contact with heavy luminous-faced fragments |
| Compound | Paired cyan wedges and crystalline fracture |
| Cryo | Broad ice plates with blue shaded faces |
| Oxyfluoride | White-gold ignition and short orange cinders |
| Corrosive | Angular yellow-green spatter flattens and evaporates; approved pilot |
| Hexafluoride | Mint brittle plates and a brief local chemical wisp |
| Morphium | Violet facets pull inward, misalign and collapse; approved pilot |
| Arc | Violent blue-white corona discharges confined to the contact |
| Neutron | Pale flash, dark central puncture and ionization needles |

## Retained sources and reproduction

The accepted pilot is retained at `output/bullet-impacts/pilot-r1`. The full set
is `output/bullet-impacts/full-r1`. Each is a separate protected-evidence run.
Never overwrite an earlier render revision. Register a fresh artifact root with
`Register-EsirArtifactRun -Workflow bullet-impact-full`, then copy the catalogue.

In live Blender with the supported NeXus extension, import `simulate.py` through
`importlib.util` and call `start(root / "source")`. Poll the adapter's `status()`
until complete, then call `finish(root / "source")`. Finish restores the original
scene. The source is a native GLSL-authored point arrangement, not a claim of
fluid or rigid-body physics.

The full independent library contains 24 poses and 176 particles: eight slots
for each of eleven families and two variations. Four witness frames verify ID,
position, velocity, radius, RGB and life channels in an independent Blender
session with NeXus disabled. The renderer consumes native position, radius and ID;
presentation opacity replaces cached alpha. The approved pilot source remains a
separate 48-particle library with its own 24 witness checks.

To reproduce the approved mixture, copy the three pilot family render folders
and their receipts into the new root. Retain the pilot's independent source,
verification, catalogue, packed manifest and reproduction folder under
`reused-pilot-source`, plus `reused-pilot.json` recording approval, source path
and source/catalogue hashes. The packer verifies the unchanged family recipes;
the audit checks the original renderer hash and exact approved atlas hashes.
The eight-family batch below creates new output only and refuses existing folders.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' `
  --background --factory-startup --disable-autoexec --threads 14 --python-exit-code 1 `
  --python .codex/esir/asset-generators/bullet-impacts/verify_source.py `
  -- output/bullet-impacts/full-r1/source
python -B .codex/esir/asset-generators/bullet-impacts/batch.py `
  --root output/bullet-impacts/full-r1
python -B .codex/esir/asset-generators/bullet-impacts/pack.py `
  --root output/bullet-impacts/full-r1
python -B .codex/esir/asset-generators/bullet-impacts/audit.py `
  --root output/bullet-impacts/full-r1
```

The renderer's legacy filename `render_pilot.py` now handles all eleven families.
The batch defaults to the eight new families; `--families` accepts an explicit
comma-separated list for a fresh run. GPU rendering is sequential, without CPU
co-render, with 14 workers, a 10% CPU reserve and at least 1 GiB free VRAM
headroom. It waits for memory when required. The existing faceted bullet helper
and canonical Factorio preset remain dependencies; the audit retains their hashes
and source copies.

`pack.py` crops symmetrically around the original pivot, preserving zero shift.
Atlases use six columns, original 16-bit channel bytes and color metadata. Every
packed frame is compared with its source pixels; every terminal frame is clear.
The generated `bullet-impact-assets.lua` maps all variants and layers. Display
composites are 8-bit review derivatives and never feed the retained atlases.

## Viewer and evidence boundary

Open `output/bullet-impacts/full-r1/review/index.html` for the earlier set.
Its generated page contains the viewer data and refers to its local images.
`viewer.template.html` supplies the template for that archived layout.

The asset audit also executes the generated viewer's drawing/control logic in
Node with real PNG dimensions and a test canvas object. This catches missing
data/images and invalid atlas selection without claiming browser playback.

The viewer includes all eleven families or a selected family, Original / Lean /
Standard, both variants, custom size, real-time/slower playback, four backgrounds
and sustained-fire overlap. The static board and per-family timelines/WebPs are
portable alternatives. Small samples are 1x; inspection samples are 3x.

**Original is a burst-texture reference.** The extractor executes the current
ESIR effect factory offline using official hit/big-explosion animation functions
and the actual Cold Biters cryo donor. `--cold-mod` can select the dependency ZIP.
Retained records include the source bursts, local smoke triggers/prototypes and
light fields. The images do not emulate native smoke, lighting, random placement,
target movement or impact offsets. Scale-out interpolation and glow compositing
are illustrative, and sustained fire is deterministic.

Source-witness verification, render/packing checks, static art inspection and
continuous playback review are distinct evidence. No browser playback, native
Factorio appearance, multiplayer, performance or save-transition acceptance is
inferred from these outputs. The three pilot families have user art acceptance;
the remaining eight are the authorized expansion of that direction.

## Gameplay integration and closeout

The finalizer runs after ballistic conversion. `bullet-impact-effects.lua`
retains all eight exotic impact identities and creates stable private conventional
helpers without changing shared vanilla `explosion-hit`. It substitutes recognized
initial target bursts only, privately clones foreign shared projectiles, preserves
non-smoke created effects and leaves unsupported/nested payloads alone.

Settings, all eight locale sidecars, the combat blueprint and the current
changelog cover the full set. The
[offline preservation fixture](../../../../scripts/qc/bullet-impacts/README.md)
checks Original/Lean/Standard, all flight modes, scale endpoints/default,
instant/owned/foreign delivery, shared ownership and actual exotic status/damage
payloads. These host-Lua checks are not an engine run.

The run's `offline-audit.json`, `review/inspection.json` and
`promotion-receipt.json` record the final evidence and shipping file identities.
The catalogue/packing manifest's pre-promotion flags describe generation; the
separate promotion receipt owns the final shipping result. Close the protected
artifact run after all consumers finish, retaining the source, accepted pilot
provenance, final atlases, review and verification evidence.
