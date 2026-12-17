<a id="contract"></a>
# Fluid safety, flammable death, and staged rupture effects

<a id="admin-repair"></a>
## Admin repair

The rupture scheduler's `repair_runtime_state` recomputes active/pending/due metadata over existing jobs and ring buckets. It does not replay or discard paid rings; the ordinary fluid-safety rescan remains a distinct owner action.

## Implementation sources

- [fluid-safety.lua](../../../exotic-space-industries-remembrance/scripts/control/fluid-safety.lua)
- [flammable-fluids.lua](../../../exotic-space-industries-remembrance/scripts/control/flammable-fluids.lua)
- [fluid-rupture-effects.lua](../../../exotic-space-industries-remembrance/scripts/control/fluid-rupture-effects.lua)
- [flammable-rupture-scheduler.lua](../../../exotic-space-industries-remembrance/scripts/control/flammable-rupture-scheduler.lua)
- [fluid-safety-config.lua](../../../exotic-space-industries-remembrance/lib/fluid-safety-config.lua)
- [flammable-fluids.lua (prototypes)](../../../exotic-space-industries-remembrance/scripts/data-updates/flammable-fluids.lua)

## Ownership and behavior

Fluid safety and flammable death share one effect pipeline. Fluid safety classifies tracked carriers and their segments, detects incompatible fluid, and chooses breach/vent behavior. Flammable death analyzes dying entities' fluidboxes, excludes pumps and configured ignored names, applies a damage-type probability gate, and builds an energy/family rupture specification. `fluid-rupture-effects` converts producer specifications into contextual ground/platform jobs. Its admin adapter also accepts a real surface and position without a source entity, recording only `storage.ei.flammable_ruptures.admin_effect_job_id` in the scheduler-owned state.

`storage.ei.fluid_runtime` owns entity entries, segment membership, the urgent and dirty queues, and round-robin scan state; `storage.ei.fluid_entity` is compatibility inventory. `storage.ei.flammable_ruptures` owns staged jobs, ring buckets, cached pending counts, and next-ring admission. The ignore-list config is shared by settings and runtime and maintains only a reloadable local cache.

```mermaid
flowchart LR
  Topology[Build or removal] --> Audit[Urgent / dirty / background fluid audit]
  Death[Entity death and damage gate] --> Analyze[Fluid energy and family analysis]
  Audit --> Spec[Contextual rupture or vent specification]
  Analyze --> Spec
  Spec --> Effects[Effects builder]
  Effects --> First[Immediate first ring]
  First --> Buckets[Persisted later rings and child jobs]
  Buckets --> Service[Due-ring service in control.lua]
  Service --> World[Damage, fires, smoke, platform tiles]
```

<a id="tick-flow"></a>
## Tick flow and budgets

The rotating dispatcher's step 2 supplies its event and entity budget to `service_fluid_runtime`. A single-slot budget uses weighted urgent/urgent/dirty/urgent/scan rotation; larger budgets reserve urgent, dirty, and background opportunities before continuing the rotation. Segment member actions cap at 32. Aftermath cooldowns and notifications use the supplied service tick.

The entity effects builder forwards the tick to `begin_rupture`, which executes the first ring immediately and queues later work. Normal ring progression schedules the next ring at current service tick +1; fidelity modes may aggressively drain remaining rings. Due admission uses cached next due/counts, then consumes all overdue buckets.

Explicit admin ruptures accept only 20/100/500 MJ and generated terrain. One admin job may be active at a time. Admission queries at most 513 nearby entities and refuses above 512 before world mutation. It preserves configured lean fidelity and otherwise uses the standard ceiling. Native damage and fires use the neutral force, with no fabricated carrier, pipe-network expansion, child jobs, or invented fluid pollution. All rings enter the existing scheduler beginning at the supplied tick +1; ordinary entity ruptures retain their immediate first ring.

Observed tick debt: fluid service currently replaces a normalized tick <=0 with `game.tick`, and `queue_rupture` clamps due time through `now_tick()` even when the caller supplies a deadline. These are existing contracts to evaluate with tick-zero/boundary tests, not behavior changed by this reference.

