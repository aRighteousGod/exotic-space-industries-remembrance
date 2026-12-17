# Attached exotic magazine reactions

The 42 live sheets ship under `__salvo-projectile-effects__/graphics/bullet-lingering/`.
The installable sibling owns the animation periods and release schedules. ESIR
uses those definitions on its existing status-bearing stickers.

### Compound contact discharge

The diagonal petrol-blue plate is drawn at 75% of its previous linear size. Its
contacts and the spark origins scale together. Eleven showers span the sticker's
240-tick lifetime, one pose per tick. The narrowest rake throws 26 sparks; the
widest fan throws 108. Pale cyan, lemon, amber and gold crests have distinct
brightness envelopes. The last wave loses its gold before its cyan and leaves the
plate visible through the loop boundary. Lean and Standard share all eleven
detached releases. Standard adds the opening contact glint.

Both visible Compound stickers use Factorio's single-particle drawing mode so a
larger target does not pick up extra copies of the contact plate. The attached
frames are 128 pixels square. Detached sparks use 192-pixel frames at the same
pixel scale and origin, with opacity driven by spark lifetime.

Use the study directory `<root>/selected-motion/compound-open-sparks`. Bake with
`native.py -- <study>/native --compound-discharge`, render Regular Final with
`render_selected.py -- <study> --compound-discharge`, then run `pack_selected.py <root>`
to refresh the review. The comparison shows the previous four-second version on
the same moving host. `compound_volleys.py` supplies the throw angles, reaches,
spark counts, timing and palette choices for the solver and renderer. The cache
contains 1,024 attached particles and 32 samples for each of the 706 detached
streaks. The game creates one finite smoke entity per volley.

### Rendering a selected family at Ultra

Reuse its accepted native cache and give the new pages a separate directory.
The family packer reads the render receipt, verifies the source and packs each
supersampled cell independently. The accent comes from the opening of the
new primary. Keep the frame count from the installable family's accent.

| Family | Study under `selected-motion` | Renderer mode | Accent frames |
|---|---|---|---:|
| Oxyfluoride | `.` | `--detail` | 84 |
| Neutron | `kinetic-r3` | `--kinetic` | 180 |
| Morphium | `kinetic-r3` | `--kinetic` | 180 |
| Hexafluoride | `teal-folds-r4` | `--teal-folds` | 120 |
| Compound | `compound-open-sparks` | `--compound-discharge` | 102 |

For example, run these from the ESIR repository with Blender 5.3 on the managed GPU.

```powershell
$study = 'output/bullet-lingering/selected-motion/compound-open-sparks'
$pages = 'output/salvo-ultra/pages/compound'
blender -b --factory-startup --threads 14 --python-exit-code 1 -P scripts/art/bullet-lingering/render_selected.py -- $study --compound-discharge --families compound --quality ultra --output $pages
python -B scripts/art/bullet-lingering/pack_family.py $study $pages output/salvo-ultra/packed compound --accent-frames 102
```

The eight particle fields run at 60 Hz in an isolated, licensed NeXus Blender
session. Each field emits 32 persistent anchors. The native solver exposes their
positions after each GPU step. The Cycles renderer builds the material faces,
branches, curls and release geometry around those recorded positions. The stable
sample after warm-up is also the seam witness for its primary loop.

Use Blender 5.3 and the qualified NeXus adapter from the local blender-nexus
skill. From the repository root, use an absolute output root under
`output/bullet-lingering` and run these phases in order:

1. Run `native.py -- <root>/native-r1` through Blender's normal UI/event loop
   in a fresh private process. Pass the script using Blender's `--python`
   option. Check `simulation/job.json`, eight particle arrays and `periods.json`.
   For the selected cryo effect, also run
   `native.py -- <root>/native-cryo-mist-sites --cryo-snowfall`. Its NeXus
   field cycles six mist emission sites over 216 ticks, with snow released on a
   shorter 72-tick cadence. The third position channel records normalized age
   for growing, drifting and dissolving each crystal or bank.
   For corrosive, run `native.py -- <root>/native-corrosive-ink --corrosive-ink`.
   This 240-tick field records six liquid sites with their changing radii and
   the root, head and age of each of four vapor releases.
2. Run `render.py -- <root> study-r1 cryo arc hexafluoride compound corrosive oxyfluoride morphium neutron --study`
   through background Blender. Use the existing generic Quill exchange for a
   proposal and a challenge per family, and inspect isolated and stacked stickers
   at gameplay size. The eight receipts and design decisions from this pass live
   in `output/bullet-lingering/quill/consultation-review.json`.
