# Geothermal development

<a id="contract"></a>
## Contract

The guided interface/control-center extension is tracked in
[its implementation ledger](../geothermal-ui-implementation.md). The operations
owner indexes canonical bodies separately from underground simulation, owns
force-shared groups and processes at most 32 admission/summary/command records
per tick through the shared scheduler. Routine group commands cannot clear
individual recovery, bypass, circuit ownership or protection boundaries. Command
targets are frozen and revision checked; completing a queued target is persisted
before processing another. Read-only knowledge/boundary queries do not initialize
force survey ledgers. The interface is implemented with separate
[acceptance evidence](../geothermal-ui-acceptance.md). Physical mouse/keyboard
acceptance remains unverified after approved desktop access failed.

Optional industrial progression from Steam surveying through Exotic anomalous conversion.
The approved implementation contract is recorded in [the implementation ledger](../geothermal-implementation.md).
All six supported planets have deterministic underground fields. No underground surfaces
or ore-patch replacement is involved. Force survey knowledge is distinct from surface geology.
Ordinary commissioned operation inside confirmed limits cannot randomly destroy a factory.
Mechanical reach never grants permission to cross a geological or biological stop.
Geothermal graphics and feature sounds ship in the dedicated Graphics 7 companion,
through `ei_graphics_7_path` and `ei_sounds_7_path`. Shared alert artwork retains its
existing Graphics 6 owner. Gameplay prototypes and the crafting group remain in the main mod.

<a id="native-preview"></a>
## Native preview initialization

[Runtime initialization](../../../exotic-space-industries-remembrance/scripts/control/geothermal.lua)
queues introductory reservoir discovery only in an ordinary fresh world.
Native simulations use authored, bounded maps whose distant tiles may remain
invalid even after a chunk-generation request. They retain geothermal runtime
state and the production purge controller, but do not seed a new-world reservoir.
The actual Factoriopedia fixture verifies this boundary alongside native impacts
and continuous cosmetic delivery. Ordinary-world discovery keeps its existing
initialization and bounded search behavior.

<a id="power-helper-identity"></a>
## Power-helper identity and saved energy

`geothermal-config.pump_helpers` maps nine installation kinds to private
`ei-geothermal-<kind>-pump-buffer` prototypes. Their electrical parameters remain
the same as the legacy buffer; final graphics registration supplies each owner's
inventory icon and existing entity-name locale key for native electricity statistics.
These invisible, unselectable helpers have no independent death or Factoriopedia scene.

New installations receive their owner-specific helper immediately. The existing
bounded well service reconciles a legacy or missing helper before power checks,
including its paired return well before disabled, encased and global-pause exits.
Replacement creates an empty helper at the owner's position, force and quality,
transfers exact stored joules, then retires the original. A failed creation,
clipped transfer or failed retirement retains the original and retries on a later
visit. Correct helpers keep their native identity across further visits and reloads.
This does not rebuild geology, installations, queues, commissioning or service debt.

The old `ei-geothermal-pump-buffer` prototype remains a localized geothermal-group
category for historical electricity totals. Past aggregate usage cannot be split
by owner; future usage follows the replacement prototypes. Operating fixtures sum
legacy and owner-specific names when reporting total pumping consumption.
Native custody and migration coverage belongs to test-suite: geothermal, including
test-case: geothermal/reload and test-case: geothermal/configuration. Rendered
network-statistics inspection is separate from these native assertions.

## Implementation sources

- [Balance and research catalogue](../../../exotic-space-industries-remembrance/lib/geothermal-config.lua)
- [Prototype catalogue and conversion balance](../../../exotic-space-industries-remembrance/prototypes/geothermal.lua)
- [Machine sprite registration, including alpha models](../../../exotic-space-industries-remembrance/prototypes/geothermal-graphics.lua)
- [Generated alpha atlas catalogue](../../../exotic-space-industries-remembrance/prototypes/geothermal-alpha-assets.lua)
- [Generated machinery motion catalogue](../../../exotic-space-industries-remembrance/prototypes/geothermal-motion-assets.lua)
- [Native connector composition](../../../exotic-space-industries-remembrance/prototypes/geothermal-connectors.lua)
- [Independent purge head, chassis and foam presentation](../../../../foam-cannon-library/foam-cannon-library/cannon.lua)
- [Cosmetic purge stream custody and delivery](../../../../foam-cannon-library/foam-cannon-library/control.lua)
- [Persistent geology and bore sites](../../../exotic-space-industries-remembrance/scripts/control/geothermal-geology.lua)
- [Applied balance and interval settlement](../../../exotic-space-industries-remembrance/scripts/control/geothermal-balance.lua)
- [Native drilling and well accounting](../../../exotic-space-industries-remembrance/scripts/control/geothermal-wells.lua)
- [Deterministic geological incidents](../../../exotic-space-industries-remembrance/scripts/control/geothermal-incidents.lua)
- [Lifecycle, containment and circuit composition](../../../exotic-space-industries-remembrance/scripts/control/geothermal.lua)
- [Entity console and field dashboard](../../../exotic-space-industries-remembrance/scripts/control/geothermal-gui.lua)
- [Monitoring, groups and routine command queue](../../../exotic-space-industries-remembrance/scripts/control/geothermal-operations.lua)
- [Read-only operator presentation](../../../exotic-space-industries-remembrance/scripts/control/geothermal-presentation.lua)
- [Control-center views and selection](../../../exotic-space-industries-remembrance/scripts/control/geothermal-center.lua)
- [Player overlays and placement assessment](../../../exotic-space-industries-remembrance/scripts/control/geothermal-visualization.lua)

