# Vivid ammunition effects

This authored-geometry implementation was stopped before promotion. The active
replacement is the [fresh native NeXus workflow](NEXUS.md). The text below records
the superseded recipe; it is not an instruction to resume its render jobs.

The approved seven-family revision uses `vivid_effects.py` for authored geometry
and `vivid_revision.py` to prepare, render, pack and replace exact assets. Its
registered root is `output/bullet-visuals/vivid-r1`; the earlier roots remain
historical evidence. Final run receipts, not this recipe, establish completion.

| Family | Selected direction |
| --- | --- |
| Arc | Violent broken corona with changing branches; flight and custom impacts |
| Oxyfluoride | Paired white-hot combustion tongues and cinders |
| Hexafluoride | Mint chemical curls with fragments and compact vapor |
| Corrosive | Dense yellow-green reactive vapor with internal shading |
| Neutron | Centered ionization pulses and paired narrow streaks |
| Morphium | Two opposed pairs of orbiting violet facets and shed chips |
| Cryo | Balanced trailing chips, thin splinters and larger tumbling ice |

The six non-arc treatments balance mass on both sides while varying shape and
motion. Bodies remain singular, faceted and byte-identical. There are no dark
outline shells, new draw layers, native lights, runtime controllers or gameplay
changes. The transient helpers remain excluded from independent death and
Factoriopedia presentation; weapon/muzzle/status owners are unchanged.

## Timing and scales

Every animation advances **one frame per game tick**, with `animation_speed=1`.
Revised attached effects have 24 frames/ticks (0.4 seconds). Body sheets and the
four unchanged flight effects retain eight frames. Instant tracers have six
frames/ticks; residue has twelve, with the previous eight-tick emission interval.
Arc impacts retain 12-frame Lean and 24-frame Standard, two variants, and clear
terminal frames. Body/effect startup defaults remain 0.75/1.0; impact remains 1.0.

All new renders use Ultra (4096 samples, 512 internal / 256 output), GPU only,
14 threads and the maintained resource reserve. The verified frozen NeXus sources
are reused from `faceted-option-d-r2/source` and `bullet-impacts/full-r1/source`.
This is authored presentation geometry using retained IDs and phase inputs,
not a newly qualified solver simulation. No live Blender scene is modified.

## Reproduction and replacement

Register a new protected-evidence root before `prepare`. It snapshots all 163
shipping PNG hashes and both generated Lua tables and verifies the retained source
identities. The generated catalogues are immutable render inputs for that run.

```powershell
python -B .codex/esir/asset-generators/bullet-visuals/vivid_revision.py --root output/bullet-visuals/vivid-r1 --phase prepare
python -B .codex/esir/asset-generators/bullet-visuals/vivid_revision.py --root output/bullet-visuals/vivid-r1 --phase render
python -B .codex/esir/asset-generators/bullet-visuals/vivid_revision.py --root output/bullet-visuals/vivid-r1 --phase pack
python -B .codex/esir/asset-generators/bullet-visuals/vivid_review.py --root output/bullet-visuals/vivid-r1
python -B .codex/esir/asset-generators/bullet-visuals/vivid_review.py --root output/bullet-visuals/vivid-r1 --audit
python -B .codex/esir/asset-generators/bullet-visuals/vivid_revision.py --root output/bullet-visuals/vivid-r1 --phase promote
python -B .codex/esir/asset-generators/bullet-visuals/vivid_revision.py --root output/bullet-visuals/vivid-r1 --phase promote --execute
```

Render jobs are sequential and resume only completed, matching flight receipts.
An interrupted individual family requires investigation and a fresh revision;
do not pretend a partial render is complete. Effects-only rendering emits 84 raw
passes per revised flight family and 144 for arc impacts. Full merged manifests
retain the 22 body atlases and all unrelated effects. Promotion replaces exactly
43 PNGs and two asset tables; the 120 other PNGs must remain byte-identical.
The existing all-family promotion helper is not used on a partial catalogue.

## Review and evidence

`review/index.html` is self-contained and embeds every required atlas. It provides
previous/current, four backgrounds, actual/4x size, normal/quarter speed, single
shots, sustained fire and tick stepping. The static comparison and phase sheet
are supplementary; browser playback must not be claimed from numeric checks.
Record visual inspection in `visual-review.json` before promotion.

The offline audit checks full manifest hashes, unchanged bodies/families, 16-bit
lossless packing, frame counts, variation and clear impact endpoints, plus the
existing 72-scenario scale and 162-scenario impact Lua fixtures against staged
tables. Exact packing compares every tile to its original render. No native
Factorio validation, package deployment or version bump is part of this revision.

The two reusable `showcase.py` scripts accept source and sprite directories so
new media can be composed from staging before promotion. Export each animated
WebP under 10,000,000 bytes; retain older showcases without overwriting them.
