# Mantle Bloom

<a id="contract"></a>
## Contract

Sterile barriers require current electricity, enabled pylons and unexpired membrane supply
at the supplied growth tick; a stale displayed pylon state cannot sustain a powerless barrier.

The Bloom is a resource-accounted hostile industrial organism released by deliberately unsafe
deep penetration. It has its own hostile force and does not use biter evolution. Four stages
occur at biomass 128, 512 and 2,048. Each colony is capped at 32,768 occupied tiles, 64 stationary
organs and 96 mobile organisms. Growth remains connected and within 256 tiles of a living root.
Biomass moves between forms without duplication; new growth spends biomass and heat.

## Implementation sources

- [Hostile prototype families](../../../exotic-space-industries-remembrance/prototypes/mantle-bloom.lua)
- [Reviewed sprite registration](../../../exotic-space-industries-remembrance/prototypes/mantle-bloom-graphics.lua)
- [Generated sprite catalogue](../../../exotic-space-industries-remembrance/prototypes/mantle-bloom-assets.lua)
- [Ground and cocoon layer composition](../../../exotic-space-industries-remembrance/prototypes/mantle-bloom-ground.lua)
- [Reviewed ground and cocoon catalogue](../../../exotic-space-industries-remembrance/prototypes/mantle-bloom-ground-assets.lua)
- [Colony resources, combat and equipment rescue](../../../exotic-space-industries-remembrance/scripts/control/mantle-bloom.lua)
- [Read-only visible threat markers](../../../exotic-space-industries-remembrance/scripts/control/geothermal-hazards.lua)

<a id="threat-presentation"></a>
## Contextual threat presentation

The root, node, siphon, brood loom and furnace use bespoke 32-frame ground-anchored
pressure cycles from Graphics 7, with separate shadows and applicable surface glow.
Siphon loops remain seated, the brood chamber stays open, and the furnace's amber
horseshoe follows the actual throat rim. Their matching inventory
and encyclopedia icons come from the same models. Presentation registration clears
native static-picture precedence without changing hostile state, collision,
resistances, targeting or death-effect ownership. Encasement and blight use their
reviewed Graphics 7 ground, tissue and glow layers. Scavengers and carriers
use separate sixteen-direction crawl and strike cycles, each with sixteen frames
and native shadows. An optional atlas-matched dorsal seam uses a separate native
glow layer for nighttime identification; it shares the body's direction and pose.
Movement speed, attack range/damage and collision retain their
gameplay owners. The existing mantle death effect replaces the unrelated donor
biter corpse; these organic sprites deliberately have no player-color mask.

Encasement has four stages within each 1/2/3/5/9-tile presentation band. The bounded
encasement queue rederives the band offset while advancing at quarters of each
captured duration. Ground art uses `lower-object` so rear pieces cannot paint over
a machine roof. Collision, combat, original machinery and terrain remain authoritative.
Before encasement, a neutral, nonselectable `ei-mantle-bloom-contact` helper shows
the first-stage tendrils. It is derived presentation, absent from colony membership,
biomass, hostile discovery, crafting, death effects and Factoriopedia. Creation or
repair failure cannot change contact progress, admission or rescue deadlines.
Contact revisits reconcile its surface, position and size without another cadence.
Successful cocoon creation destroys it; failed admission leaves contact visible.
Release, direct removal, silent destruction, contact loss and bounded disable/surface
cleanup destroy it idempotently, including when its original machine is invalid.
Optional saved references and legacy band offsets repair at their next bounded visit;
the module presentation version does not require a world scan. Prepending a new
size band cannot leave saved cocoon indices attached to an obsolete atlas offset.
Contact helpers and cocoons bypass their own placement grid on creation and
same-surface teleport, and use the exact
target centre. This includes even-sized machines. The existing bounded cocoon
visit also repairs older snapped positions without changing captured deadlines,
flags or colony resources. Other hostile forms retain ordinary native placement.
The reviewed ground registrar pairs twenty native lower-picture variants with
twenty upper animations: four rescue quarters across the five size bands. Each
upper state has its own 32-frame, 0.1-speed membrane/tendril pulse. The native
animation clock supplies cosmetic movement; the existing captured rescue deadline
alone selects the quarter. Animation does not extend rescue time or add scheduler
work. Ground remains below machinery, while transparent tissue uses
`higher-object-above`; contact helpers use only the first grounded state.
The generated catalogue contains all four reviewed upper source sizes; the
one-tile band reuses the two-tile source at half scale and shift. Private staged
fixtures may supply fewer sizes or a shared four-frame static atlas; shipping
uses complete 32-frame bands. Both use the same registrar. Review and integration
preserve raw-to-atlas pixel equality and bind native evidence separately from
successful file generation. Authored PNG color metadata is retained during packing.
Small growth uses the animated node and four connected blight vein variants, with
native sprite glow retaining their silhouette against dark terrain. These are prototype
layers, not lamps, terrain edits or additional recurring overlay work.

