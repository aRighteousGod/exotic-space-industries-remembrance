<a id="contract"></a>
# Runtime orchestration and registry ownership

## Implementation sources

- [control.lua](../../../exotic-space-industries-remembrance/control.lua)
- [global.lua](../../../exotic-space-industries-remembrance/scripts/control/global.lua)
- [register-util.lua](../../../exotic-space-industries-remembrance/scripts/control/register-util.lua)

## Behavior and boundaries

The [runtime options owner](runtime-options.md#transactions) intercepts its explicit
global setting allowlist. Native synchronous writes accumulate while an Options
transaction is active; one grouped callback refreshes each affected owner after
readback and receipts. Scheduler globals refresh first, administration availability
last. Other settings retain their existing dispatch. One-time legacy import runs
before configuration initialization; ordinary owner refresh follows it at the end.

Terrain evolution is a due-guarded global service outside the unchanged sixteen
slots. Exact resource/death/tile/chunk/surface/settings events feed bounded
admission and ownership invalidation. Calendar service is subordinate to this
owner; Fulgora's independent controller is never wrapped or replaced.
The ecology drill registry receives build, revive, clone, committed removal,
registered destruction and raised teleport events through this dispatcher.
Personal alert settings route separately from the runtime-global terrain schema.
The native-alert and open-viewer presentation services have independent cheap
due guards here; neither registers another tick dispatcher. The Ecology screen
follows player surface/controller events, including remote viewing. Finite
ecology work reports through the shared rebuild registry rather than scheduling
through the presentation monitor.

`control.lua` owns Factorio event registrations and dispatch order. Feature modules own gameplay state and local service decisions. `ei_global.init` seeds `storage.ei`; `ei_global.check_init` fills missing or older structures without replacing valid feature state. `register-util` supplies fluid registration, collector registration, update counts, and legacy master/slave bookkeeping; it is not an independent scheduler.

[Factory passage](factory-passage.md#contract) receives final build/clone bodies,
committed removals, destruction registrations, rotation, flip, settings pastes,
raised teleports and surface events here. Helper clones are removed before the
spider transaction guard. Its bounded queue service follows `::skip::`, so dormant
sixteen-slot scheduling does not suppress pending character-safe joint activation.
Every configuration change, including startup-only changes, cleans and rebuilds
the passage subsystem with the shared configuration tick; ordinary load preserves it.

Required research, Auric player/surface/session, and matter GUI exports are called directly. Their capability probes are removed while event availability, placement relevance, session cleanup, receiver order and payloads remain intact. Heterogeneous diagnostic status probing stays optional. [Runtime development standards](../../skills/esir-dev/references/runtime-development-standards.md) describe the existing event/entity/budget/clock families rather than a universal adapter. Heartbeat observation stamps receive the same supplied tick; the heartbeat remains inactive unless explicitly registered.

`on_built_entity`, `on_cloned_entity`, `on_destroyed_entity`, tile handlers, filtered script effects, research handlers, and GUI handlers forward into the appropriate systems. GUI routing uses valid elements/entities and stable parent tags. Registration filters and handler order are part of the contract: adding one receiver must not displace another owner of the same event.

Radar, water-turret, and spider GUI opens use entity ownership or an existing player session, so unrelated opens still cancel queued radar screens and clear stale relative panels. Widget changes use exclusive parent-tag branches. Close routing retains session cleanup for water/spiders and screen-element identity for radar. Entity wrappers validate before feature fan-out; clone helper cleanup runs before the spider transaction guard and revalidates the destination before shared clone setup. Force, research, blueprint and object-destruction callbacks remain shared fan-out.

```mermaid
flowchart TD
  E[Factorio lifecycle and entity events] --> C[control.lua dispatcher]
  C --> G[Global schema and migration repair]
  C --> F[Feature event handlers]
  T[on_tick event] --> U[updater]
  U --> P[Pending arrivals and scripted research]
  U --> S[One of sixteen scheduled slots]
  U --> D[Due-guarded mandatory services]
  S --> F
  D --> F
  F --> M[Module-owned storage and helper entities]
```

<a id="build-lifetime"></a>
## Build entity lifetime

The build wrapper retains the original event and supplied tick. Build and clone
dispatch route only the base `atan-air-scrubber` through `repair_quality_variant`
and validate its result after synchronous external notification. Build then observes
terrain/admin placement activity and runs radar, flamethrower, water and ANISETRON cleanup in
that order. It reacquires the event entity before the Spidertron transaction guard;
internal replacements must not bypass copied-helper cleanup or early observation.

Combustion turbine, induction matrix, Gaia, crystal accumulator, steam train and
Tesla then run once in that order. Their build receivers return a valid unchanged
or replacement entity, or nil when the placement was consumed. Each result replaces
`event.entity`; nil terminates dispatch without an old-handle fallback. These owners
maintain their own state during normalization. General Spidertron/fluid and feature
registration uses the final handle and retains the remaining receivers' order.
The empty alien build receiver is not dispatched. Steam-pump priming retains its
existing slot, temperature, quality calculation and amount clamp.

Independent module APIs still validate uncertain inputs. The dispatcher reuses a
handle inside uninterrupted scopes; checks across destruction, replacement,
external notification, storage or delayed work remain necessary.

Clone dispatch remains separate: matrix-proxy interception and early helper cleanup
precede its transaction guard. Its clone-safe normalizers retain their relative
order (turbine, matrix, crystal, Tesla, steam), with no Gaia rejection/construction
path. Each handoff synchronizes the original destination and the adapter's
entity/created_entity/destination aliases before general receivers and the original
settings-paste tail. Source and other clone metadata stay intact.

See [build-dispatch QC](../../../scripts/qc/build-dispatch/README.md) for acceptance
and source fingerprints. Receiver/helper call counts establish reduced admitted
work, not a whole-factory UPS improvement.

<a id="tick-flow"></a>
## Tick flow and scheduler contract

`updater(event)` chooses `(event.tick % ei_update_functions_length) + 1`, currently sixteen slots. `ei_ticksPerFullUpdate` affects the budget divisor; it does not replace this sixteen-tick slot rotation. Budgeted branches use the pending workload, `ceil(work/divisor)`, and `ei_maxEntityUpdates`; several recheck workload after each item and jump to `skip` when the lane is exhausted. The `skip` label still runs the mandatory tier.

| Slot | Owner |
|---|---|
| 1 | Global sanity, fumarole schema, due Nauvis grace/campfires/Gaia reforge |
| 2–4 | Fluid safety, neutron collectors, matter stabilizers |
| 5–7 | Orbital combinators, fuelers, gates |
| 8–10 | EM trains, EM chargers, orbital logistics |
| 11–13 | Railgun cooling, crystal surface resonance, Singularity Lance |
| 14–16 | Fusion telemetry/control, Emerald Apocalypse, flamethrower fuel replacement |

Radar, radar GUI, and water-turret service run in the mandatory tier after the scheduled lane, each guarded by its module work predicate. Water turret admits due buckets, queued work and pending rebuild reporting, including empty-registry completion. Arrivals and due scripted research flush before the selected lane. Lance and Emerald carry per-tick flags so their scheduled and mandatory paths do not double-service the same work. Emerald hot presentation remains a separate path. The periodic telemetry heartbeat is currently commented out, not an active 600-tick registration.

The optional admin coordinator and shared camera helper are also guarded by
their work predicates in this dispatcher. The admin owner combines bounded world,
inspection, player-restoration, attribution and visible countdown/progress work;
it does not register a parallel tick callback. Camera routing is independent of
the admin switch for future callers. Display-size/scale, selection/cursor,
planet/chunk, player/permission, and area-order events reach their owners here.
A rejected restricted entity-GUI open returns before companion GUI fan-out, and
rejected upgrade events return before radar receives the original rejected order.

Use the original callback tick through downstream work. Water/radar rebuilds share one `game.tick` snapshot at each init/configuration boundary. Other init/configuration callers are not uniform: some still use `event and event.tick or 0`. These are existing boundary call sites, not evidence that every lifecycle callback supplies a tick; this model does not claim they have been repaired.

<a id="lifecycle"></a>
## Lifecycle and cross-system state

New-save initialization creates shared storage before feature rebuilds, then synchronizes compatibility, victory, settings, and arrival work. Configuration changes repair global storage and clear the pending scripted-research burst state, invalidate derived due minima, and perform both unconditional and mod-change-gated feature rebuilds. Preserve those distinctions: migration-only loads still rebuild systems with unconditional repair. Railgun cooling uses its state-preserving repair entry point in the mod-change pass, retaining coolant helpers, debt and deadlines instead of discarding populated runtime state.

`on_load` invokes the terrain owner's local self-write reset and deferred-adoption flag, and the Tesla module's local-load hook. Terrain adoption resumes at an ordinary service boundary; no persistent migration work occurs during `on_load`. Arrival gameplay resumes from player entry/controller events and `on_singleplayer_init`, not from load-time world mutation.

[ANISETRON](anisetron.md#weapon) receives its paid crystal-charge effect through
the exclusive script-effect map. Its guarded `updater(event)` is the last mandatory
service inside the central updater, after Hemocrystal walls and beyond `skip`.
This preserves the former outer callback tail order. Its read-only work predicate
admits paid owners, due mobility checks, movement visuals/repair, Wound marks and
due committed effects; permanent memories alone remain idle. The Lance retains
its guarded step-13 call and every-tick fallback with the once-per-tick flag; both
call `updater(event)` without an unused limit calculation. Exact build, clone and
committed removal hooks maintain the separate
visual registry; initialization and configuration changes rebuild derived
decoration while preserving serialized paid FIFOs and deadlines. No parallel
dispatcher owns either service.
ANISETRON's exact hidden voice cleanup runs in early build/clone routing, before
the Spidertron internal-transaction guard; a destroyed copied helper stops further
fan-out, while ordinary vehicle registration remains idempotent.
The existing raised-teleport route resets ANISETRON movement samples and handles
without replacing its paid burst state.

Optional [combat overlap warnings](combat-doctrines.md#overlap) share this dispatcher.
Only multiplayer join and connected-player singleplayer init call the compatibility
warning receiver; creation, respawn and cutscene events keep their existing routes.

`storage.ei.scripted_research_burst` owns `pending_by_force`, `due_buckets`, and `next_due_tick`. `queue_scripted_research_burst` coalesces scripted completions per force until after the latest source tick. Old bucket entries may remain, so flushing deduplicates force IDs and validates the live pending entry. Normal research flushes that force's pending burst first. Burst consumers refresh force-derived state; they must not assume one representative technology describes the whole batch.

The native research reload case requires zero live pending forces and a zero next
due tick after its controlled immediate-flush probes. It also compares the saved
cancelled bucket/item counts across ordinary load. Those probes can leave cancelled
entries in the delayed buckets, and the idle dispatcher preserves them until a
later admitted burst drains the buckets.

ANISETRON's Lance inheritance joins the existing normal/reversed research,
coalesced scripted-research, force reset/merge, diplomacy, object destruction and
surface cleanup routes. It owns cathedral memory and committed pulses separately
from the Lance turret. Capability refreshes preserve paid snapshots and deadlines;
configuration rebuilds replace derived cues without replacing paid queues.

Shared registries are paired: fluid insertion/removal adjusts membership and counts; master/slave setup and teardown maintain both directions and destroy owned helpers where requested. Serialized LuaEntity references need renewed validity checks at consumption. Do not revive dormant beacon scaffolding simply because generic registry support exists.

<a id="verification"></a>
## Verification and limits

test-suite: build-dispatch
test-suite: scheduler-event-tick
test-case: build-dispatch/candidate
test-case: build-dispatch/reload

The current native lane exercises build ownership/consumption, invalidation, metadata preservation and ordinary reload. Injected event probes and controlled failure boundaries remain labelled separately from native events. Historical verification below retains its original source and engine identity.

Use the checked-in [control lifecycle driver](../../../scripts/invoke-control-lifecycle-qc.ps1) and [queue-save fixture](../../../scripts/qc/control-ups/queue-save.lua) for queue continuation across save/load and configuration repair; the [GUI lifecycle fixture](../../../scripts/qc/control-ups/gui-lifecycle.lua) covers routed GUI transitions. The [scripted research helper](../../skills/esir-dev/references/scripted-research-qc-helper.md) exercises burst fan-out separately from normal research.

Acceptance must preserve slot order, derived budgets, actual service ticks, no-work guards, ordinary research, scripted floods, GUI closure, entity removal, and save/load continuation. These are available verification surfaces, not a claim of a fresh engine or multiplayer pass for this documentation rollout.

<a id="rebuild-reporting"></a>
## Rebuild activity reporting

`control.lua` loads `rebuild-monitor` independently of admin enablement. A cheap pure predicate admits transition/due work before the existing owner services. Presentation shares a scalar snapshot and serves at most eight viewers per tick, refreshing captions no more than once per 60 ticks. GUI clicks, player entry/exit/removal, configuration, resolution and scale events forward through this sole dispatcher. Feature modules add no event registrations or load-time storage mutations.
