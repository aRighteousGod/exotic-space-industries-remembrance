<a id="contract"></a>
# Startup, compatibility, diagnostics, and information interfaces

<a id="admin-repair"></a>
## Admin repair

Arrival repair normalizes pending players and rebuilds the arrival module's indexed cue deadlines without rerolling variants or replaying sound/messages. It discards queued legacy beam emissions. Informatron notification repair prunes only nonexistent force ownership, retaining delivered-page history. Admin registry diagnostics remain separate from mutating legacy status getters.

## Implementation sources

- [dollies.lua](../../../exotic-space-industries-remembrance/scripts/data-final-updates/dollies.lua)
- [echo-codex.lua](../../../exotic-space-industries-remembrance/lib/echo-codex.lua)
- [arrival-effects.lua](../../../exotic-space-industries-remembrance/lib/arrival-effects.lua)
- [arrival-effects-manifest.lua](../../../exotic-space-industries-remembrance/lib/arrival-effects-manifest.lua)
- [arrival-effects.lua prototypes](../../../exotic-space-industries-remembrance/prototypes/arrival-effects.lua)
- [compat.lua](../../../exotic-space-industries-remembrance/scripts/control/compat.lua)
- [air-scrubber-compat.lua](../../../exotic-space-industries-remembrance/scripts/control/air-scrubber-compat.lua)
- [debug.lua](../../../exotic-space-industries-remembrance/scripts/control/debug.lua)
- [informatron.lua](../../../exotic-space-industries-remembrance/scripts/control/informatron.lua)
- [informatron-messager.lua](../../../exotic-space-industries-remembrance/scripts/control/informatron-messager.lua)
- [milestone-preset.lua](../../../exotic-space-industries-remembrance/scripts/control/milestone-preset.lua)
- [construction-drone-compatibility.lua](../../../exotic-space-industries-remembrance/scripts/data-final-updates/construction-drone-compatibility.lua)

## Behavior and ownership

[Even Pickier Dollies compatibility](../../../exotic-space-industries-remembrance/scripts/data-final-updates/dollies.lua)
protects induction matrix parts, auric vats, gate senders, powered loaders and their internal helpers before a move.
On Factorio's successful same-surface teleport event each subsystem relocates its owned state. Dolly's
post-move event supplies old and new identities for transporter belts, which need loader adjacency refreshed
at both positions. Movement tests use the installed mod's input handler in a private player save.

