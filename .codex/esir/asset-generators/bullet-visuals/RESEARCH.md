# Ammunition research uplift

The user requested research across every family after rejecting neutron's floating
crystal. These are art decisions inferred from the references, qualified against
the installed NeXus build, and subject to the dedicated review gate in NEXUS.md.
Recipe changes alone are not accepted visual results.

## Shared principles

Give every family one recognizable primary structure. Favor readable timing,
value and shape over additional visual noise, following [Riot's VFX process](https://www.leagueoflegends.com/en-us/news/dev/dev-behind-the-scenes-of-vfx-updates/).
Separate the central action, secondary fragments and late haze into native sources
with distinct lifetimes, analogous to [Epic's sparks example](https://dev.epicgames.com/documentation/en-us/unreal-engine/how-to-create-a-sparks-effect-in-niagara-for-unreal-engine).
These sprites require substantial colored material on pale terrain; a white core
and transparent envelope cannot carry the whole silhouette.

| Family | Selected direction | Main rejection condition |
| --- | --- | --- |
| Arc | Rooted fork discharge, unequal trunks and smaller afterstrokes | Detached hooks, regular glyphs, or a vibrating underlying curve |
| Oxyfluoride | Alternating compact combustion lobes and delayed cinders | Persistent mirrored wishbone or mostly white transparent flame |
| Hexafluoride | Open mint curls peeling into thin flakes and small wedges | Parallel rails, helix, or a second mint crystal body |
| Corrosive | Rolling coarse caustic billows with dense olive interiors | Beads, shards, or one bulb followed by a single narrow tail |
| Morphium | Four facets in opposed pairs that contract and open in exchange | Four uniformly orbiting satellites |
| Cryo | Distinct tumbling ice splinters, plates and chips | Repeated identical white triangles or continuous fog |
| Neutron | Compact energy core and attached packet-bearing axial wake | Floating pale crystal, detached punctuation, or static rod |

Arc's changing angular structure follows the visual reasoning in [Epic's beam
tutorial](https://dev.epicgames.com/documentation/en-us/unreal-engine/how-to-create-a-beam-effect-in-niagara-for-unreal-engine).
The implementation uses native velocity and trail histories, not renderer jitter.
Broad flow and fine breakup remain separate concerns, consistent with
[NeXus turbulence](https://docs.insydium.ltd/blender/nxTurbulence/) and
[ExplosiaFX fields](https://docs.insydium.ltd/blender/nxExplosiaFX/).
Generated solid shapes inherit particle scale and rotation through
[nxGenerator](https://docs.insydium.ltd/blender/nxGenerator/) and
[nxSpin](https://docs.insydium.ltd/blender/nxSpin/).

## Installed version boundary

The installed engine is 2026.1.0 beta.3, build d2d065a2. Current online documents
include newer controls; beta4 sparse domains, Flames channels, vorticity Ramp and
Ice Amount mapping are not assumed available here.

Read-only installed-source research found nxDendrite BRANCH/SUBBRANCH and linked
trails, but existing qualification exercised only a default root, with no child,
trail, loop or expiry assertions. Its trail synchronization filters generation
depth, not individual layer UID. It is therefore a future qualification candidate,
not the production shortcut for these assets. Shared-root native Question forces
and the already-qualified fixed-width trail export are used for this revision.

## Review priorities

Review default 0.75 body / 1.0 effect scale first, on dark, sand, concrete and
near-white backgrounds. Enlargement diagnoses problems; it does not establish
game-size readability. Compare grayscale structure and several successive rounds.
Inspect native first/extra particle ages, positions, radii, rotations and histories,
then the rendered wrap. Preserve one frame per tick and genuine native expiry for
arc/neutron trails and arc impacts. VDB effects must avoid a conspicuous terminal
cutoff; this does not impose exact-zero native grids on every vapor endpoint.

The read-only research agent proposed these directions. The dedicated read-only
review agent independently assesses the resulting art, provenance and inventory.
Neither role selects or promotes assets; the main agent owns integration.

## Fidelity follow-up

The 26 November 2026 follow-up retained five concrete priorities:

- Electrical bends should retain a discharge identity derived from its birth
  event, with a bounded repeating pattern. A global pattern change during a
  particle's life can turn a coherent leader into an unrelated bend.
- Distinguish vapor families through the spatial scale and strength of the
  existing native Simplex layer. Its temporal frequency remains zero for the
  current recurrence strategy. Proposed spatial scales of 0.12, 0.18 and 0.24
  for combustion, mint vapor and caustic billows are art trials, not accepted
  results or vendor recommendations.
- Inspect base, glow and combined sprites at actual size. Colored material
  carries the silhouette; pale emission remains a small accent. Internal dark
  facets provide contrast without adding an outline.
- For new ice and chemical fragments, test contiguous material regions rather
  than alternating every tiny triangle. Preserve accepted motion and compare
  the actual downsampled result before changing selected assets.
- Separate the primary event from late fragments through native births, speed
  and lifetime. Do not increase particle counts to conceal a weak primary shape.

Current position is not inherently a stable source identifier: a curl can cross
the center and reverse a sign test. The documented `particle.emitter` or explicit
groups require installed-build qualification before replacing that test. See the
[script data contract](https://docs.insydium.ltd/blender/nxQuestion/script/).

Cryo's staggered births failed native orientation recurrence with both compound
and single-axis Spin. Original witnesses establish active rotation, not the cause
of the mismatch. `nexus_spin_probe.py` compares six-source and single-source
particle-only fixtures, retaining numeric original ID, age and rotation values.
The six-source fixture must reproduce the defect before interpreting a difference.
[Spin documentation](https://docs.insydium.ltd/blender/nxSpin/) distinguishes
additive Spin from Absolute Rotate and Range by Particle Age; zero On Birth spin
must not be treated as a reset. Native pool-slot reuse remains an unproved
hypothesis, and current online controls still need beta3 qualification.

## Combustion material follow-up

The first completed Ultra poses of the research oxyfluoride candidate were
rejected as pale rounded puffs. Main and independent review agreed before the
remaining sequence rendered. The native inputs remain qualified and unchanged.
`nexus_volume_probe.py` reads their VDB fields and the preset graph without
rendering, saving the input blends or modifying any grids. Its retained report
is `diagnostics/oxyfluoride-volume-fields-r1.json` in the protected run.

The measured grids span approximately 300-2489 K. Across the selected window,
about 54-60% of density mass exceeds 1800 K, while only 3-12% exceeds 2000 K.
Several poses have no density mass above 2200 K. This supports an absolute soft
hot-interior mask rather than a per-frame normalization or hard 2200 K cutoff.
The earlier 700 K threshold covered most of the mass and produced an overly
broad pale overlay. Native density still supplies opacity support; increasing
emission alone cannot correct a broad opaque silhouette.

Blender's [Principled Volume kernel](https://github.com/blender/blender/blob/main/intern/cycles/kernel/svm/closure.h)
multiplies the Density input by its named density attribute when present. The
installed node defaults that attribute to `density`. An explicit density-field
shader must clear the attribute to avoid an unintended second multiplication.
The revised oxyfluoride, hexafluoride and corrosive materials do so. Corrosive's
same-source comparison also reduces extinction and routes emission into World;
its softened billows pass the sampled direction review, with full-loop review
still separate.

The preset's Object PNG follows `Combined_World -> Denoise -> Set Alpha`, while
the frozen native volume objects have an empty light-group assignment. Blender
exposes [Object.lightgroup](https://docs.blender.org/api/current/bpy.types.Object.html#bpy.types.Object.lightgroup),
and its [light-group passes](https://docs.blender.org/manual/en/latest/render/layers/passes.html#light-groups)
isolate the assigned lighting. A scoped Ultra A/B uses the same retained pose and
warm shader, changing only copied oxyfluoride volumes from unassigned to `World`.
It leaves the source, preset and other families intact. The completed check
increased alpha-weighted exported RGB from 510.25 to 567.21 in the base and from
8.12 to 11.82 in the hot layer, with exactly unchanged decoded alpha. It establishes
the emission route for that pose. The comparison is retained as
`art-reviews/oxyfluoride-emission-routing-r2.json`; its rounded-lobe appearance
was still rejected, so it does not establish final art or loop acceptance.

The additional generic two-turn Quill consultation separates broad colored
emission, narrow hot-core emission and extinction. It also warns that independently
compositing two copies of the same medium's alpha attenuates the background twice.
The current layer contract uses ordinary RGBA composition, so the candidate keeps
the hot overlay's extinction narrower and lower than the base rather than relying
on emission with zero alpha. Full results remain in `quill-generic-flame-material-r1`.

## Finite vapor endpoints

The installed beta3 properties describe smoke, temperature and fuel dissipation
as decay coefficients, without a time unit or numerical law. The current
[ExplosiaFX documentation](https://docs.insydium.ltd/blender/nxExplosiaFX/#dissipation)
also describes their effect without defining that law. A value of 35 therefore
does not establish an empty field within six or twelve ticks.

The online source-limit documentation distinguishes beta4's inclusive start
from older scenes, which begin one frame after Start. For the installed beta3,
limits 2-3 and 2-5 are expected to inject on frame 3 and frames 3-5 respectively;
actual exported fields and images must confirm that interpretation. Keep the
installed build distinct from newer online Flames and Extinction controls.

Review terminal alpha, terminal-to-peak mass and the final rendered frames at
actual size. Particle death alone does not prove that previously injected gas
has cleared. The existing game residue fade remains a separate stage, and its
presence does not establish native grid clearance. Require a visually resolved
ending, without inventing an exact-zero-grid requirement for every vapor.

The six-tick oxyfluoride tracer established this failure directly: its first
native render retained 40.8% of peak alpha mass and a visible orange puff at the
last tick, even though cinders and glow had cleared. A bounded native trial
changed only smoke dissipation from 35 to 100, preserving heat and fuel at 35,
source limits, cinders, motion, six ticks and the renderer. The installed UI's
soft maximum is 100; that value is a coefficient, not 100% removal per tick.
The selected second render retains 1.46% of peak mass, with a negligible trace
at actual size and a comparable initial burst. Its gas is not exactly zero.
The longer oxyfluoride residue passes unchanged at 35, ending at 2.85% of peak
mass. These decisions use native/render evidence rather than the game's
separate residue fade. Keep the rejected tracer and both selected receipts in
the protected run's `art-reviews` directory.

The same bounded smoke-only correction resolves the two other short chemical
tracers. Hexafluoride's retained final puff falls from 14.18% of peak review alpha
mass to a clear eight-bit preview; tiny sixteen-bit gas values remain (base
241/65535 and glow 77/65535). Corrosive falls from 36.59% to 1.14% of peak mass
while retaining its initial olive puff. Heat, fuel, source motion settings,
histories, fragments, six-tick duration and renderer stay unchanged. The longer
hexafluoride and corrosive residues retain the common coefficient35 and finish
at 0.795% and 3.919% of peak review alpha mass respectively. None of these vapor
decisions asserts a mathematically empty grid or credits the game residue fade.

## Open chemical curls and source residence

The controlled hexafluoride transfer comparison changed particle-to-fluid
velocity transfer from 100 to 40 percent. All paired fields and rendered images
changed, while the original emitter trajectories stayed identical. The weak
visual difference therefore does not establish an ignored control. Repeated
deposition along the same path is a plausible dominant influence.

The larger heading-sweep trial still rendered rounded advancing caps. Its source
radius retained roughly three quarters of its birth value at death, and source
smoke stayed constant. The final velocity blend also opposes the ending turn,
slowing travel near that cap. This is a script-based source-residence inference,
not a measurement of the fluid velocity field. The next controlled trial keeps
the early radius and reduces its late support without changing the transport,
material, or separately qualified fragments.

The installed emitter-source wrapper proves a constant per-source smoke value;
it does not establish an age-controlled `particle.smoke` multiplier for that
injection. Likewise, a very small particle radius is not assumed to switch a
source completely off. Actual fields and images decide the result.

A native trail-fed volume remains a fallback, not an implemented dependency.
The installed source dispatcher can consume generated CURVES children through
its mesh/curves path, but not an NX_TRAIL parent directly. Those children update
after native frame execution, so same-frame source timing would need separate
qualification. A persistent thin tube could merely create a tubular outline;
the goal remains a readable open bend in the gas.

## Rooted impact history

Original Lean impact buffers exposed a real center gap and nearly equal parent
path lengths, despite different widths. Stable registered source directions now
allow the first integrated displacement to cancel the source offset. The first
revised Lean result retains roots within 0.000824 world units of the center and
has genuinely unequal native path lengths. Parent/child shared samples,
post-fork visibility and empty terminal buffers are checked independently.

The seventh generic Quill exchange proposes a stationary root-capture dwell as
an alternative. Neither elapsed time nor zeroing velocity after displacement
proves that history recorded the original root. Stable source directions avoid
zero-length normalization, and the native buffer remains the authority. Longer
Standard strokes must retain enough history to preserve the original root
through their last live pose, including delayed afterstrokes.
