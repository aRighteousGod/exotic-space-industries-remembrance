# Spectral arrival revisions

The Moth Eye, Ash Inheritance and Returning Vein use the original admission
position and four Factorio render layers. The original takes use 288 ticks.
The current Moth Eye adds a 48-tick stare and carries its dark cue through the hold.
Staged art lives in `output/arrival-effects/spectral-v2`. The previous artwork
and the gameplay packs remain available throughout comparison.

## Reproduction

- Run `nexus_bake.py` in a new private, normally initialized Blender 5.3 session
  with licensed NeXus, passing `-- <output>/nexus <density>` for each of
  1, 4, 8 and 16. Each multiplier uses its own 288-frame PBD solve and stable
  native particle IDs. The four peak populations are 540, 2160, 4320 and 8640.
- `python -B scripts/art/arrival-spectral/compare.py --density 1 4 8 16`
  renders the same 3D choreography, orthographic camera and material IDs at
  all comparison densities. The Windows .NET Framework compiler builds its
  bounded CPU rasterizer in staging. The comparison lighting is an approximation.
  Small Cycles comparisons establish how materials and silhouettes transfer.
- `python -B scripts/art/arrival-spectral/review_media.py comparison` registers
  the clips against retained native 32-pixel-per-tile terrain plates. The gallery
  can display a shared authored frame across densities and cue the original OGG.
- Run Blender with `--background --factory-startup --threads 14 --python-exit-code 1
  --python scripts/art/arrival-spectral/render_blender.py -- --quality ultra
  --variant <name> --density <selected>` serially for the three selected finals.
  Each take freezes its choreography and hashes its source cache and PNGs.
  `--frames` accepts individual review frames or inclusive ranges. Resume a
  take with its frozen choreography if work on another ritual has since changed
  the shared source. Render failures retain the last verified frame inventory.
- `pack_final.py --selection <witness> <palimpsest> <suture>` requires complete
  Ultra receipts. It area-integrates each 2×2 group in linear premultiplied
  light, writes 32-pixel-per-tile RGBA16 stripes, and reopens each stripe to
  compare every cell and its registered offset. Physical PNG size, decoded RGBA16
  bytes and RGBA8-equivalent bytes are recorded separately. The staged animation
  prototypes use `extra-high-no-scale` sprite priority. A controlled native
  capture on medium sprite resolution and low video memory showed intermittent
  square patches in the Witness shoals at default priority.
- Run `.codex/esir/asset-generators/arrival-effects/native_review.py --packed
  <staged-pack> --output <fresh-native-review>` to exercise the real arrival
  scheduler privately on the current development engine. The review injects
  the selected manifest, prototypes and verified stripe bytes into the fixture.
  The installed positional audio comes from Graphics 8.
- The qualified pack is `output/arrival-effects/spectral-v2/packed-detail`.
  Its native stationary and walk-away clips are linked from the adjacent
  `DELIVERY.md`. Each engineer walks 5.25 tiles in the native walk-away fixture,
  enough to reveal the empty origin while keeping the next engineer clear.

## Review and acceptance

The completion goal includes a continuing dialogue between the independent render
reviewer and the agent operating the installed NeXus Quill author. The reviewer
owns the observations and the visual decision for each ritual.

1. Compare the revised 1× reference and 4×, 8× and 16× candidates at gameplay
   scale using the same choreography, camera and materials. Follow the Moth Eye's
   dart, the Palimpsest's travelling shoulder and the Returning Vein's chipped
   bead across the original dark audio cues.
2. The reviewer gives the Quill agent the density, frame interval, terrain and
   first point where the motion becomes difficult to follow, or the strongest
   remaining weakness when the gesture stays clear. The agent consults the
   installed native author using the generic dialogue workflow and sends its
   specific challenge back to the reviewer. Project images stay in local review.
3. The reviewer tests the proposed correction against the rendered footage,
   requests an art revision where needed, and records the observed result,
   including the reason for retaining or rejecting the suggestion. Both agents
   repeat the exchange on the three selected Ultra finals. A clean Quill response
   alone does not qualify the artwork.
4. Retain the dialogue, links to both sides' evidence, density selections,
   actual playback coverage and any remaining limits under the staged review
   dossier. The three packed finals, measured particle populations, bake/render
   costs and decoded atlas verification complete the delivery.

## Ash Inheritance, The Failed Catch

`ash_inheritance.py` revises the Palimpsest alone. The open shroud and the torn
shoulder pattern come from the original artwork. Four projected stations drive
the hem, hip, shoulder and hood separately. The donor overturns, a single torn
piece lands below the engineer, and a late-catching successor throws its weight
behind the inherited shoulder. Native NeXus positions bend the frayed particle
streams, and stable particle IDs retain each flake’s size and material.

The 8,640-particle take in `output/arrival-effects/ash-inheritance-v3` is the
choreography audition. The absolute-count version uses 800 births per tick over
an 80-tick native lifespan. At 60 fps this reaches 64,000 live particles. The
largest grains define torn edges, while finer splinters peel away from the
moving folds. The absolute-count CLI keeps this bake and its renders separate
from the multiplier series. To reproduce the take, use a fresh output root
and the installed NeXus-capable Blender executable.