<a id="pollution-attribution"></a>
## Pollution attribution

Entity rupture admission emits its existing pollution budget immediately, before
the first ring, with `ei-fluid-rupture-pollution` as the statistics identity. This
hidden, never-instantiated prototype uses the existing fluid-rupture alert artwork
and the localized name **Fluid ruptures**. It covers flammable deaths and the
thermal/lava fluid-safety breaches already using the shared effect builder.

The attribution does not change the fuel-based amount, ignition gate, timing or
surface policy: any surface with a pollutant remains eligible, including spores.
Ground fires retain their separate native emissions; platform fires retain zero
emissions. Visual rings, underground follow-through and admin demonstration jobs
do not add another scripted charge. A separately ignited entity death still owns
its own budget. Attribution begins with future emissions; old unattributed totals
cannot be reconstructed. No new runtime state or migration is required.

Focused native coverage: test-suite: fluid-rupture-pollution;
test-case: fluid-rupture-pollution/candidate and
test-case: fluid-rupture-pollution/reload. The fixture separates immediate physical
pollution from next-tick statistics, tests pollutant/empty surfaces and all four
fidelity modes, and checks that paid emissions are not replayed after reload.
This does not qualify the historical general rupture helper or whole-factory UPS.

<a id="lifecycle"></a>
## Lifecycle and invariants

Registration changes repair segment membership and enqueue work. Configuration changes reset the ignore cache and rebuild only when mods/startup settings changed; discovery scans occur there, not as each tick's registration mechanism. Persisted queue version 2 normalizes older queue representations. Queued entities are revalidated during service; effect jobs carry enough surface/position context to survive source removal. Job counts and next-due metadata must remain consistent when rings finish or fail.

Live ignore-list edits use the [runtime option transaction](runtime-options.md#contract).
The fluid owner remembers the normalized name set and coalesces edits into one
`ignore_reconcile` job. A budgeted removal pass precedes ordinary audits; newly
eligible names are discovered through at most one filtered generated-chunk query per
service, then registered through the bounded entity queue. Unrelated fluid queues,
segments and history survive. New registrations immediately respect the latest
ignore list. New rupture jobs read current fidelity; admitted jobs retain their
captured profile and paid rings.

The persisted native chunk iterator resumes discovery across reloads. Empty chunks,
surface/iterator transitions and candidate admissions all spend budget. Dense-index
removals rewind an active scan when a tail entry moves behind its cursor. Diagnostics
report ignore-removal/discovery as pending work instead of reporting idle.

A cached segment representative must still report the audited segment's live ID before its contents are read. A pipe-network split or merge can precede bounded membership repair; the old representative must never lend its new network's fluid classification to the old network. Cryogenic phase shifts drain only the original liquid and require positive actual removal before conversion, vent effects, floating text or alert admission. Converted-gas draining remains available for destructive data-line processing after a legitimate same-audit phase shift.

<a id="verification"></a>
## Verification and maintenance

For positional admin effects, test invalid/ungenerated targets, every family and energy, neutral attribution, the pre-mutation target limit, lean/standard ceilings, admission while active, and reload before the first queued ring. Mocked control-flow checks do not establish engine effect appearance. Reuse `esir-dev/references/fluid-rupture-qc-helper.md` for family/carrier/platform scenarios and `scripts/qc/event-tick` for fluid warning timing. Test sustained urgent churn with budget 1, dirty/background fairness, ignored names, empty/dead entities, overdue rings, and reload midway through a rupture. Operation budgets do not prove a whole-factory UPS result.

## Alert delivery

The fluid classifier and existing notification throttle stay feature-owned. Six catalogue IDs (phase-shift, data, cryo, thermal, chemical and rupture) capture sources before destruction through the [shared handler](runtime-alerts.md#contract), which owns force-filtered 60-second incidents and separate personal toggles under the retained fluid category switch.

`scripts/qc/fluid-safety/runtime.lua` covers stale representatives over empty, water, oil and ordinary gas networks, stale phase-shift contexts, and genuine nitrogen/oxygen conversion. Native fixture evidence is separate from mocked boundary coverage.