The personal overlay owner admits at most two views per dispatcher tick, with at
most 32 threats and 512 game/chart objects per view. Selected or inspected threats
are described without containment research, including ordinary machinery. Explicit
Hazards and rescue is off by default. Bounded nearby samples prioritize selection,
rescue deadlines, contact, then organs; truncation produces a visible notice.
Only currently visible chunks on the player's surface and within 128 tiles qualify.
These reads never admit geology or disclose advanced colony/root reports.

Selection and GUI lifecycle events enqueue the existing scheduler; context is
resolved at admission instead of storing a stale target. First release/contact
notifies nearby connected players. No colony and no active overlay intent leaves
no recurring contextual work. Cleanup follows the original player lifecycle and
the next bounded view refresh after rescue, destruction or Bloom disablement.
Countdowns and symbols remain present with decorative effects disabled.
Inspected ordinary machinery receives a read-only relative hazard panel (both
assembler recipe anchors are covered), with a screen fallback for native types
without a dedicated anchor. It never takes `player.opened` or changes machinery.
Detailed world text uses game rendering only, avoiding clipped minimap labels;
the same bounded view admission owns inspection-panel refresh and cleanup.
Native context changes immediately remove old inspection panels before queued
recreation, so another machine of the same GUI kind cannot inherit its countdown.
Unselected cocoon/contact markers show compact time/stage labels; selection keeps
the full explanation. Inspection panels also expose any threat-truncation notice.
Without an inspection panel, the same notice uses a wrapping screen panel at
the lower left, clear of the quickbar and world countdowns. It belongs to the
existing `panels` collection, never assigns `player.opened`, and follows identical
context, force/surface, rescue and overlay-off cleanup. Do not duplicate it as
small world text across the threatened machinery. The standalone notice appears
only with no other GUI open; closing an unrelated menu restores it on the normal
bounded refresh. Its screen position uses physical pixels scaled from UI units.

<a id="operational-settings"></a>
## Applied growth and rescue settings

Each colony accrues its elapsed growth tokens under its previously applied rate
(legacy 1×), then adopts the current runtime-global growth multiplier (0.25–4×).
New colonies capture the current rate at creation. Work budgets, resource costs,
biomass thresholds, combat strength and token caps remain separate. No setting
change scans colonies or awards catch-up tokens.

New encasements capture `encased_at`, `rescue_duration` in ticks, and `deadline`.
Existing deadlines remain authoritative across settings, save/load and migration.
Legacy duration is 10,800 ticks; its presentation start is deadline minus that
duration. `rescue_stage` is a read-only quarter-duration projection. The module's
`balance_version` admits legacy records lazily, without rebuilding the colony.

<a id="rescue"></a>
## Encasement and rescue