```powershell
$art = 'scripts/art/arrival-spectral'
$revision = 'output/arrival-effects/ash-inheritance-64000'
blender --threads 14 --python-exit-code 1 --python "$art/nexus_bake.py" -- "$revision/nexus" 64000
python -B "$art/compare.py" --root $revision --variant palimpsest --particle-count 64000 --workers 1 --choreography "$art/ash_inheritance.py"
blender --background --factory-startup --threads 14 --python-exit-code 1 --python "$art/render_blender.py" -- --root $revision --variant palimpsest --particle-count 64000 --quality ultra --choreography "$art/ash_inheritance.py" --shared-choreography "$art/choreography.py"
python -B "$art/pack_final.py" --root $revision --output "$revision/packed" --baseline output/arrival-effects/spectral-v2/packed-detail --baseline-master-root output/arrival-effects/spectral-v2 --replace palimpsest --particle-count 64000 --pixels-per-tile 64 --target-width-tiles 12
```

The 12-tile export rebuilds all three variants from their selected 672-square
Ultra masters. Each has its own aspect-preserving scale. The packer measures
all four roles over 288 poses and fits the widest visible pose to 384 normal
game pixels. It scales the cropped layers’ offsets about the engineer’s feet
by the same factor. The native fixture places the engineers 24 tiles apart and
keeps each camera fixed for 672-square gameplay and 1344-square zoom-2 clips.

## Moth Eye, 143,720 particles

The three rituals share Graphics 8. To re-encode a verified production pack,
run `lossless_pack.py <packed> <fresh-output>` with pyoxipng 9.1.1 available.
An optional second pass on its output accepts `--zopfli`. Each pass keeps
the smaller encoding, compares every decoded RGBA16 sample with FFmpeg,
preserves the original PNG color metadata and regenerates the atlas hashes.

The original NeXus emitter supplies 128,000 live particles. A second native
emitter adds 393 lid particles per tick across 40 live cohorts. At peak the
upper lid has 17,760 solid scales and the lower lid has 29,400, a 50% increase
in each. There are 98,920 solid particles and 44,800 smoke parcels in all. The
complete population first appears at frame 81. Each lid has an opaque folded
underside beneath its scales. As each lip advances, the covered meridians of
the entire blue-gray globe fold beneath it. The paving stays visible outside
both banks and the crooked copper fiber stays exposed inside the slit. The central
black pupil stays visible and the copper tissue tightens as the eye finds the viewer.
The pupil locks around frame 192 and the first corner pulls after frame 252. Across
this extra 48-tick hold the side smoke rolls and one crooked iris strand settles.
The mouth and its smoke exit keep their original pacing, for 336 ticks in all.

Use the Blender profile with the installed NeXus extension for the bake. The
comparison and Ultra renders can use factory startup. Both receive the same
parcel positions, masses and smoke fold shading. Cycles renders the smoke as
an OpenVDB volume. The eye's raised lids become gums, its iris wedges and
loose scales become five upper and three lower teeth, and the pupil spreads
into the space between them. The long upper-right fang erodes from its tip
to its socket while the opposing tooth holds. The remaining teeth and cheeks
disperse in staggered puffs, exposing the terrain by the last frame.

For the squint, compare the normal Cycles take against the same scene with
the whole eye hidden. Trace the purple lid boundaries on the ordinary game-size
image, then check the upper and lower silhouettes for eye-colored arcs against
both paving and machinery. Hiding both lids reveals the original round globe.
For the smoke exit, compare the upper-right fang at frames 307–317 with its
smoke-hidden control. The complete 336-tick NeXus bake supplies every pose, including
the moving hold. The two 288-tick sibling takes keep their original audio.

```powershell
$art = 'scripts/art/arrival-spectral'
$revision = 'output/arrival-effects/moth-eye-143720-reproduction'
blender --threads 14 --python-exit-code 1 --python "$art/nexus_bake.py" -- "$revision/nexus" 128000 --frames 336
blender --threads 14 --python-exit-code 1 --python "$art/nexus_bake.py" -- "$revision/nexus" 15720 --frames 336
python -B "$art/extend_moth_lids.py" "$revision/nexus/128000" "$revision/nexus/15720" "$revision/nexus/143720"
blender --background --factory-startup --threads 14 --python-exit-code 1 --python "$art/render_blender.py" -- --root $revision --variant witness-engine --particle-count 143720 --quality ultra --choreography "$art/slow_regard.py" --shared-choreography "$art/choreography.py"
python -B "$art/verify_particle_masters.py" --root $revision --variant witness-engine --particle-count 143720
python -B "$art/retime_witness_audio.py" --source output/arrival-effects/production-v1/audio-dark-v2 --output "$revision/audio"
python -B "$art/pack_final.py" --root $revision --output "$revision/packed" --baseline output/arrival-effects/ash-inheritance-64000/packed --replace witness-engine --particle-count 143720 --pixels-per-tile 64 --target-width-tiles 12
```