3. Render the same families with batch name `ultra` and omit `--study`. For the
   selected revisions, render `cryo corrosive` as batch `world-release`
   and `arc` as `arc-relay`. Cryo continuously emits two
   prominent six-armed crystals and fine ice above a low, spreading condensation
   bank. Its 108-tick accent thickens the first breath. Quill's consultations
   are under `quill/cryo-snowfall`, `quill/cryo-snowfall-bold` and
   `quill/cryo-mist-sites` in the output root.
   Corrosive uses one glossy ink sheet. Its edge stretches, encloses exposed
   target pixels, and pinches into narrow twisting vapor. The consultation is
   under `quill/corrosive-ink`. The first 13 ticks of an opening snowflake
   and the first 20 ticks of a vapor curl are attached. The renderer draws
   each remaining pose to its own finite release sheet, using the same native
   cache. `RELEASES` in `forms.py` maps the sheet to its launch tick, period and
   lifetime. Match these to the primary sticker's native cooldowns when editing.
   The arc follows one moving leader through five NeXus
   contacts. It revisits one contact from another direction before the 48-tick
   loop closes. Its one-shot accent briefly lights the first landing on ticks
   4–6. The additional Quill dialogue is in `quill/arc-relay/decision.json`
   under the output root. Keep one managed GPU job active. Each 16-bit RGBA tile is the
   centered 256-pixel crop of a transparent 512-pixel master. Cycles uses GPU
   adaptive sampling with a 4096 sample limit, 128 minimum and 0.003 threshold.
4. Run `python -B scripts/art/bullet-lingering/pack.py <root> --promote`.
   Packing checks the native seam, frame inventory, padding, accents' transparent
   final frames and image depth. It downsamples each tile in premultiplied
   linear light into a 128-pixel cell before promotion to SALVO.
5. Run `check.lua` with the repository's offline Lua and `review.py <root>` with
   system Python. The animated sheet uses vanilla moving biter frames and terrain,
   existing projectile and impact sprites, and the actual packed sticker sheets.
   It is an offline comparison. Verify the package pair with a graphical startup
   before delivery.

For a native release review, copy `release-review.lua` to
`scenarios/release-review/control.lua` in an isolated Factorio write-data
directory. Launch the graphical client with the package pair and
`--load-scenario release-review`. Two affected biters travel, reverse and
stop in separate sand and grass lanes. The review targets are indestructible
to keep damage splashes out of the capture. The scenario records frames through sticker
expiry and the final drifting particles. Pass its `script-output/release-review`
directory to `review.py <root> --native-frames <directory>` for the animated comparison.

### Six-family A/B review

Run `native.py -- <root>/native-particle-variants-1024 --particle-variants`
in a private NeXus-enabled Blender window. Its twelve emitters each contain
1,024 persistent IDs. The GPU field in `particle-variants.glsl` computes XY and
optical coverage per particle. Slots 0–639 form the surface effect. The six
release studies use slots 640–1023 for their secondary emission. Staggered
visibility and variable trajectories give individual particles finite visible lives.
Run `render_variants.py -- <root>` in background Blender with the same Ultra
settings. Each visible ID contributes one soft, directional footprint at its
recorded location. Then run
`python -B scripts/art/bullet-lingering/build_variant_review.py <root>`.
The standalone review is `<root>/variant-review/index.html`. Its embedded
artworks also live in `dense-atlases/` alongside a manifest of frame counts, hashes,
render settings and emission timings. See `variant_art.py` for the twelve
treatments. A released object uses consecutive launch and free frames, with
its origin frozen at handoff. The page simulates the target's trajectory and
sticker timing locally. Its comparisons are art studies for selection.
When the earlier 256-particle study is present in `atlases/`, the page embeds
its matching frames for comparison. The Particle centers view uses per-ID XY
and optical coverage straight from the dense native cache.

### November baseline and density comparison

The November 27 batch contains the original Arc relay, selected Cryo snowfall
and selected Corrosive ink. Cryo has three snow release sheets and Corrosive has four
vapor release sheets. For Oxyfluoride look development, start from the
`original` style's vanilla `flamethrower-explosion.png` and `fire-smoke.png`.
Hexafluoride, Compound, Neutron and Morphium use the December 7 A/B studies as
their starting points.

To reproduce the Arc density candidate, use a fresh study directory at
`<root>/november-arc-1024`. Run Blender's `native.py` with
`-- <study>/native-r1 --november-arc-density`, then `render.py` with
`-- <study> arc-relay arc`. Pack with `python -B scripts/art/bullet-lingering/pack.py <study> arc`.
The 1,024-particle field retains the first 32 anchors. The additional 992 ions
follow the active hop. The incoming edge briefly lights the touchdown and fades
before the next jump. Both comparison columns use the archived opening accent.

Run `python -B scripts/art/bullet-lingering/november_review.py <root>` beside
the retained November baseline and the dense A/B viewer. Open
`<study>/review/index.html` for the two animated Arc and Oxyfluoride comparisons
and the four families' proposed directions. The Oxyfluoride studies composite
the original sprite sheets with different placement and timing.

### Selected motion and plasma-globe study