Contextual hazards share this overlay queue and object cap; the detailed
[Bloom presentation contract](mantle-bloom.md#threat-presentation) owns visibility,
rescue timing and marker priority. Geological warnings name stress causes, trend,
governor and corrective action separately from service shortages and contamination.

The shared [Informatron owner](startup-and-integration.md#contract) supplies progression
and operating guides. Age-dummy exclusion belongs to the
[research structure owner](research-and-progression.md#science-template-ownership).

<a id="operational-settings"></a>
## Operational settings and existing saves

Native runtime-global settings remain authoritative through Administration Options.
Yield, capacity and positive operational stress default to 1 (range 0.25–4);
maintenance remains 1 (range 0–10). The balance owner captures coefficients on
each field, settles old-coefficient recharge and the completed accounting window,
then adopts current settings at its bounded visit. Dormant recovery uses the old
applied coefficients; intermediate unobserved values require no replay.
Unscaled layer powers remain immutable. Capacity increases preserve absolute
joules; decreases clamp excess heat. Layer access and rupture damage use the same
effective-value calculation. Pending service captures its maintenance price and
shared completed-window ratio, including removal/replacement. Module-owned
`balance_version` snapshots legacy maintenance once; it does not rebuild fields.

Positive named stress and stimulation impulses use the admitted window's stress
coefficient. Recovery, thresholds and direct seal-crossing consequences retain
their constants. Field settlement records a rupture decision without invoking
another recovery pass; the incident owner revalidates its original producing bore
before applying damage. Reading GUI estimates never adopts settings or mutates
reservoir accounting. Bloom growth and new-cocoon deadlines have their own
[bounded owner contract](mantle-bloom.md#operational-settings).

<a id="conservation"></a>
## Conservation and authority

`storage.ei.geothermal` owns fields, bore sites, installations, force discoveries and schema versions.
Field energy, fluid and finite mineral ledgers are authoritative. Opening another bore cannot
duplicate them. Heat capacity is shared across accessible layers, not summed per well.
Native crafting owns consumed drilling materials; completed crafts advance a bore exactly 100 m.
Native generators own electrical conversion and spent-fluid returns. Scripts account only
underground transfers and debit actual accepted native writes. Local fluid buffers and connected
segment totals are different quantities and must never be interchanged during replacement.
Dedicated carrier ledgers begin at zero, including an absent table/key on a new
field. A producer admitted before first reinjection can make a zero debit without
failing or granting stock; only real accepted return fluid funds later extraction.
The circulation fixture checks absent ledgers, unrelated carrier preservation and
restart with native reinjection, heat debit and pumping energy.
Zero accepted extraction reports the existing output/supply blockage status even
before commissioning completes; positive extraction alone advances its ramp.
Public pipe ports follow each completion's actual circuit. The four prototype
boxes retain their authored indices while unused boxes have their external connections closed.
Production and sealed heads expose input/output pairs, reinjection exposes one inlet,
and service skids expose two supply inlets. The relief stack and pylon operate through
their underground and service connections. Vent collectors expose their capture outlet.
The disabled quench-stock recipe reserves native input/output capacity for its
scripted ten-unit-per-second transfer. Its nominal recipe amount controls buffer
admission in 2.1.24 and never represents a freely craftable conversion.

<a id="native-fluid-ports"></a>

Unreciped script-owned heads do not rely on automatic recipe-driven ingress.
`fluid_port` resolves an actual native connection target and its storage index;
it never chooses a pipe by proximity. Local input stock is consumed first, then
the connected endpoint. A segment is read/debited through segment methods and
never copied into a local buffer. Output uses incremental accepted writes into
that endpoint; rejected input is refunded to the exact captured source. Before
fresh extraction, retained local output is conservatively drained to the
connected endpoint. Without a connection, transfers use the body's local storage.
### Native fluid ports and legacy stock

Live storage indices are not prototype indices. Without a recipe, the pinned
engine enumerates the head's two inputs before its two outputs: prototype outlet
2 is runtime storage 3. Fixed recipes may compact/merge that ordering. Scripted
heads, collectors and quench equipment resolve prototype outlet 2 through
`get_fluid_box_prototype`, including the single/array return. Generic transfer
helpers continue to take actual storage indices. Native processors keep their
recipe-owned boxes and filters.

Port schema 1 reconciles existing installations on bounded visits. Old accounted
fluid in a head/collector's confirmed closed storage 2 is removed locally before
writing the accepted amount into its actual outlet; rejected stock returns to
the old storage at its original temperature. Incompatible or full outlets defer
fresh extraction until that stock drains. No reserve, service, pump or captured
vent ledger is charged again. Encased machines retain their buffers until rescue.
No surface scan, prototype-port relocation or connected-segment copy occurs.
Transfers smaller than the native `FluidAmount` quantum (`1/2^24`) are rejected without
debit, avoiding a positive floating-point remainder becoming an invalid zero native write.
Direct-steam and sealed-loop input enthalpy reduces the additional reservoir heat debit.
Inputs already at or above the output enthalpy stop unchanged instead of using the well as
an unmetered cooler. Mineral bleed removes its proportional return heat with its discarded fluid.
Maintenance settles after a shared field interval closes. Every producing installation retains
its accepted heat and a reference to that interval; the interval's actual extraction ratio owns
the upkeep multiplier. Requested output that never leaves a blocked buffer earns no upkeep.
Unsettled heat and service debts remain on the bore when a head is removed, preventing a
replacement from erasing consumption. The one-interval settlement delay is accounting latency,
not a change to the specified per-MW-minute, per-MWh or overdrive coefficients.
Each settled field window admits at most one second of its requested thermal rate, never
more than 150% of sustainable output. This aggregate guard applies before output writes:
newly registered wells cannot overdraw while the active rating sum is still forming, and
late records cannot create an implicit overdrive burst. Service prices that same admitted
one-second window; work-budget latency cannot turn queued time into cheaper overdrive heat.

Cold injection records a stress impulse only when native return fluid is actually removed.
The next field interval consumes that impulse once, including when production is blocked.
Rupture authorization is attributed to a producing installation with an active operator override;
the installation that happens to settle the shared field cannot become the rupture owner.
Unsupported penetration adds a named 0.5-point/second drilling source while the deliberately
bypassed operation is running without its required casing, completion or quench support.

<a id="lifecycle"></a>
## Lifecycle and timing

`control.lua` is the only dispatcher. Active installations use shared deadline queues, targeting
one update per second with at most 32 admissions per tick. Dormant field recharge is analytical.
No closed dashboard refreshes. Supplied event ticks propagate through every timed call.
Rig removal retains the bore, resets bypass authorization, and does not transfer depth to an item.
Cloning, blueprints, settings paste and circuits never copy dangerous drilling authorization.
Cloned adjustable geothermal processors clear and restore their selected recipe and quality
before clearing local fluids. This discards the copied native in-progress ingredient batch.
All cloned geothermal bodies start with zero stored energy. Native fixed-recipe progress and
completion counters reset before installation registration. Connected fluid segments retain
their own contents. Source machines and their paid operations retain native custody.
Cloned heat-export heads additionally reset their separate native heat buffer to the final
prototype's default temperature. Ordinary registration, save/load and movement preserve heat.
Each bypass checkbox carries the viewed target depth; an older multiplayer panel cannot arm
a newly changed target. The editing player's target action refreshes that panel's authorization.
Object-destruction registrations remove invalid installations without dereferencing them.
Player rotation immediately aligns the existing native drilling worker. Bounded well visits
also reconcile script-originated orientation changes. Both paths retain the worker and its
paid crafting progress.
An operator shutdown immediately revokes a quench assembly's completion support,
including the short period covered by its last successful quench operation.
Cultivation native crafting obeys operator/circuit shutdown and simulation disablement.
An uncontained cultivation bypass latches a trip until an explicit operator Start;
circuit enablement cannot clear it. Encasement retains ownership of the suspension
flag until rescue, so Start never releases a machine from a live cocoon.
Rescue consults the current native-operation owner synchronously; a shutdown issued
inside the cocoon cannot briefly resume crafting. Teleporting the same cultivation
vessel preserves its enabled state and latched trip, while clearing breach authorization.
Force merges re-admit all former pair records, including receivers removed from the active queue.
Individual ownership changes clamp requested extraction to the new operator's ordinary limit
and clear override authorization before settling incident work. Disabling simulation clears
displayed extraction. A closed survey pauses its native craft without consuming a second token.
An incomplete native drilling operation rechecks the current owner's geological permission
on every visit. Revoking a bypass pauses its worker without erasing earned partial progress.

<a id="circuits"></a>
## Diagnostics and native endpoints

Well-servicing research unlocks diagnostics and optional E/Q/Z inputs. Outputs are preselected
and initially disabled; disabling clears native filters. Heat-pipe bodies have no native circuit
connector, so each heat head owns a selectable circuit terminal. It is hidden from crafting,
excluded from blueprints, removed with its owner, and resolves to the same console. Other bodies
use their native connectors plus an unselectable output helper. Requested extraction remains
clamped to the operator's permitted maximum. Local Bloom stage is a bounded nearby-member query
performed only for enabled diagnostics or an open console. Native custom status names the actual
scripted operating state instead of leaving a commissioned well labelled as an idle crafter.

The control center pages twenty installations, known reservoirs or containment records.
Visible rows refresh once per second; selection spans pages. Force-owned groups can overlap
without changing pairing, resource custody or native recipes. Filter and receipt ownership
is checked after group/surface deletion and force changes. Surface display names fall back
to the supported planet's locale rather than creating a hole in LocalisedString arguments.
Native converters and turbines retain their own controls and expose native operating status.
Summaries count each entity and confirmed field once. A shared, bounded summary job serves
all interested viewers; closing the last viewer retires its lease and unfinished job.
Native-only views do not invent well condition. Electrical turbine samples remain distinct
from thermal extraction and shared sustainable power.

Routine group commands snapshot targets and validate force, identity, circuits, protective
roles and recovery state at execution. Running and extraction intents have separate revisions;
a rate change cannot cancel a queued shutdown. Only ten completed receipts per force remain.
Operations schema version 2 retains those IDs in a bounded per-force list; completion never
scans in-flight batches. Its one-time repair preserves pending commands and existing monitors.
Pending commands survive save/load. No group command spends engineering items, clears a cap,
resets a breach trip, resumes retained overdrive or arms a hazardous authorization.

Individual consoles keep identity, status, next step and authority above expandable details.
UI schema version 2 retires legacy roots and incompatible viewer elements on admission;
unrelated configuration changes do not rebuild geology or discard shared groups. A detached
console is used below 1500 logical screen pixels, where the native inventory and machine
window can leave insufficient width for a relative panel.
Depth is a draft until Apply/Enter; refresh does not overwrite typing. Dangerous actions use
an inline review followed by a separate arm action, with a fresh boundary/target/containment
check. Opening a review scrolls its warning and choices into view. Ordinary closure clears
an uncommitted review, not an existing operator authorization.

<a id="launcher"></a>
The Geothermal control center opens from a sprite button in the native top-left
`mod_gui` button flow, beside Ecology and Administration. Its toolbar has the same
personal toggle for launcher visibility. `storage.ei.geothermal.ui[player_index].launcher`
defaults to true and survives window closure, force changes and save/load. Hiding
the launcher leaves the open center intact and does not create empty mod-gui
containers. Initialization/configuration, player entry and singleplayer load
reconcile only this player's button; no polling is required. The old quickbar
shortcut is removed. The configurable geothermal input (Ctrl+G by default)
retains contextual console/center access when the launcher is hidden.
Research gating and E/Q/Z ownership remain visible. Open machine window closes the
preceding target before opening native inventory/recipe controls. Its suppression
guard exists only around the synchronous native setter, never in saved preferences.
An attached Back to geothermal button and the configured shortcut return to that
open machine without requiring world selection. Closing and reopening the entity
restores its ordinary console; unavailable native windows retain the console.
Native return strips have their own viewer mode and do not refresh machine widgets.
Separate assembler and recipe-selector anchors keep return controls available in
both native views. Recipe-less bodies use a detached geothermal console, avoiding
an invisible relative anchor. Sterile barriers have no native window; their
machine-window action is disabled with an explanation instead of dismissing controls.
Scripted heads without a recipe likewise retain their useful geothermal panel instead
of opening an empty native recipe chooser. Cultivation retains recipe selection.
An open native viewer recreates missing return strips at its bounded refresh without
opening a window or changing recipe/inventory custody. A closed native window or a
target that changes force retires its viewer. Disconnect/surface/force transitions
retain their intentional close-and-reopen behavior; loading never opens a closed window.
Entity sessions capture the player's viewing surface. The shared surface-change
event closes them, with the bounded viewer refresh also retiring a session whose
surface changed before event delivery. Cross-surface inspection is not inferred
from the entity's location; the session records the surface on which it opened.
The native persistence fixture uses a graphical checkpoint with a genuinely connected
player and an open heat-head window. Reload/configuration evidence records whether
the engine retained that window, then verifies return, shortcut and subsequent reopen.

Placement overlays are personal and read only existing force knowledge. Nine geographic
cells bound field lookup; native local queries bound wells and support equipment. Each view
limits eight fields, 64 wells, 16 support footprints and 512 native rendering objects. Two
due personal views are admitted per tick, with one-second refresh while active. Exact point
assessment checks at most 256 possible returns and reports unresolved nearest pairing on
truncation. It never discovers geology, pairs wells or advances simulation. Unpinned results
are invalidated on surface or proposed-machine changes. Underlying terrain is untouched.
Heat labels keep a constant screen size at field and well zoom levels while respecting the
player's UI scale. Field framing reserves scale-aware space for the native HUD and quickbar.
Depth diagrams are schematic and expose one shared heat budget; no invented spatial heatmap
or independent layer reserves are implied. Survey confidence gates all deeper restrictions.
Closing either GUI removes its viewer. Field reports distinguish estimates from measurements.
Detached windows close the preceding native window before construction. Their own synchronous
`on_gui_opened` events preserve the new root; opening an unrelated GUI still tears it down.

<a id="research"></a>
## Research and menu

Twenty finite technologies use deep-copied ESIR science templates, ordinary base count 100,
and existing final cost normalization/runtime scaling. The branch is excluded from mandatory
age-dummy prerequisites. Capability prerequisites survive flattened-tree mode.
The main mod owns `ei-geothermal` and eight ordered subgroups independently of companion sorting.
Approved machinery uses four explicit native animation directions, each owning
its own 32-frame atlas band. Base, shadow and additive glow remain separate.
The common crop shift preserves the ground origin and native pipe alignment.
Building inventory art comes from the same prepared model as its placed body.
`prototypes/geothermal-connectors.lua` owns feature-local native connector artwork.
Its presentation records identify the existing fluid-box owner/index and normal
connection; decoration never changes storage, filters or native connection coordinates.
Native pipe-to-ground artwork supplies permanent directional sockets, caps and frozen
patches. Linked workers and closed external ports remain excluded. Static sprite leaves
repeat across the containing animation while retaining its first-layer cadence.
The first overlay revision remains a private survey fixture until independent visual
acceptance under `art-prompts/geothermal/review-standard.md`; it is not shipping approval.
The basic and advanced drilling rigs split their fixed public bodies from the native workers' occluded moving
layer. Each part keeps its measured crop shift; native crafting drives that working animation.
All four drilling rig tiers declare `tall=true` before their workers are copied.
Native Hide tall entities mode therefore makes the public rig translucent and
unselectable while also fading any worker-owned moving layers. The other two
tiers retain the same flag on their currently invisible workers. No script-owned
toggle, replacement or migration is needed; existing entities use the updated prototypes.
The reviewed motion catalogue extends that split to the survey station. Its
native survey craft advances the recording drum and probe; each part retains its
own crop shift under one camera resolved over every pose. Directional ground-shadow
and status-lamp occlusion are explicit reviewed exceptions. An additive layer's
nonempty alpha is not proof of visible emission; export checks its RGB contribution.
The motion registration supports native crafting, linked-worker, generator and
explicitly ambient modes. Native-tested `always_draw + constant_speed` advances
even without a recipe or while script-disabled, so ambient motion must never stand
in for a pumping/power/containment indication. Other modes retain native operating
clocks and all fluid/energy accounting. No additional runtime scheduler owns art.
Transparent cultivation chambers use a combined native crafting animation: the
glass and enclosed organism share a beauty pass, avoiding an opaque fixed-body
holdout over the organism. Raw-to-atlas RGBA equality is checked before promotion.
Installed motion takes precedence over alpha body registration. The alpha catalogue
still supplies matching icons and retained source metadata, while linked workers
keep an empty base before their moving layers are applied. Alpha replay excludes
body files already replaced by the installed motion catalogue. Superseded static
sheets are retired only after their replacement and retained source bytes are verified,
and the presentation fixture reports no resolved prototype consumers of their exact
filenames. That scan includes hidden workers and descendants, while preserving icons.
The user-selected alpha pass uses complete static directional renders for the other rigs and
eighteen machinery families. Their workers remain invisible and retain exclusive native
crafting ownership and blueprint exclusions. The generated
[alpha atlas catalogue](../../../exotic-space-industries-remembrance/prototypes/geothermal-alpha-assets.lua)
is replayed by `integrate-alpha.py`; it does not claim strict geometry or connector approval.
Generators use native directional picture sets, heat heads preserve all sixteen heat-pipe
topologies, and sterile barriers use nine matching wall sprites. Fluid positions/storage,
heat connections and collision remain authoritative and unchanged by this alpha artwork.

<a id="purge-presentation"></a>
## Purge presentation

The optional reviewed `foam.target_pullback=0.75` moves the visible jet endpoint
toward the firing turret. Damage, sterilization and the centered, top-facing
impact variants remain on the original native stream. Its airborne art is hidden;
an action-free visual clone emits connected four-tick batches with the same art.
The registrar publishes bound muzzle measurements in a `mod-data` profile.
This is a candidate awaiting native lifecycle and continuous-motion acceptance.

`FOAM` pairs synchronous native source/created effects, then owns
one saved native stream handle and shared deadline entry per firing body in
`storage.foam`. Only a native start admits work. The library
`control.lua` dispatcher services at most64 due entries/tick, charging invalid
entries too; idle admission reads existing state without discovery or allocation.
Each service validates body, target, stream, surface and force, and gates emission
on activity, assigned target, a full shot of fluid and quality-scaled range. The measured muzzle and current
assigned target define visual contact; native leading remains untouched. Stream
position includes trailing particles and must not be mistaken for current aim.
Near contacts reduce or omit pullback, rather than shortening an already short
projected muzzle-to-target gap past a quarter tile. An original contact behind
the projected muzzle stays at that original contact. Native tail custody stays
queued through short interruptions and target replacement. Native fire can reuse
the same stream for a new enemy; each service reacquires the body's current target
instead of retiring custody with the original enemy. This allows resume without an invented shot event;
invalid handles retire. Saved queues resume without an on-load rebuild. Overload
skips cosmetic catch-up; it never changes native gameplay. Cosmetic streams own no
damage, treatment, splash, death effect, selection or independent player identity.
Existing cannon death, hit, sound and Factoriopedia ownership is inherited unchanged.

The [purge registrar](../../../../foam-cannon-library/foam-cannon-library/cannon.lua)
keeps eight fixed chassis facings separate from catalogue-declared independent aim
directions. The replacement uses 64 static head samples in every native state,
with optional neutral ownership trim over the unchanged authored paint. Legacy
16-direction catalogues retain their separate 32-frame stateless folded mechanism;
omitting that mechanism preserves every donor state clock. Per-facing projected
bearing offsets keep the independently aimed head seated on its fixed chassis.
The reviewed catalogue remains empty until actual native
appearance and combat parity are accepted. Draft fixtures call the same registrar.
One uniform fit applies to both scale and shift of every pass. Native
targeting arc, preparation range, cooldown and fluid costs retain their
gameplay owners. Native tests demonstrate that reducing `attacking_speed` slows
shots as well as animation, so the registrar preserves the donor attack speed.
The stateless idle clock is tested separately from the final
muzzle calibration; a visual change must not silently change combat throughput.
The replacement derivative preserves source UVs/materials and uses uniform scale.
The replacement adds no pipe or collar geometry. The supplied model's original
plumbing remains intact. At the user's request, the replacement catalogue selects
opposing inlets centered on the chassis: cardinal positions `(-1.5,0)/(1.5,0)`,
diagonal alternatives `(-2,0)/(2,0)` facing west/east before native quarter rotation.
Vanilla covers remain conditional on disconnection. Cover, shadow and frozen
layers shift inward by half a tile for east/west and one tile for north/south.
The artwork stays flush to the original base independently of the larger exterior
pipe grid. Small diagonal overhang is accepted; flush covers take priority.
When connected, a stock straight-pipe picture bridges the exterior pipe tile to
the foundation edge; frozen equivalents follow the same placement. It is hidden
when disconnected, leaving the flush stock cap. There are no modeled connectors
or permanently drawn internal pipe runs. Stock artwork and proportions stay unchanged.
The industrial-cannon derivative uses source scale 1.77, 50% above the earlier
1.18 fit. The user explicitly rejected further foundation geometry adjustments
and scale increases. The collision square is3.4x3.4 to enclose the entire measured
foundation (maximum source half-extent1.682), with4x4 selection. Its4x3 alignment
grid keeps centered side ports on native pipe tile centers; this alignment does
not constrain the square physical collision size.
The real ports move outward to keep adjacent pipes outside this physical footprint;
collision must not be shrunk to accommodate former donor ports. Visual crowding
and modest diagonal cover overhang are accepted. The replacement sets `tall=true`: native Hide tall entities mode
makes the whole cannon translucent and unselectable, leaving actual adjacent
pipe entities independently visible/selectable. This adds no script-owned toggle.
Storage volume/index and
flow limits stay unchanged; existing rear pipes need relocation when this layout
is promoted. Legacy catalogues/fallbacks retain their previous ports. Uniform
foundation sizing/placement and directional cover offsets establish contact.
Measured nozzle position, height and lip determine the replacement muzzle
calibration. Old 0.85-fit measurements and captures do not approve the new model.
Measured attack-center coordinates remain separate from sprite crop offsets.
Native comparisons across opposing headings rejected a global extra height
projection; an improvement at one heading cannot approve all muzzle anchors.
For the 64-direction replacement, only measured bearing offsets enter native
`gun_center_shift`. The elevated nozzle and zero scalar barrel length use an
explicit 256-sample creation table. Its uniform lookup samples inverse-project
onto the 64 visible head poses; vectors retain measured nozzle positions. The
tuple orientation alone does not change native stream position selection.
Private source-effect
telemetry checks actual native launch coordinates against the lip within one
32-pixel-per-tile world pixel, separately from visible foam contact. Uniform-key
and stepped-table experiments remain retained rejected evidence. This correction
does not alter the donor attack clock, transport, range, damage or fluid cost.
No additional runtime timer advances turret art. Death, hit, sound and authored
Factoriopedia scene ownership remain with entity presentation.

The same registrar owns reviewed foam leaves. Native stream timing and flight
remain unchanged. Shared configuration owns the reviewed impact radius and area-
scaled fluid cost; the initial NeXus target is 3.5 tiles / 1.96 times the original
0.2 consumption. Graphics enablement cannot affect balance. An optional catalogue
radius must agree with that owner. New staged catalogues bind the intended radius
and the configuration owner's hash without claiming appearance approval. Promotion
requires a separate catalogue-bound footprint receipt: exact-engine native damage,
configuration and diagnostic-guide radii, and independent review of paired clean /
diagnostic peak and collapse captures for every complete landing variant. The
measured substantial-radius interval must include the gameplay radius; reviewers
document the measurement method and exclude stray mist. Legacy/private catalogues
can omit the field, but cannot bypass this promotion gate. Staging may apply an
exact-source measured landing-anchor receipt: grounded-primary centres projected
to canvas pixels. Developing poses may use integer pixel translations to keep
their onset centered; registration freezes at the held pose through the fade.
Lossless padding/crop compensation preserves complete16-bit RGBA data, scale and
held-pose world placement. Each staged variant needs its own bound measurement
of the evaluated owning scene and ground-plane centroid; native appearance still
determines acceptance. Explicit source-derived
presentation transforms may correct ground foreshortening and height, but require
fresh renders, measurement and native footprint review. They never implicitly
change the configured radius. `initial_action` replaces the ordinary
landing action for the first particle. The vertical packet artwork follows travel
with `oriented_particle=true`; this does not alter native transport.
Purge render custody checks signed camera edges across every visible pose,
excluding only exact clean-verified empty poses or wholly transparent components.
A wider canvas preserves world size and pixel density but requires fresh packing
and anchoring. Static turret render journals commit every requested pass only
after successful Blender completion; interrupted recovery verifies bound inputs
and finished-frame hashes. Neither framing nor recovery grants appearance approval.
The connecting spine uses 35% compositing opacity with premultiplied neutral
white tint (`.35,.35,.35,.35`) and no inherited glow. The private matched-discharge
comparison improves density but does not approve source width or motion. The packet and splash retain their
own authored alpha; reducing accumulated link opacity never changes transport.
The spray must leave the cannon at no more than the aperture's transverse width,
then widen downstream. The native-reviewed spine scale is 0.25, with its registered
shift scaled uniformly to `{0.375, 0.0390625}`; the packet and physical launch table
stay unchanged. Reducing particle starting scale alone does not narrow the spine.
The current spine's native longitudinal sprite shift moves its backward texture
support clear of the barrel lip. Native spine mapping already follows the link
direction; adding `rotate_shift` rotates that offset a second time and separates
diagonal spray from the nozzle. The physical launch table stays at the measured lip.
`initial_action` contains the original
landing actions as independent exact deep copies plus one cosmetic splash.
Subsequent particles retain the same gameplay actions and a softer cosmetic
landing on every arrival, using the same reviewed artwork at 6% premultiplied
neutral opacity. The former 1/8 probability and 35% opacity allowed seconds-long
random blank stretches during sustained fire. Native review counts ground impacts
and cosmetic creations per tick, separately from judging accumulated visibility.
The catalogue can supply up to three `additional_splashes` beside
the primary `splash`. Each is a complete 32-frame animation; native
`AnimationVariations` selects one per cosmetic explosion. Both intensity classes
carry the same variation inventory. No extra gameplay action, runtime counter,
random scale or rotation is introduced. Directional catalogues may opt into
`oriented_splashes=true`: native explosion rotation points the cell's top toward
the incoming source. The selected top-facing catalogue retains the centered,
compacted authored cells and their shifts unchanged. The earlier bottom-facing
half-turn remains retained review evidence. Both intensity classes
use `rotate=true`, `correct_rotation=false`, and sprite `rotate_shift=true` around
the impact pivot. No runtime handler, extra gameplay action or per-tick work is
needed. A native diagnostic axis verifies the basis; early LuaEntity orientation
readings do not describe the rendered angle. All variants must meet the same footprint,
readability and clearing gates. Selection frequency and repeated-hit appearance
need native rendered evidence; there is no promise of uniform selection or no
consecutive repeats. The single-variant fallback remains for retained pilot
catalogues, not final acceptance of the user's varied-impact requirement.
Both splash intensities explicitly use zero native explosion height: the artwork
already encodes its shallow vertical geometry. Private footprint captures disable
grid snapping for the cosmetic burst and record/assert its actual impact position;
the witness machine suppresses unrelated construction smoke.
Both intensities use `lower-object-above-shadow`. Their shallow ground film stays
below machine bodies during sustained application and equipment rescue. The spine
remains airborne. Its optional exported endpoint treatment multiplies encoded
alpha by a declared horizontal smoothstep, preserving RGB, color metadata and
the reviewed crop. Export retains the untreated atlas and verifies both the raw
packing and all32 transformed frames before integration.
The replacement's native nozzle light uses size24, intensity0.6 and neutral
`{1,.98,.92}` color. Its64 static vectors follow the measured nozzle axis with
native chassis direction shifts. An empty animation carries that native light.
Foam materials remain non-emissive, and the cosmetic landing creates no light.
The accepted northeast pilot proves illumination and matched final consumption;
other bearings, light cessation and final multi-cannon cost require final evidence.
The splash has no damage, collision, light, sound, callback or lasting state.
The initial seven-tile substantial landed footprint is a review target; the final
radius follows reviewed native appearance. A 32-frame burst at speed 0.75 clears
in approximately 0.7 seconds. Each impact renews ten minutes of invisible ground
protection independently of the cosmetic lifetime; see the Bloom sterilization
contract. NeXus APIC body, secondary nxFoam and limited nxSheeter production tuning
remain unverified until combined simulation, transfer and native review pass.
Frame packing retains the stream's three-frame particle loop and dissolving tail.
The deliberately empty catalogue keeps these assets staged until review passes.

The November 15 completion decision freezes the r5 stream. Its 0.75-tile cosmetic
landing remains verified, while finite spine artwork can overrun that point; the
user explicitly deferred further correction. This is a recorded appearance
exception, not a changed gameplay endpoint or a visual pass. Exact-catalogue
promotion preserves the final derivative instead of rebuilding earlier metadata.
Only that recorded issue may qualify the foam appearance gate; native behavior,
footprint, cold states, performance, assets and other gates retain their checks.
The shipping verifier follows the bound cosmetic stream and rejects gameplay
actions on it. Feature-owned shipping media belong in Graphics 7; native final-data
QC distinguishes exclusive geothermal references from shared Graphics 6 artwork.

The private purge graphics benchmark keeps 32 bodies/targets and one 1600x1000,
zoom 0.4 camera, varying only the supplied 1/8/32-cannon population. Daylight runs
cover all three loads; matched 32-cannon midnight runs include nozzle-light cost. It
uses registered Nauvis land and six-tile column spacing so neighboring impact
footprints overlap. Readiness and completion require actual sterile-ledger
admission and renewed deadlines, with resolved pending protection queries. It
checks recent per-cannon native debit/impact and active flags, writes readiness
after 600 sustained firing ticks, and keeps the scene active beyond its 3000-tick
terminal marker through the 3600-tick engine exit. The complete performance CSV
is selected only after clean exit. A conservative contiguous 10-second tail,
excluding its last 1 second, reports drawing cost separately from presentation
waiting. Marker observation bounds protect warm admission; rows are not claimed
to be tick-aligned. Before the measured graphics interval, the cleanup probe
copies native-generated sterile state and advances that isolated copy to expiry.
It warms three complete drains, records twelve measured drains and 128 empty
controls, verifies the original state is unchanged, and retains native profiler
overhead. These owner-call measurements are separate from graphics frame cost
and from the actual ten-minute expiry scenario. The comparison reporter requires
24 distinct runs, three matched repetitions per workload, one fixed catalogue
per side and identical non-foam turret/media/light inputs. Compressed atlas bytes
describe file storage, not VRAM. Native qualification, timing measurements and
review of sustained-fire smoothness remain pending.

Current-controller benchmark comparisons enable the same 0.75-tile cosmetic
controller on both sides. Identical private creation observers count emissions
without per-event logs; their overhead is included in timing. Active bodies must
emit every four ticks and ten times per complete forty-tick window, including
after the terminal report through engine exit. The fixed 32-body matrix does not
establish sustained overload behavior or a hardware-independent frame-rate target.

The exact-catalogue finite-supply comparison supplies 30 units at two fixed native
times, observes starvation/restart, and retains actual damage, debit, launch,
impact and cosmetic-event traces. Stationary streams can consume many paid shots
per launch; the fixture does not equate those counts. Each supply window must
launch, and both quiet tails must stop damage, arrivals and all observed effects.
Its unregistered target proves treatment-effect delivery only. Registered Bloom
and multiplayer fixtures own treatment-ledger and expiry acceptance. Passing one
side does not establish cross-catalogue preservation.

After promotion, `render.py --shipping-bundle` uses the accepted catalogue for
capture inventory and expected hashes without applying draft artwork. It checks
installed Graphics 7 files, exact loaded catalogue equality and their use by the
native turret, stream and landing prototypes. The mode retains 64 aimed views and
supports authored Factoriopedia scenes; private presentation probes are excluded.
Hash/path checks establish source use, while fresh shipping-path captures and
appearance review establish the displayed result. The scene fixture photographs
the authored simulation rather than the encyclopedia window. Its final-data
receipt retains resolved purge death/trigger/corpse, hit and sound definitions;
audible and visual acceptance remain separate.

## Verification

An uncontained seal crossing resolves only when its colony is placed successfully.
Blocked placement refunds seed heat, damages the bore and closes the installation.
Reopening a capped or replaced head checks that unresolved crossing before work
resumes. A functioning containment system can resolve it safely. Disabling Bloom
through the map option admits the crossing under that selected policy.

test-suite: geothermal
test-case: geothermal/candidate
test-case: geothermal/reload
test-case: geothermal/configuration
test-suite: geothermal-catalogue
test-case: geothermal-catalogue/candidate
test-suite: geothermal-performance
test-case: geothermal-performance/candidate
test-suite: geothermal-presentation
test-case: geothermal-presentation/candidate

The save-backed fixture serializes partial native drilling, local buffers, geology, pairing,
knowledge and shared maintenance-window references. Reload resumes the original craft once.
Configuration coverage changes only the private helper's version, not geothermal's schema.
The catalogue matrix combines both trigger modes, both tree modes and scaling on/off.
Performance profiles use real native well bodies with external fixture supplies. Their
LuaProfiler logs measure only the production dispatcher, not the supply harness or a whole
factory. Timings never participate in simulation decisions. Each budget preset measures
empty state, 100/1000 pairs, open/closed dashboards, active overlays, saturated routine
commands and four seeded mature colonies. Additional phases exercise settings
adoption on 1,000 explicitly authored independent reservoir owners and capped
personal rescue overlays. Settings receiver dispatch has its own profiler;
first/last owners and colonies must observe both coefficient extremes. These
fixture reservoirs and their seeded reserves are preparation, not a claimed
gameplay reassignment or duplication operation. The new operations queue is limited to 32 visits
per tick independently of geological hazard settings. Open-dashboard measurements require
completed 2,000-installation samples; closed measurements require retired leases and zero
summary admissions after warmup. The actual two-client fixture additionally measures 600
ticks with shared summary interest and verifies independent closure. Graphical, physical-input, actual
two-client and package evidence remain separate from these dispatcher measurements.

The [interface acceptance report](../geothermal-ui-acceptance.md) records current
static/final-data, native Quality/reload/configuration, eight-locale rendered,
two-client and isolated performance evidence. The final multiplayer checkpoint
preserves a partially completed command and uses a restarted first target to
detect replay. Physical input, native-speaker wording and final artwork retain
their separate boundaries; native fixtures do not certify them.