After 30 seconds of uninterrupted contact, a cocoon captures the configured rescue
window (default 180 seconds, range 30–600).
The first scheduled observation without nearby living growth discards pre-cocoon
contact progress; renewed contact starts a fresh interval with no cleanup grace.
Supported machines retain their native identity, inventory, recipe, fluids and quality.
Only operation/mining flags owned by the cocoon may be restored. A registered machine
owner can keep operation suspended on rescue when
a current shutdown or trip supersedes the original flag snapshot. This hook never
enables an entity whose suspension was not owned by the Bloom. Consumption uses native
destruction and bounded category/footprint value, never the entire inventory as biomass.
Characters, moving vehicles, ghosts, hidden helpers, indestructible scenario entities and
protected authored sites are excluded. Disabling Bloom releases surviving equipment through
bounded cleanup before retiring owned hostile entities.
When native cloning copies an encased machine, the destination receives its pre-encasement
operation/mining flags; it never acquires the source cocoon or its rescue countdown.
If a target becomes ineligible while encased, the next bounded rescue visit restores owned
flags and retires its cocoon. Newly protected scenario entities cannot remain trapped forever.

<a id="terrain"></a>
## Terrain and scheduling

Blight uses overlays and growth entities, preserving tiles, hidden layers, foundations and water
collision. Ordinary geological scars remain subject to ecology protection. Explicit hostile
combat has its own owner. Per-colony time tokens control growth; dispatcher budget only controls
latency and cannot accelerate biology. At most 16 candidate growth cells are serviced per tick.
Environmental discovery and colony growth share that admission ceiling. Rescue deadlines and
disable cleanup retain their own bounded visits, independent of growth speed or work presets.
Siphons enumerate the entity's active local fluid storages; prototype ports and connected segment
volumes are not custody. Native cloning of an owned hostile prototype is rejected before an
unaccounted copy can enter combat. Local diagnostic queries use a bounded 32-tile search.
Frontier entries have unique cell keys, and new roots take ownership of adjacent connected
fronts so their purchased range can extend the colony. A mature colony awaiting a secondary-root
site suspends smaller organ placement until
the expanding front provides room, preventing its own organs from permanently blocking roots.
Root removal runs a bounded connectivity
walk, then a bounded occupied-cell and member sweep. Detached organs stop feeding; detached
mobiles stop and starve. Orphaned attacks cannot credit new biomass. Siphons have an eight-tile
heat-feeding reach; ordinary contact still requires four tiles. New mobile organisms prefer a
bounded set of actual hot industrial targets.
Native mobile commands go through each unit's `LuaCommandable` in the pinned 2.1.24 API.
Occupied-cell order is a dense live-membership array with swap removal, not an append-only
history. Reclamation and regrowth cannot exceed the live cap through stale traversal entries.
Removing occupied ground schedules a bounded connectivity check; disconnected stock also
starves after the last root dies even if the colony still holds heat. Expired contact records
release their destruction-registration mapping without altering flags they never acquired.
Containment research enables a colony report from a nearby installation or a selected hostile
organ. A bounded nearby-member query selects the colony; the report lists every remaining root
from its capped organ membership, with map actions and native validity checks. Only an open
report refreshes. It never changes colony resources, contact or growth admission.
The [geothermal GUI owner](../../../exotic-space-industries-remembrance/scripts/control/geothermal-gui.lua)
implements these colony reports under the geothermal subsystem's primary source contract.

<a id="sterilization"></a>
## Native sterilant delivery

The purge turret uses a dedicated native fluid stream. Its impact invokes the single-owner
`ei-geothermal-sterilize` script effect before native damage; it does not create lingering fire
or fire stickers. Owned targets are marked for inert loot and their cell rejects regrowth for
600 seconds. The manual reclamation tool uses the same sterile-cell owner. A separate
`ei-geothermal-sterilize-ground` direct action on every arriving particle treats the
entire footprint using the native impact position, surface and supplied event tick,
even after the original target has moved or died. Cosmetic landings add no gameplay
callbacks. Both effects have exclusive dispatcher owners.

The area trigger explicitly ignores physical collision-layer filtering. Cocoons
and blight have empty collision masks so they can share ground with machinery.
They still receive one hostile-only treatment and damage delivery inside the
configured radius. The protected machine retains its friendly force and health.

