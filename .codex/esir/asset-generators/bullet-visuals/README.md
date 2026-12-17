# Magazine flight visuals

The live 75 flight sheets and their generated atlas table ship in the sibling
`salvo-projectile-effects/salvo-projectile-effects` mod. ESIR's data-stage adapter
applies them to its existing projectile IDs.

Shipping design: eleven faceted flight bodies with ammunition-specific effects; sparse residue
for Uranium and the eight exotic magazines; instant-hit cosmetic tracer fallback.
Ultra Factorio preset rendering for the approved final revision. The earlier
Regular Final revision remains comparison evidence. Off/Lean/Standard, Standard by default.
Damage, native trajectory and existing muzzle/impact effects retain their owners.

The [native NeXus revision](NEXUS.md) replaces seven families' attached effects,
instant tracers and residue, plus arc's custom contact impacts. The research
amendment replaces neutron's body with a compact native energy core; ten faceted
bodies and the option D scales are retained. The [family research](RESEARCH.md)
records the revised art directions and installed-engine boundary. Flight loops are selected independently
from 48/72/96/120 native ticks, with one frame per game tick and
`animation_speed=1`. The [authored vivid attempt](VIVID.md) was stopped before
promotion. Run receipts identify the actual installed revision.

`catalogue.json` owns the authored palette and geometry. `simulate.py`
builds a separate NeXus scene, records all channels and native witnesses, then
freezes twelve steady-state poses for independent verification and rendering.
Native color alpha is not consumed. Explicit material opacity owns presentation.
Particle IDs and time drive deterministic motion; the catalogue seed is reserved
metadata, not a claim that the native emitter RNG controls these overwritten poses.

The previous contrast revision uses `output/bullet-visuals/contrast-r1`. It retains
the verified particle motion and Ultra sampling, adds an opaque charcoal-colored
silhouette beneath the colored wake, widens cores and particles, strengthens tracer
and residue fades, and uses sprite scale 1.0 instead of 0.8. The edge lives in the
existing base atlas; it adds no draw layers or native lights. Flight and tracer
definitions retain the shared origin with `no-crop` and `rotate_shift=true`.

Run roots, cache receipts, production images and review media stay in ignored
`output/bullet-visuals/`. Shipping promotion follows the complete gallery review.
The original Blender scene and existing source files are preserved.

## Faceted production

The current option D revision uses `faceted-option-d-catalogue.json` and
`output/bullet-visuals/faceted-option-d-r2`. Bodies default to 75% of the previous
faceted size; tracer lengths and widths, exotic particles and residue default to
their authored dimensions. Conventional flight tracers attach to the resized
body's rear through an exported tile-unit anchor and a rotated sprite shift.
The anchor comes from the rendered rear facet, including the qualified preset's
45-degree camera projection; packing rejects an incompatible projection.
Both bodies and effects render to 256-pixel frames (512 pixels internally under
Ultra), with export scale 0.5 compensating for the doubled resolution. This keeps
the high-resolution source detail available at larger startup scales.

`ei-bullet-body-scale` and `ei-bullet-effect-scale` are independent startup
multipliers, defaulting to 0.75 and 1. Each accepts 0.25 through 2. The body
control applies to flying rounds; the effect control applies to attached effects,
instant tracers and residue. Both remain independent of Off/Lean/Standard.
The 53 existing filenames remain, with flight sheets now containing effects only;
22 additional body sheets bring the total to 75. Flight uses four layers instead
of two; tracer/residue layers and all native frame counts stay unchanged.
English and all seven other locales expose both controls. The interrupted
combined-layer `faceted-option-d-r1` run was never promoted.

The user accepted the three-family concepts and authorized expansion to all eleven
families. `faceted-production-catalogue.json` and
`output/bullet-visuals/faceted-production-r1` retain the preceding full-size body
recipe, Ultra output and evidence for comparison.
The first three magazines use conventional straight tracers. Each exotic family
uses the body and particle treatment in the table below. Body silhouettes stay
rigid and opaque, with broad dark and bright material faces and no contour shell.

Production validates each native source lane against its ammunition name. Cryo
and morphium use their matching source lanes in this full batch; the accepted
pilot's exact earlier selections and renderer are preserved in its source snapshot.
For all nine residue families, both material faces and charge details render
together in the existing single base or glow pass. Uranium's residue is a short
axial afterimage. This retains native smoke helper identities, twelve-tick
lifetimes and emission frequency.
The flight and instant-tracer layers retain their shared origin and existing roles.

With a fresh registered root containing the independent source files:

```powershell
python -B .codex/esir/asset-generators/bullet-visuals/batch.py --root output/bullet-visuals/faceted-option-d-r2 --catalogue .codex/esir/asset-generators/bullet-visuals/faceted-option-d-catalogue.json --presentation faceted --quality ultra --families firearm,piercing,uranium,compound,corrosive,cryo,oxyfluoride,morphium,hexafluoride,arc,neutron --wait-for-gpu
python -B .codex/esir/asset-generators/bullet-visuals/pack.py --root output/bullet-visuals/faceted-option-d-r2
python -B .codex/esir/asset-generators/bullet-visuals/faceted_review.py --root output/bullet-visuals/faceted-option-d-r2 --before output/bullet-visuals/faceted-production-r1
python -B .codex/esir/asset-generators/bullet-visuals/promote_revision.py --root output/bullet-visuals/faceted-option-d-r2
python -B .codex/esir/asset-generators/bullet-visuals/promote_revision.py --root output/bullet-visuals/faceted-option-d-r2 --execute
```

The user closed native validation scope; this revision records Ultra framing,
lossless packing, rendered comparison and exact shipping hashes separately from
the historical native evidence. The current main mod declares SALVO as a required
dependency for installed games.

## Faceted concept pass

The accepted pilot is `output/bullet-visuals/faceted-r1`: firearm, cryo and
morphium only. It established the selected rigid, faceted direction before
shipping integration. `faceted-catalogue.json` records this
three-family scope; `render_faceted.py` owns its presentation geometry. The old
catalogue and contrast renderer remain available for reproduction.

Bodies use adjoining dark and bright material faces, a small internal charge
facet, an angular nose and a cut rear. There is no expanded contour shell or
connected curved wake. The body geometry is identical across all eight flight
poses and stays opaque. Firearm has a constant-width amber tracer with an alpha
fade; cryo sheds angular splinters along straight outward paths; morphium flashes
small diamonds at fixed offsets. Instant-hit strips are straight flashes without
a stretched projectile head. Base/glow roles, pose counts, scale and export-origin
rules are retained. This draft packs sixteen atlases, not a complete shipping set.

The concept reuses byte-identical independently verified NeXus source files from
`contrast-r1/source`. IDs and axial phase select particles; cryo also consumes
native radius. Rigid bodies, tracers, remapped particle paths and phase flashes
are authored presentation derivatives. This does not qualify a new simulation
or claim that the revised motion was produced by an unchanged native solver.

Selected all-family direction implemented by production:

| Family | Body | Accompanying effect |
| --- | --- | --- |
| Firearm | Brass chisel | Conventional amber tracer |
| Piercing | Long copper-red penetrator | Conventional red-orange tracer |
| Uranium | Broad green penetrator | Conventional green tracer, no curling cloud |
| Compound | Joined cyan facets with a seam | Paired rectangular chips |
| Corrosive | Squat chartreuse wedge | Irregular angular flecks |
| Cryo | Pale blue prism and deep-blue face | Outward crystal splinters |
| Oxyfluoride | Ochre blade and hot cream face | Orange-white cinder streaks |
| Morphium | Asymmetric violet shard | Offset phase diamonds |
| Hexafluoride | Mint prism and dark teal face | Plate-like fragments |
| Arc | Cobalt dart and violet face | Brief angular electrical forks |
| Neutron | White-blue penetrator and blue-gray face | Sparse straight ionization flashes |

Register a fresh root through housekeeping and copy the three independent source
files (`independent.blend`, `independent.json`, `independent-verification.json`)
from the retained contrast source into its `source/` directory, then run:

```powershell
python -B .codex/esir/asset-generators/bullet-visuals/batch.py --root output/bullet-visuals/faceted-r1 --catalogue .codex/esir/asset-generators/bullet-visuals/faceted-catalogue.json --presentation faceted --quality ultra --families firearm,cryo,morphium --wait-for-gpu
python -B .codex/esir/asset-generators/bullet-visuals/pack.py --root output/bullet-visuals/faceted-r1 --families firearm,cryo,morphium
python -B .codex/esir/asset-generators/bullet-visuals/faceted_review.py --root output/bullet-visuals/faceted-r1 --before output/bullet-visuals/contrast-r1
```

The batch snapshots the selected catalogue into its root and records renderer
and shared-helper hashes. Packing consumes that snapshot, falling back to the
original catalogue for historical roots. The faceted renderer must be paired
with its explicit catalogue; the default batch remains the contrast recipe.

