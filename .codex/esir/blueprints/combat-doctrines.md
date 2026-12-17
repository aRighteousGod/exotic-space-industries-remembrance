<a id="contract"></a>
# Pyric Radiance and Ballistic Divergence

Four doctrine settings own two independent native-effect systems, both enabled with
Tempered by default. Ten doctrines per system share numerical records with startup
tooltips and Informatron. Selections persist while disabled. Concept credit:
DataCpt; independently authored implementation uses ESIR helpers and base art.
Optional counterpart identifiers occur only in dependency metadata. Runtime
warnings use the integrated names and leave both counterparts loadable.

## Implementation sources

- [pyric-radiance-config.lua](../../../exotic-space-industries-remembrance/lib/pyric-radiance-config.lua)
- [ballistic-divergence-config.lua](../../../exotic-space-industries-remembrance/lib/ballistic-divergence-config.lua)
- [combat-doctrines-dependencies.lua](../../../exotic-space-industries-remembrance/lib/combat-doctrines-dependencies.lua)
- [pyric-radiance.lua](../../../exotic-space-industries-remembrance/scripts/data-final-updates/pyric-radiance.lua)
- [ballistic-divergence.lua](../../../exotic-space-industries-remembrance/scripts/data-final-updates/ballistic-divergence.lua)
- [ballistic-divergence-compatibility.lua](../../../exotic-space-industries-remembrance/scripts/data-final-updates/ballistic-divergence-compatibility.lua)
- [surveyor-weapons-config.lua](../../../exotic-space-industries-remembrance/lib/surveyor-weapons-config.lua)
- [hide-surveyor-weapons.lua](../../../exotic-space-industries-remembrance/scripts/data-final-updates/hide-surveyor-weapons.lua)
- [bullet-visual-config.lua](../../../exotic-space-industries-remembrance/lib/bullet-visual-config.lua)
- [bullet-visual-assets.lua](../../../exotic-space-industries-remembrance/lib/bullet-visual-assets.lua)
- [bullet-visuals.lua](../../../exotic-space-industries-remembrance/scripts/data-final-updates/bullet-visuals.lua)
- [bullet-impact-config.lua](../../../exotic-space-industries-remembrance/lib/bullet-impact-config.lua)
- [bullet-impact-assets.lua](../../../exotic-space-industries-remembrance/lib/bullet-impact-assets.lua)
- [bullet-impact-effects.lua](../../../exotic-space-industries-remembrance/lib/bullet-impact-effects.lua)

## Ownership and flow

Configs own scalars; private effects and flight coverage are data-stage derivatives.
The optional standalone trajectory bridge runs early after assembler reskin.
Ballistics runs after fleet finalization and before spider observations. Radiance
runs last after fuel/performance aliases. Informatron reads stage-neutral configs.

```mermaid
flowchart LR
  S[Startup doctrines] --> B[Native ballistic conversion]
  C[Optional standalone compatibility] --> B
  F[Final spider fleet] --> B
  B --> M[Magazine flight presentation]
  M --> O[Immediate spider observations]
  O --> V[Final fuel and performance effects]
  V --> L[Pyric Radiance]
  S --> L
  S --> I[Tooltips and Informatron]
```

<a id="standalone-bridge"></a>
## Standalone trajectory compatibility

The early optional bridge synchronizes all eight exotic magazines with the
standalone counterpart's uranium magazine capacity and first projectile delivery.
It copies target type, starting speed, angular/range deviation and maximum travel
when those fields exist, preserving each exotic projectile and complete payload.
The historical Surveyor restoration remains inactive. Counterpart detection reads
the shared dependency metadata; no integrated toggle gates this compatibility.

The late Ballistic Divergence pass treats that restored result as its baseline.
Enabled doctrines apply their capacity multiplier once and derive their own
scatter/travel; disabled integration preserves the standalone compatibility result.
The overlap fixture snapshots both sides of the early bridge and the late
conversion boundary, including a Saturation capacity case.

<a id="payloads"></a>
## Payload preservation

Direct instant deliveries retain launch probability/repeats and source effects.
Each complete target payload moves to its own projectile; source-only siblings
remain instant. Unsupported conditional/scripted branches stay intact and are
reported once. Preserve source-type records/order. Capacity rounds upward once
per fully supported bullet item; shotgun/robot capacity stay native. Defender uses
its own payload. Shotguns retain cone, speed, geometry, pellet counts/penetration.
No new ammunition, progression or scripted damage.