SALVO uses the approved denser Arc primary with its November accent. The
new trace overlay is a comparison on the review page. It branches from the active
conductor and clears during the interval between jumps. The visual reference was
the walking bifurcation in section 4 of the [PPPL plasma-ball study](https://bp-pub.pppl.gov/pub_report/2010/PPPL-4485.pdf#page=9).

The first selected-motion batch uses one 1,024-particle group per effect. Oxyfluoride flames
grow from a low ember bed and release smoke every 16 ticks. The Hexafluoride A
crest and Morphium B lip each hand off part of the attached silhouette into
world space. Neutron B has three fixed flashes along a released track. Compound
B stays on the host, with a counter-travelling glint on each side of the cut.
The two-turn Quill exchange is under `<root>/quill/selected-motion-r1/`.

Use a fresh `<root>/selected-motion/native-selected` for Blender's `native.py`
with `--selected-motion`. The shared NeXus emitter partitions 6,144 persistent IDs
into six groups and records the position and optical coverage at each tick.
Run Blender's `render_selected.py -- <root>/selected-motion` and then
`python -B scripts/art/bullet-lingering/pack_selected.py <root>`.
Regular Final is the default for new renders. It uses 128-pixel cells, 1,024
maximum samples and a 0.01 threshold. An explicit Ultra request selects
`--quality ultra` on the renderer and packer. The packer reads the 16-bit pages and emits the game sheets, provenance,
and `<root>/selected-motion/review/index.html`. It refreshes the earlier November
review link as well. Pass `--promote` to install the five selected families and
the approved dense Arc in the local source pack. The production Arc primary
comes from `<root>/november-arc-1024/packed/arc-primary.png`.
For a focused revision of Arc, Oxyfluoride and Compound, bake a fresh
`<study>/native-detail` with `--selected-detail` and run
`render_selected.py -- <study> --detail`. The packer prefers those three
completed detail renders when their native cache is present.

### Burning acid, spalling plate, cloud-chamber tracks and crawling graft

The material revision uses 6,144 native particles. Hexafluoride has 1,024
particles in the wet rims, channels and flames and 2,048 in the lifting haze.
Compound, Neutron and Morphium each have 1,024 particles. Compound's chips leave
at tick 18 of 72. Neutron's two tracks develop at tick 12 of 72, then dissipate
from the tips. Morphium's three knots share a 96-tick attached sheet so the loose
end curls back into the tissue on a moving host. The two-turn art consultation
is retained in `<root>/quill/material-reactions-r1`.

1. Bake `native.py -- <root>/selected-motion/material-r2/native --material-reactions`
   in a fresh NeXus session.
2. Run `render_selected.py -- <root>/selected-motion/material-r2 --reactions`
   through background Blender for the Regular Final pages.
3. Run `python -B scripts/art/bullet-lingering/pack_selected.py <root> --promote`.
   The packer retains the earlier four reactions in the offline viewer and writes
   the revised sheets into SALVO. The material revision's per-role frame
   counts, hashes and particle counts are in `material-r2/packed/manifest.json`.
4. Run `node scripts/art/bullet-lingering/review_selected.cjs <root>/selected-motion/review`
   to exercise local playback and capture the six-panel sequence.

### Cyan plate and motion variations

The current selection restores the first selected-motion Hexafluoride primary,
accent and free sheet. Compound uses petrol, cyan and pale turquoise sampled
from the Graphics 4 magazine icon and Graphics 6 projectile. Its 72-tick loop
uses 2,048 native particles, including 1,024 for the extra filings. Neutron
and Morphium each use 1,024 particles over 144 ticks. Neutron has separate
world-space packets for its raking pair, dogleg and fan. Morphium changes which
contact bears the tension during the hook, spread and cross-shell crawl.

Bake `native.py -- <root>/selected-motion/kinetic-r3/native --kinetic`, then run
`render_selected.py -- <root>/selected-motion/kinetic-r3 --kinetic` and the
same pack and review commands as above. The packer keeps the displaced
material revision in each affected panel and writes its full comparison to
`review/material-reactions.html`. The accompanying Quill exchange is in
`<root>/quill/kinetic-r3/`.

### Hexafluoride rolling folds

The current primary joins three 84-tick native simulations into one 252-tick
loop. Factorio 2.1.25 enforces a 255-frame limit when loading sticker animations.
The surface returns to its shared rest pose between passages. Each
passage uses 2,048 particle slots. The renderer interleaves 384 trajectories
from the selected teal eddies into its surface and records both cache hashes.
The sideways curl releases at tick 21, the paired rolls lift separately at
112 and 114, and the sheared veil leaves at 184. Each release sheet starts on
the next native pose after its last attached frame and ends transparent.

Use `native.py -- <root>/selected-motion/teal-folds-r4/native --teal-folds`,
then `render_selected.py -- <root>/selected-motion/teal-folds-r4 --teal-folds`
and the standard pack and review commands above. The Hexafluoride panel offers
the restored single-fold version alongside the new artwork on the same clock.
The Quill consultation is retained under `<root>/quill/teal-folds-r4/`.