The ungated Factory passage Informatron page lives under New mechanics beside
specialised pipes. It uses wrapped labels and a pure scalar/native-setting snapshot
only when opened, including when disabled or overridden by Squeak Through 2.
Defaults come from `factory-passage-config`; the detailed contract is in
[factory passage](factory-passage.md#informatron-guide). Rendering performs no world
scan, state initialization or queue admission. All eight locales cover navigation,
explanations and settings. The circuit budget defaults to one additional attempt
per tick, with a per-machine 60-tick background-only cooldown.

<a id="construction-drones"></a>
### Construction Drones drill upgrade compatibility

Construction Drones Forked 1.1.18 deliberately excludes the vanilla electric drill
from its construction-drone collision layer, while adding that layer to ESIR's
Advanced and Superior drills. The latter explicit masks also acquire ESIR's hover
layer. Factorio consequently rejects the vanilla → Advanced → Superior upgrade
chain. A hidden optional dependency orders the fork before ESIR. At the end of
ESIR final data, the two same-footprint tiers inherit the vanilla drill's complete
collision-mask policy, including an omitted mask and native fallback when present.
This preserves the fork's vanilla-drill pass-through policy throughout the chain.

Only these two masks change, and only when the fork is enabled. Collision boxes,
mining speed, energy, recipes, resources, next-upgrade identities, native graphics,
death effects, circuit connectors and existing entity state are unchanged. There
is no runtime work, setting, locale key or migration script. Verify native startup
with the fork, effective mask equality and actual fast replacement through both
tiers; the ordinary core configuration must retain its previous final data.

<a id="scrubber"></a>
Data-stage quality-variant patches require the companion's supported Quality
integration and actual generated prototypes. Runtime rebuild returns immediately
when these variants are absent, avoiding a no-Quality world scan. Ordinary scrubber
changes and operation remain active.

### Air Scrubber 0.2.9 quality repair

The published fork's build filter names a nonexistent entity, so ESIR normalizes
the unprefixed nonnormal furnace at its central build/clone boundary. A dedicated
replacement group allows native inventory transfer without destroying the source
first. The accepted shape is one input/output slot with no modules or fluid
storage; changed optional shapes fail closed. Explicit progress, energy, damage
and script/user flags are restored before the script-built notification. A
shared replacement family is required. The runtime `can_fast_replace` query
rejects these hidden identity variants even when actual native replacement
succeeds, so the repair verifies the actual transaction instead. A protected
source temporarily permits mining within the synchronous transaction; its
original flag is restored on the replacement or on the source after failure.
Energy transfers up to the quality variant's native buffer capacity; its authored
lower power usage and corresponding smaller buffer remain unchanged. A full base
buffer can therefore lose the excess charge during identity correction.
If creation leaves the source alive,
only the new unnotified candidate is removed and the populated source is kept. A
synchronous notification guard prevents duplicate ESIR handling. Configuration
changes repair already-placed unprefixed furnaces once; there is no tick scanner.
Quality-prefixed identities and normal quality are unchanged. Acceptance requires
populated replacement, every build/clone path, failure and save/reload fixtures.

Informatron presents [Pyric Radiance and Ballistic Divergence](combat-doctrines.md#contract)
using shared stage-neutral configurations; these pages own no combat effects.
`compat.warn_combat_overlap` prints independent optional-counterpart warnings
through the [combat overlap contract](combat-doctrines.md#overlap) on native
singleplayer initialization and multiplayer join. Other player-entry hooks do
not repeat those warnings; disabled integrated features produce no warning.

This group owns presentation/integration boundaries, not feature mechanics. `echo-codex.handle_global_settings` synchronizes runtime setting mirrors at initialization. Live EM option changes update only their scalar mirrors, without replaying announcements, arrival state or random choices. Informatron resolves converted settings through the runtime catalog while prototype-bound settings remain startup reads. Player entry queues the arrival ritual until a character exists. Informatron and Milestones expose stable remote interfaces; `informatron-messager` announces newly relevant pages. `compat` bridges optional mods and accepts Gaia-surface/beacon-overload overrides. `debug` exposes explicit diagnostic and repair commands.

```mermaid
flowchart TD
  J[Player creation, join, respawn, or SP init] --> Q[pending_arrivals keyed by player]
  T[Coordinator event.tick] --> F[flush_pending_arrivals]
  Q --> F
  F --> C{Valid player with character?}
  C -->|ready| A[youHaveArrived admits a distinct entry]
  C -->|not ready| Q
  C -->|stale player| X[Remove pending entry]
  A -->|master on| W[Choose an enabled ritual or classic lightning and schedule its cues]
  A --> M[Check optional recipe-icons reminder]
  R[Research or burst refresh] --> N[Per-force page deduplication]
  N --> I[Informatron announcement]
```

## Interfaces and invariants

<a id="hierophant-page"></a>
The Gaian Hierophant page (`gaian_hierophant`) is always available under New
logistics beside the Gaian saucer. Informatron owns its GUI lifecycle; ESIR builds
static wrapped sections and item cards only when opened. The page reads crown and
facade damage, range, arc, contact cadence, charge duration and Testament interval
from the shared ANISETRON/Lance configurations. Its selected visual preset comes
from the startup setting. Imports remain at control parsing time. All seven
locales supply menu/title keys, body text, crystal-charge labels and preset labels;
the page owns no weapon, movement, payment, notification or periodic work.

`storage.ei.pending_arrivals` deduplicates players. `flush_pending_arrivals` drops nonexistent players, waits for character readiness, then calls `youHaveArrived` with the flush callback's current tick. The pending entry stores no original enqueue timestamp. A distinct entry may deliver the recipe-icons reminder even when startup disables rituals. The GAIA line and shared announcement require a played ritual.

<a id="arrival-rituals"></a>
### Arrival rituals

`storage.ei.arrival_effects` owns one active record per player, a dedicated persisted
`LuaRandomGenerator`, and the shared scheduler's indexed deadline queue. The RNG is
created on the first admission with at least two eligible rituals. Each such entry
uses one uniform draw over enabled Map choices in manifest order and saves the original
index. A single choice is forced. An empty pool selects classic lightning (index zero).
Duplicate hooks, repair, and forced choices leave the selection stream untouched.
Live edits apply on the next admission; a running or loaded ritual keeps its choice.

Graphics 7 holds the moving Black Suture stripes. Graphics 8 holds its ground
stain, both other animations and all positional cues.
The startup master gates both packs' animation/sound prototypes and the cosmetic
classic beam. Switching it off removes owned handles and cue deadlines during repair.
Reminder-only entries deduplicate by character, surface and the shared admission window,
without scheduling work. The recipe-icons option keeps its existing audience and entry hooks.

Classic uses the same deadline queue. Three rings of sixteen actionless beams converge
on the admission position at ticks 0, 10 and 20; the blast, smoke and lightning burst
occur once. All ring beams end at tick 60 and the violet light lasts 300 ticks.
Every new presentation announces THE SYSTEM STIRS on entry and displays an outlined, shadowed,
localized warning at its own cue (Witness 168, Palimpsest and Suture 90, classic 20).
It uses only the remaining portion of its 120-tick lifetime during repair. Records from
before the timed warning keep their original presentation without a second warning.
Black Suture adds a small night light at its high caption for that same interval.

The Witness Engine runs for 336 ticks, the Palimpsest for 288 and Black Suture
for 480. Black Suture centers its opening stitch on the engineer and preserves
the blood and wound occlusion in one rendered layer. The selected master owns
the end deadline, light changes and duplicate
admission window. Active saves with a shorter previous master rebuild their
handles from the original admission tick. Every authored frame is 1/60 second.
Native playback advances one frame
per simulation tick. A trimmed layer's first tick is `started + offset`; its
animation offset is `(-first_tick - 1) % layer.frames`: native rendering follows
the callback tick by one, and ignores negative offsets despite returning them
through the property getter. A nonnegative modulo cancels the global render clock.
Restoration uses the same original first tick. The remaining
TTL ends at the layer's original last tick, so a repaired animation cannot loop or
extend the arrival. Atlas stripes retain row-major ordering and exact frame counts.
Individual native animation prototypes support at most 255 frames. Longer layers
use adjacent temporal segments with independent absolute start offsets; segment
changes preserve the selected master without duplicating or skipping a pose.

The effect targets the copied admission position, never the moving character.
Ground, rear, foreground and luminous animation objects plus one local light are
owned by the record. All four animation layers draw over buildings and characters,
in that order from ground to glow. Layer boundaries, the master endpoint and
light changes set the next deadline. The light changes at 36, 90, 168 and 228
ticks for Ash and Vein. Moth carries its held gaze through the last light change
at tick 276. A positional sound starts once at admission and lasts 5.6 seconds
for Moth or 4.8 seconds for Ash and Vein. Repair preserves the original clock.

An overlapping hook for the same valid character while its arrival is active is
ignored. Records retain the character's native unit number: the load transition can
invalidate a stored `LuaEntity` reference while the player's live character keeps
that unit number. Validation refreshes the reference only for the same native unit
on the same surface, preserving its selection, start tick and RNG state. A genuinely
new character has a different unit number and replaces obsolete state. Invalid characters/players,
surface changes and completion destroy owned render objects and remove the indexed
deadline. Native TTL also bounds orphaned visuals. Surface/death/removal handlers
perform immediate cleanup; cue service provides a bounded fallback for script-driven
entity invalidation. Queued legacy waves are discarded at upgrade repair and at
first admission when creating the new owner, covering same-version development
installs that did not receive a configuration-change event; already
created ephemeral legacy entities expire naturally.

`storage.ei.informatron_messager.notified_by_force` stores announced pages by force index. Both `on_research_finished` and `on_scripted_research_burst` use the same deduplication path; the burst path inspects completed technologies instead of inventing one representative research event.

Remote names are `exotic-industries-informatron`, `exotic-industries-milestones`, and `exotic-industries`. The latter adds/clears `storage.gaia_surfaces` and modifies `storage.ei.beacon_overload.compat` exclusions/weights, then requests the owning beacon runtime to refresh. It does not directly own beacon topology. Optional startup integrations check mod/interface availability before calling K2 or DiscoScience. `compat.nth_tick` is an empty legacy function, not an active scheduler registration.

Diagnostic entrypoints include `ei_runtime_status`, `ei_orbital_scanner_probe`, `refresh_beacon_overload`, `rescan_orbital_logistics`, and `reforge_gaia`. Commands differ in authorization and side effects; do not assume every status-looking helper is pure or every command is read-only. Informatron pages should describe the owning config/runtime contract rather than create another set of gameplay constants.

<a id="tick-flow"></a>
## Tick flow

Arrival admission and cue service use the coordinator's event tick. Pending readiness is checked by the coordinator's arrival flush; the cue gate peeks the shared deadline queue in constant time. Keep both event-supplied tick paths intact. Explicit command/remote diagnostics may have no gameplay event tick and use existing observational APIs; this does not justify replacing available callback ticks elsewhere.

<a id="lifecycle"></a>
## Lifecycle and cleanup

Settings synchronization occurs through init/configuration orchestration. Player-created/joined/cutscene/respawn hooks and singleplayer init enqueue work. No arrival gameplay moves into `on_load`. Invalid pending players are removed. A loaded active ritual continues its saved selection and original timing; the overlapping singleplayer-init hook is deduplicated. A newly accepted load/join always receives the complete sequence. Surface and character validity are checked before native presentation calls.

Remote callbacks and command registration remain available after script reload through module loading, while persistent counters/queues live in storage. Newly added optional integration must preserve an absent-mod path. Page notification flags intentionally survive reload to avoid repeated announcements.

<a id="verification"></a>
## Verification and limits

Use the [GUI lifecycle fixture](../../../scripts/qc/control-ups/gui-lifecycle.lua) and [control lifecycle driver](../../../scripts/invoke-control-lifecycle-qc.ps1) for entry/GUI transitions, and the [scripted research helper](../../skills/esir-dev/references/scripted-research-qc-helper.md) for notification fan-out. Inspect the real command callback before invoking it; Gaia reforge is destructive gameplay behavior.

Cover new-save entry, characterless player waiting, reconnect, SP reload, stale player removal, disabled optional dependencies, force page deduplication, compatibility override refresh, and arrival cleanup during surface changes. The current source review is not a fresh visual or multiplayer validation, and the cited fixtures do not prove every optional integration.

Arrival-specific coverage: `test-suite: arrival-effects`,
`test-case: arrival-effects/candidate`, `test-case: arrival-effects/reload`, and
`test-case: arrival-effects/configuration`. The diagnostic timing-atlas profile
uses identifiable fixture frames and cannot certify shipping media. Sixteen
synthetic actors exercise the actual presentation owner with real native
characters/render handles; this is not sixteen connected network clients.
The choices profile covers all eight Map combinations and the startup-off transition.
Run `python -B scripts/qc/arrival-effects/review_settings.py` for real-player entry
and warning screenshots of all four choices by day and night at gameplay zoom.
Source/capture verification, native lifecycle checks, rendered artwork/audio review
and multiplayer/performance receipts remain distinct evidence obligations.