Generated bullets use a 0.1-by-0.5 collision box and speed 1 tile/tick. `not-same`
prevents own-force interception; other allied forces and neutral terrain intercept.
Authored splash/fire filters stay intact. Piercing magazines receive a continuation
health budget of 25 times base physical damage. Native continuation crosses only
killed targets; a surviving target stops the projectile regardless of remaining
budget, as confirmed by the engine fixture and the
[Factorio developer explanation](https://forums.factorio.com/viewtopic.php?p=619879).
Exotic rounds remain single-impact.
Acquisition range/cooldown/damage modifiers stay native. Terrain floors
preserve stronger resistance and affect all physical damage sources.
Rock eligibility includes the native rock-classification flag, covering Gaia
boulders, plus legacy rock names for compatible prototypes without that flag.

<a id="travel"></a>
## Bounded native travel

The hiding owner and ballistic pass share the pure parked Surveyor catalog.
Hidden active vehicle/spider mount guns remain compatible consumers; only hidden
catalog weapons are excluded. The shared baseline `B` covers compatible active
weapon acquisition range, ammunition range modifiers and muzzle allowance,
with normal-quality floors of 30 tiles for bullets and 1 for pellets.
Incoming delivery distances, including the implicit 1,000-tile default, never
raise this baseline. Defender uses its own attack parameters.

Doctrines supply fixed `overtravel_tiles` budgets: 0, 2, 0, 3, 8, 5, 6, 8, 11, 16.
Factorio 2.0.77 also scales native delivery travel by firing-weapon quality `q`;
mixed ammo/weapon probes confirm weapon ownership, including handheld guns.
For physical budget `O` and maximum supported multiplier `Q`, requested bullet
deviation is `0.40 * scatter`; pellets request their authored range deviation
times the shotgun variation multiplier. Effective deviation is
`min(requested, 2*O/(2*Q*B+O))`; delivery `max_range` is `B/(1-deviation/2)`.
The physical interval starts at `q*B` and ends no farther than `q*B + q/Q*O`.
Its global upper endpoint is `Q*B+O`; conservative scaling of muzzle allowance
covers every quality's acquisition reach. Incoming ranges remain irrelevant,
including when requested pellet deviation exceeds 2. At zero budget,
distance variation is zero; angular bullet scatter and native pellet cones stay
independent. Compatible weapons share a ceiling rather than receiving per-turret
limits. Objects inside it remain valid collisions.

With current maximum quality multiplier 1.5, bullets use baseline 49.7 and pellets
21.41875. Maximum-quality ceilings are 77.55/90.55 and 35.128125/48.128125 tiles
for Tempered/Terminal Barrage respectively. Defender retains its 30-tile normal
floor, so its maximum-quality ceilings are 48/61. This engine-backed correction
keeps the doctrine table's physical tile budgets unchanged.

Private bullets have speed/max speed 1, zero acceleration and launch-speed variation.
Pellets preserve native cone, count, geometry, speed, penetration and payloads.
Unsupported structures and non-progressing/decelerating external pellets retain
their branch and receive one exclusion report. Feasible original deliveries still
declare private helpers. Native expiry owns missed-round cleanup; no runtime scan
is added. A missing original projectile cannot supply a faithful saved helper.

<a id="thermal"></a>
## Thermal boundary

The fuel catalog enumerates thermal fires/stickers/streams and palettes. Acid and
bespoke energy effects are excluded. Fire/stream lights keep colors. Stickers have
no light field: visible-only native effects create 12-tick light helpers every 12
ticks, preserving damage/lifetime cadence. Finite ordinary effect registries
preserve authored exotic bursts, plasma, Tesla, Lance, Emerald and special death
effects. Ordinary light radii cap at 64 and intensity at [0,1]. Extra nuclear
illumination uses a separate 30-tick light helper; the existing camera effect,
duration and damage stay intact. Spread,
effect lifetimes, maps, flashlights, night vision and day cycle retain their owners.
Each light is transformed once from original values.

<a id="lifecycle"></a>
## Lifecycle

Stable private projectile/light identities exist even when disabled. Data rebuild
leaves baseline source references intact in that mode. No items/technology/storage
need migration. Validate partial magazines/live effects through startup changes.
Saved native stacks can retain more remaining rounds than a newly reduced magazine
capacity; do not resize or refill them. Engine transitions verify their exact
remaining-round consumption. Disabled sticker/flash helpers retain stable names
with zero light intensity, while saved projectile helpers retain impact payloads.
New travel bounds apply when rounds launch. Already launched native projectiles
finish with saved distances and payloads; no migration deletes or respawns them.
The native transition fixture saves a fired legendary projectile with ammunition
and turret damage bonuses; disabled/Tempered rebuilds retain its single 45-damage
impact and exact saved magazine consumption. Both selections remain saved while
the toggles are disabled.

<a id="overlap"></a>
## Optional overlap warnings

[compat.warn_combat_overlap](../../../exotic-space-industries-remembrance/scripts/control/compat.lua)
checks each enabled startup toggle independently against optional dependency
metadata and prints one warning for that integrated system to a connected player.
[The shared dispatcher](../../../exotic-space-industries-remembrance/control.lua)
calls it only on `on_player_joined_game` and for connected players on
`on_singleplayer_init`. These hooks cover multiplayer joins and singleplayer save
loads; respawns and cutscene completion do not repeat the warning. No persistent
warning state or timer is needed. Neither `on_load` nor data-stage logging tries
to access players. Disabling a toggle preserves its saved doctrine selection.

<a id="tick-flow"></a>
## Timing

Combat effects need no control handler, script scheduler or runtime scan. The
load-entry warning is an untimed, read-only check with native player printing.
Native projectile simulation and sticker cooldown effects own engine work.
Evaluate rendering and simulation
separately from script UPS.

<a id="verification"></a>
## Verification and limits

Use [the QC driver](../../../scripts/invoke-combat-doctrines-qc.ps1) and
[fixture notes](../../../scripts/qc/combat-doctrines/README.md). Cover twenty
doctrines/four toggle combinations, payloads, pellet counts, research/quality,
Defender/spiders, collision/penetration/range and save transitions. Headless results
cannot establish appearance; inspect graphical night scenes. Reports stay ignored.

Current focused engine evidence on 2.0.77 covers 24 final-data phases, 109 firing
cases per selected runtime doctrine, four real-counterpart toggle/load cases,
native save transitions, and shared localization translation. Night captures
cover disabled, Tempered and Apotheosis presentation with actual silo launches.
The separate 100-turret rendering scene contains 300 active projectiles and no
screenshot work. Its frame interval is display-limited, so CPU preparation/render
timings and headless simulation are useful bounded measurements; they do not
establish uncapped GPU cost or whole-factory UPS. MP client rejoin is not covered
by the singleplayer overlap fixture.

<a id="magazine-presentation"></a>
## Magazine flight presentation

[bullet-visual-config.lua](../../../exotic-space-industries-remembrance/lib/bullet-visual-config.lua)
owns the independent Off/Lean/Standard startup setting; Standard is the default.
It also owns independent body and effect size multipliers, defaulting to 0.75 and
1 respectively. Each accepts values from 0.25 to 2.
[bullet-visual-assets.lua](../../../exotic-space-industries-remembrance/lib/bullet-visual-assets.lua)
maps the eleven magazine families to separate body/effect and base/glow atlases.
[bullet-visuals.lua](../../../exotic-space-industries-remembrance/scripts/data-final-updates/bullet-visuals.lua)
runs after ballistic conversion and before spider observations. It decorates owned
projectiles, clones foreign shared projectiles, and appends damage-free beam
explosions to instant deliveries. No runtime event, state or scheduler is added.
Flight and tracer layers retain their shared padded origin with `no-crop` and
`rotate_shift=true`, keeping the compact core and longer glow wake registered
when the engine rotates them. The Ultra faceted revision uses rigid opaque bodies
with adjoining dark and bright material faces, internal charge highlights and
option D proportions: bodies at 75% of the previous faceted size, with tracers,
particles and residue retaining their previous dimensions. Both bodies and effects
render at 256 pixels per frame instead of 128, then export with sprite scale 0.5.
Each startup multiplier applies after that export scale to its own base and glow
layers. The effect multiplier also controls instant tracers and residue. Bodies
draw over effects. Conventional wakes shift to the scaled body's rear using the
exported attachment distance in tile units; their own width and length remain
independently adjustable. Rotation preserves each layer's origin and attachment.
This introduces no runtime state and requires no migration.
Firearm, piercing and uranium use straight conventional tracers. Compound retains
its paired chips and other effects. The native NeXus revision gives arc unequal
rooted forks, oxyfluoride combustion tongues with hot interiors, hexafluoride mint
chemical curls and flakes, corrosive rolling billows, neutron an axial ionization
wake with phase-offset sparks, morphium opposed orbiting facets and cryo trailing
ice splinters, plates and chips. Four body pairs change: neutron becomes a compact
smooth energy core, arc a blunt conductor, corrosive a sheared viscous plug and
compound a shouldered penetrator. Seven bodies remain unchanged.
The six non-arc effects balance visual mass without exact mirrored silhouettes.
There is no dark contour shell. The existing 53 atlas names
remain, with flight atlases now holding effects only; 22 body atlases bring the
total to 75. Flight draws four layers instead of two so the controls can act
independently. The seven revised attached effects each use a selected native loop
of 48 consecutive ticks, recorded in the asset table and selected-source manifest.
Three whole periods warm up the simulation.
An additional native continuation frame is retained as seam evidence and excluded
from the atlas; no duplicated endpoint, crossfade or interpolated frame is added.
The seven 48-tick wakes offer launch variations starting at frames 1, 3 and 5.
Each variation advances the wake, body and both glow layers by the same offset.
The retained effects and all bodies keep their eight-frame sheets. Every
animation advances one frame per game tick (`animation_speed=1`). Instant tracers
retain six frames/ticks and residue twelve frames/ticks, with unchanged layer counts.

Off leaves existing ammo and projectile flight presentation intact. Lean adds the body
and accompanying tracer or particles. Standard also emits native trivial smoke for uranium and the
eight exotic rounds, at most one emission per eight ticks with a twelve-tick
lifetime, no wind and no native random drift. Uranium draws a small straight
afterimage; exotic residue uses its family's particle, vapor or electrical treatment.
All helper identities are declared
under every setting combination. The pass preserves damage actions, launch
physics, collision, range, magazine capacity, research and existing muzzle effects.
The independent impact selector below owns contact bursts. Flight presentation
introduces no dynamic light or shadow.

Only known Bullet Trails cosmetic entries are removed, only within the eleven
covered magazines and their private projectiles, and only when visuals are enabled.
No dependency or runtime integration is required. Unrelated ammo, shotguns and
robots retain their presentation. SALVO owns the approved atlases.

The dedicated [bullet-visuals fixture](../../../scripts/qc/bullet-visuals/README.md)
retains historical 2.1.24 engine evidence. Its receipts are separate from the historical
2.0.77 combat-doctrines evidence above. Final-data preservation, native firing,
reload, configuration transitions, graphical review and performance are separate
acceptance claims. Staged helper asset paths do not establish shipping pack wiring.
The faceted art pass has Ultra render, framing, lossless-packing and exact shipping
replacement evidence. The three-family concepts received user visual acceptance;
the closed native test matrix was not restarted for this art revision.
The subsequent [native NeXus asset revision](../asset-generators/bullet-visuals/NEXUS.md)
has separate source, render, visual-review and exact-promotion receipts under its
protected run. Its four bodies and seven effect families do not expand gameplay
scope. The replacement inventory is 51 PNGs and two Lua tables, with 112 other
PNGs retained byte-identically. Native particle/export qualification, sampled
visual review, viewer function checks and continuous playback are distinct claims;
only the actual receipts establish which are complete. This revision does not
include new Factorio engine validation.

<a id="magazine-impacts"></a>
## Magazine impact presentation

SALVO is the required standalone owner of all eleven magazine visual families. Its data-stage
definitions supply flight, instant tracers, residue, bursts, muzzle flashes, magazine ground
pictures and target-bound animation. ESIR owns each existing helper and gameplay sticker ID,
applies damage and slowing once, and keeps Original as the legacy presentation.
The source override is `salvo_source` in the development profile. The 203 transferred
images live under `__salvo-projectile-effects__/graphics/`.

[bullet-impact-config.lua](../../../exotic-space-industries-remembrance/lib/bullet-impact-config.lua)
owns Original / Custom (Lean) / Custom (Standard), defaulting to Custom (Standard).
Its separate impact multiplier defaults to 1 and accepts 0.25–2. Original ignores
that multiplier and preserves the existing burst, smoke, light and timing fields.
Body and flight-effect controls remain independent; custom impacts work with flight
visuals Off and with direct instant deliveries when Ballistic Divergence is off.

[bullet-impact-assets.lua](../../../exotic-space-industries-remembrance/lib/bullet-impact-assets.lua)
maps eleven families to 88 SALVO atlases, with base and glow layers for
variations A and B in each tier. Every frame lasts one tick. Lean uses 12 ticks.
Standard uses 24 for firearm, piercing, uranium and arc, 36 for compound, cryo,
oxyfluoride, morphium and neutron, and 48 for corrosive and hexafluoride. Every
pair shares a zero-shift contact pivot, scale 0.5 and a transparent final frame.
The 16-bit Ultra passes render at 512 pixels internally and export at 256 pixels
before symmetric lossless cropping.

Compound splits into two shouldered pieces. Cryo throws plates, splinters and
chips with a blue fracture face under the pale glint. Morphium shears inward.
Neutron opens with a compact blue-white snap followed by unequal ion streaks.
Standard corrosive moves from wet spatter into olive vapor, hexafluoride folds
mint vapor around sparse flakes, and oxyfluoride burns down to smoke and cinders.
The separately authored Lean sequences compress each material response into a
short hit. Piercing uses a contrast grade on its original Ultra poses. Firearm
spall, uranium fragments and arc's rooted forks and afterstrokes retain their
previous atlas pixels.

[bullet-impact-effects.lua](../../../exotic-space-industries-remembrance/lib/bullet-impact-effects.lua)
builds stable private conventional helpers and retains the eight existing
`ei-<family>-ammo-impact-burst` identities. Custom modes replace those bursts'
animation and local impact smoke, clear their light/sound and donor fade/scale
animation, and retain non-smoke created effects such as scorchmarks. Original
does not mutate the eight existing prototypes; unused conventional helpers are
faithful donor copies. The shared vanilla `explosion-hit` prototype is never changed.

The magazine finalizer calls this owner after ballistic conversion. It substitutes
only recognized `explosion-hit` targets in direct instant deliveries, including
owned projectile actions/final actions. Source effects, unknown foreign bursts,
nested/area payloads, target-native `activate-impact`, statuses, DOT, slows,
trigger gates, offsets, repeat counts and probabilities remain intact. It privately
clones shared foreign projectiles before presentation changes. Those clone and
helper identities remain declared across startup modes, including Original with
flight Off. No runtime storage, events, timers or migration are introduced.

These are transient presentation helpers, not independently selectable machines;
new conventional helpers are hidden and need no separate death effects or
Factoriopedia scene. Existing weapons, canonical body death effects, muzzle
flashes and attached status stickers retain their original owners.

### Attached exotic magazine reactions

The eight exotic magazines attach their existing primary and accent stickers in
`exotic-magazines.lua`. The primary owns the damage and slow; the accent has its
own shorter lifetime. `ei-bullet-lingering-style` selects their animations at
construction in `exotic-magazine-effects.lua`. Original uses the authored
sticker records. Custom Lean displays the primary and an empty accent sprite.
Custom Standard also displays the finite accent. Both use the same target anchor.
Primary loops run for 48 ticks (arc), 72 (compound), 96 (oxyfluoride),
144 (neutron and morphium), 216 (cryo), 240 (corrosive), or 252 (hexafluoride). Cryo's overlapping
condensation banks originate at six sites around the target during its five-second slow.
Corrosive ink stretches into a hooked sheet, opens a gap, and gives off vapor
as its wet tips recede. Six custom primary stickers emit finite world-space
sprites through native `update_effects`. Snowflakes open against the frost for
13 ticks and leave on three staggered 72-tick paths. Four vapor curls pinch off
20 ticks after their respective births in the ink loop. Oxyfluoride smoke rises
from the shell every 16 ticks. Hexafluoride throws a hooked teal curl on tick
21, parts its counter-rolling crests on ticks 112 and 114, then releases a
wide translucent veil on tick 184. The paired puffs keep separate launch positions.
Neutron develops a raking pair, a dogleg and a fan from ticks 10, 59 and 108.
Compound's vibrating cyan plate sheds two chips and fine filings at tick 18.
Morphium's graft hooks, spreads and crawls across the host in three successive
gestures, and Arc's relay stays attached. Each free sprite finishes
its remaining trajectory at the position where it was released, including
after the target turns or the sticker expires. Accents have one frame per lifetime tick, ending in
transparency. SALVO owns the sheets. Impact and flight
style settings are independent. [Render and review workflow](../../../scripts/art/bullet-lingering/README.md).

Verification: test-suite: exotic-magazines, test-case: exotic-magazines/candidate.
The fixture checks the selected sticker art and native release definitions.
Use the moving-target review scenario for the handoff and final dissipation.

The firearm/corrosive/morphium pilot has user visual acceptance and is reused
without pixel changes. The remaining eight families have Ultra source/render,
lossless packing and offline review evidence. See the
[generator dossier](../asset-generators/bullet-impacts/README.md) and
[offline preservation fixture](../../../scripts/qc/bullet-impacts/README.md).
The 162-scenario host-Lua matrix checks all three impact styles, flight modes,
impact-scale endpoints/default, instant/owned/foreign delivery and Bullet Trails
presence. It does not establish Factorio final-data acceptance, native rendering,
reload behavior, multiplayer or performance. No new Factorio run was authorized
for this asset integration; historical combat/flight receipts remain separate.