`review/index.html` provides actual-scale and enlarged views, four textured
backgrounds, earlier/current comparison, normal/quarter-speed playback, single
shots, sustained fire, stationary detail and instant-hit strip inspection.
Travel speed and residue placement are illustrative; the viewer does not emulate
Factorio lighting, projectile physics or native beam stretching. Terrain sources
and display-only adjustments are recorded in `review/review-checks.json`.
The PNGs and browser composites are review media, never inputs to production
atlases. The staged render/packing checks do not establish native game acceptance.

The three concepts were accepted before producing the remaining eight families.
Do not promote the partial pilot Lua table or use the full-family replacement
helper on it. The archived pilot source snapshots reproduce its original output.

## Production contract

Each family has eight body frames and six instant-tracer frames. The seven vivid
families have 24 attached-effect frames; the other four keep eight. Uranium and
the eight exotic families also have twelve residue frames. Base and glow are
separate; intentionally empty residue layers are omitted. The export has
75 PNG atlases. There are no new dynamic lights, shadows or force-color masks.
The short attached wake is part of the native projectile sprite; optional residue
uses native trivial smoke with a twelve-tick lifetime and frequency 0.125 (at
most one emission per eight ticks). Gameplay damage, collision and trajectory
remain with their existing owners.

The new projectile, explosion and smoke helpers are hidden and short-lived; they
have no interaction, death presentation or Factoriopedia scene. Existing weapons
and turrets retain their icons, sounds, muzzle effects and impact presentation.
The native data probe checks those owners remain unchanged. No new canonical
machine body or force-color overlay is introduced.

The instant fallback uses Factorio's native beam explosion with
`correct_rotation=true` and `height=1`. Its texture is tightly cropped along the
beam axis and reversed so the bright head points at the target. This orientation
was established with a native height/rotation comparison; flight sprites retain
their centered origin. Cropping and reversal are lossless pixel operations.

## Reproduction

`simulate.py` runs through the qualified live Blender NeXus bridge. It owns a
separate scene, records native channel witnesses, and freezes twelve independent
poses with `finish()`. `verify_source.py` checks the frozen source in clean Blender
before rendering. Retain the source recipe, witness hashes and verification JSON.

```powershell
python -B .codex/esir/asset-generators/bullet-visuals/batch.py --root output/bullet-visuals/contrast-r1 --quality ultra --families firearm,piercing,uranium,compound,corrosive,cryo,oxyfluoride,morphium,hexafluoride,arc,neutron --wait-for-gpu
python -B .codex/esir/asset-generators/bullet-visuals/pack.py --root output/bullet-visuals/contrast-r1
python -B .codex/esir/asset-generators/bullet-visuals/contrast_review.py --before output/bullet-visuals/production-r1/ultra-r1 --after output/bullet-visuals/contrast-r1
```

The batch uses the Factorio Blender preset, the explicit quality choice, GPU rendering, no CPU
co-rendering and fourteen worker threads. It waits for GPU headroom when requested.
Each family has a render manifest and framing check. `pack.py` preserves source
bit depth and color chunks and verifies atlas pixels against source frames.
Review composites are separate 8-bit display media and never become atlas inputs.
The `renders-r2` folder name is retained for exporter compatibility; the recorded
`presentation_revision` identifies the contrast recipe independently of quality.
The Ultra revision consumes byte-identical frozen source copies; its
source provenance note links the original native verification. Packing rejects
mixed quality tiers and records each render-manifest hash.

The [native fixture](../../../../scripts/qc/bullet-visuals/README.md) stages the Lua
under `integration/` and the packed sheets into private Factorio runs. Its engine
receipts establish data preservation and native behavior; its separate graphical
captures establish what was actually drawn. Build retained capture players with:

```powershell
python -B .codex/esir/asset-generators/bullet-visuals/review_media.py --run .factorio-qc/managed/<run-id> --output output/bullet-visuals/production-r1/review/native-<mode>
```

`prepare_promotion.py` is the historical first-integration planner; do not rerun
it against an already integrated checkout because its insertion anchors describe
the pre-integration source. `promote_revision.py --root <revision>` instead prepares
an exact replacement inventory for the 53 existing atlases, 22 separate body
atlases and sprite table;
`--execute` applies that inventory only after the rendered revision is reviewed.

The historical first-integration planner has no apply mode. It produces the complete proposed file
tree, unified source diff and before/after hashes, including Graphics 6 paths,
all eight locales, the Informatron note, blueprint, compatibility touchpoint and
current-version changelog. Review this concrete draft and the art before promotion.
The current native adapter verifies the sibling catalogue and shipping PNG hashes.
Package acceptance also loads the release ZIP.