`lib/geothermal-config.lua` owns the radius (initial NeXus target 3.5 tiles), original
2.5-tile reference and 0.2 native fluid-cost baseline. Native area damage, ground
treatment, diagnostic guides and tooltip parameters use that owner. Sterilant cost
is baseline times squared radius ratio (initially 1.96), independent of artwork.
Per-target damage, filtering, range and cadence remain unchanged.

Only generated eligible land tiles with positive-area circle/square intersection
are admitted; partial boundary tiles round outward, exact tangencies add no area.
Water and protected sites are excluded. No terrain, hidden tile, foundation or
ecological ownership is changed. A discardable last-mask cache stores fractional
impact offsets; no chunk generation or entity scan occurs on impact. The terrain
owner's pure tri-state probe distinguishes protected, clear and unclassified
legacy Gaia ground. Unknown tiles coalesce in a module-owned pending map and
shared deadline queue with their original impact expiry. They block regrowth
while pending without modifying terrain. Bounded Bloom service admits at most
sixteen pending tiles and one cold chunk classification per dispatcher tick via
the existing terrain owner. Live protected-site/vat claims are rechecked before
commit; newly protected, expired, missing-surface or ungenerated tiles are
discarded. Service latency never adds protection time. This works with ecology
disabled and does not create another dispatcher. Surface deletion also retires
pending entries; existing sterile ledgers need no world rebuild.
Each ledger deadline is the latest covering impact tick plus 36,000. Repeated hits
update that value without heap churn. First admission queues a cleanup deadline;
an old popped deadline requeues a renewed tile. Cleanup remains bounded at the
existing environmental budget. Growth tests the authoritative timestamp, so an
expired tile is usable even while cleanup waits. Existing keys/deadlines retain
their schema; save/load needs no rebuild. Surface deletion retires owned entries.

## Verification

Every final body destination passes the protected-site and sterile-ground checks
with its supplied event tick. This includes nearby placement of an initial root,
secondary roots, organs, mobile organisms and cocoons. Rejected placement retains
the colony's resource balances. The protection fixture uses native placement and
controlled protection callbacks to cover moved destinations.

test-suite: mantle-bloom
test-case: mantle-bloom/candidate
test-case: mantle-bloom/reload
test-case: mantle-bloom/configuration

Save-backed cases preserve real cocoons, deadlines, original flags, inventory, quality,
recipe, local fluids and colony ledgers. They exercise native clone, force change, rescue,
new protection and deletion of a surface containing encased equipment. Their checkpoint
uses controlled contact timestamps; elapsed contact/rescue timing belongs to the candidate.

The private purge-only mode of `scripts/qc/geothermal/multiplayer.py` prepares two
finite-supply native cannons and a healed hostile target. Its independent circle
calculation checks actual impact deadlines, empty ground, queue membership and
overlapping renewal. Server and two peers compare reports through late join and
save/reload, with exact checkpoint-state comparison and recipient-bound active
foam captures. This mode requires its own fresh native receipt.

The single-front scenario prepares eight paid colony cells with 96 total biomass,
then supplies one ordinary cannon with 500 units. Native attacks must clear the
registered front; the fixture records clearance time, consumption, surviving
members and the root's actual killer. It waits for the final projectile tail,
checks rejected recolonization immediately and at the last protected tick, and
checks admission exactly 36,000 native ticks after the last covering impact.
Preparation uses controlled growth calls; the combat and protection interval use
ordinary native dispatch. The copied-state cleanup profiler is a separate timing
probe and cannot substitute for this elapsed-time scenario. These prepared
scenarios require fresh native execution for the final purge package.

Implementation is in progress. Candidate `8dd5cd28a0ad4f5fab719999ba5e7261` covers native rescue
timing/custody and sterilant firing, plus controlled native stage, cap, resource and root probes.
The fixture explicitly seeds its growth biomass; it does not claim natural long-term colony
balance, multiplayer, performance or rendered acceptance.
