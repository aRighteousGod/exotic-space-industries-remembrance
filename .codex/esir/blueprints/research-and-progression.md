<a id="contract"></a>
# Research scaling, progression migrations, and victory

The curve-form selector is a [runtime map option](runtime-options.md#contract).
Changing it rebuilds the completed-research snapshot from native researched flags
and updates the multiplier immediately, without assigning research progress or
draining/resetting the shared scripted-research burst queue.

<a id="admin-repair"></a>
## Admin repair

Victory `repair_runtime_state` restores optional victory integration callbacks without clearing completion flags or accumulated statistics. Intentional `victory_reset` remains a separate explicit gameplay action.

## Implementation sources

- [tech-scaling.lua](../../../exotic-space-industries-remembrance/scripts/control/tech-scaling.lua)
- [tech-weighting.lua](../../../exotic-space-industries-remembrance/lib/tech-weighting.lua)
- [tech-scaling-common.lua](../../../exotic-space-industries-remembrance/lib/tech-scaling-common.lua)
- [tech-scaling-shared.lua](../../../exotic-space-industries-remembrance/lib/tech-scaling-shared.lua)
- [victory-disabler.lua](../../../exotic-space-industries-remembrance/scripts/control/victory-disabler.lua)
- [1.3.35.lua](../../../exotic-space-industries-remembrance/migrations/1.3.35.lua)
- [1.3.36.lua](../../../exotic-space-industries-remembrance/migrations/1.3.36.lua)
- [techs.lua](../../../exotic-space-industries-remembrance/scripts/data-updates/vanilla-updates/techs.lua)
- [tech-structure.lua](../../../exotic-space-industries-remembrance/scripts/data-updates/tech-structure.lua)
- [vulcanus.lua](../../../exotic-space-industries-remembrance/scripts/data-updates/vanilla-updates/planets/vulcanus.lua)
- [aquilo.lua](../../../exotic-space-industries-remembrance/scripts/data-updates/vanilla-updates/planets/aquilo.lua)

## Behavior and ownership

<a id="water-freezing"></a>
### Water freezing

`aquilo.lua` declares `ei-water-freezing` research after `cryogenic-plant` and
`cryogenic-science-pack`. It unlocks only `ei-water-freezing` and
`ei-water-freezing-nitrogen`, both in `cryogenics`. Its independent science list
copies `computer-age-space` and adds cryogenic science; the nominal 100 units at
30 seconds retain ordinary final-cost and prerequisite-science normalization.
There is no age attribute or mandatory age-dummy dependency.

Both recipes freeze 20 water into one ice. Recipe durations of 7.5 and 1.5 seconds
give five and one seconds in the normal, unmodified speed-1.5 plant. Assisted
freezing additionally consumes 25 liquid nitrogen and returns 62.5 nitrogen gas.
This matches the existing fluoroketone cooling alternatives: 50 liquid nitrogen
returning 125 gas, or two ice, cool the same ten fluoroketone. The returned gas
must have output capacity; ordinary engine fluid/output blocking applies.

Freezing disallows productivity, quality generation, automatic recycling and
decomposition. Existing melting productivity remains intentional, so a complete
freeze/melt cycle can gain water from melting bonuses. Neither freezing recipe
adds surface or water-temperature restrictions. Existing saves discover a new,
unresearched technology; no runtime state, migration or automatic grant is added.

Verification covers final recipe/research fields, all research-bootstrap profiles,
native quantities, baseline crafting times, blocked gas output, unlocks and reload.
Icon readability and locale coverage are separate from native functional evidence.
Registered coverage: test-suite: water-freezing; test-suite: research-bootstrap.

<a id="science-template-ownership"></a>
### Science ingredient ownership

`ei_data.science` entries are shared age templates. Technology-specific additions
must operate on a deep copy, including nested ingredient rows. The Vulcanus
patch creates an independent Computer Age list for `ei-acid-neutralisation-t2`
before appending its intended Metallurgic science requirement. That addition must
not change the Computer Age template used by other technologies or by the
`ei-no-triggers` conversion. Both triggered and science-cost research modes must
retain reachable science unlocks; flattened-tree mode uses the same clean lists.

Verify templates before/after data-updates and final fixes, check science-unlock
ancestor costs, and compare all technology ingredients against the reproduced
failure. Native save/reload must preserve already researched technologies and
unrelated research state. This data-only correction introduces no recurring
runtime work or research receiver.

The [1.4.1 regression receipt](../handoffs/factorio-2.1/RESEARCH_SCIENCE_COST_REGRESSION.md)
records the reproduced shared-table mutation, exact cost-only delta, all four
trigger/flatten selections and native lab/save/reload results. Flattening with
native triggers retains its existing unit-based unlock lookup; the acid
technology's science cost is preserved even where that lookup omits a direct
trigger-technology prerequisite edge.

The [1.4.0 migration](../../../exotic-space-industries-remembrance/migrations/1.4.0.lua)
is owned by the [Gaia migration model](gaia-and-alien-systems.md#lifecycle) and also
preserves researched recycling and native discovery travel unlocks described here.

`tech-scaling` computes a shared research-price multiplier from weighted completed technology and configured curves. `storage.ei.tech_scaling` owns static metadata, total/age weights, the selected-force researched snapshot, cached settings, and the last applied multiplier. `tech-weighting` excludes unsuitable technologies and supplies thematic weights; the two scaling libraries share price normalization and curve math with other stages.

The implementation deliberately selects `game.forces.player` or the first force. Its snapshot and application are not a general per-force economy. Preserve that limitation rather than silently treating the force argument of a burst receiver as independent multi-force support.

```mermaid
flowchart TD
  P[Runtime technology prototypes and settings] --> C[rebuild_runtime_cache]
  C --> S[Weighted researched snapshot]
  N[Normal research event] --> D[apply_research_delta]
  D --> S
  B[Coalesced scripted burst] --> R[Rebuild selected-force snapshot]
  R --> S
  S --> M[update_multiplier]
  M --> A[Apply changed global price multiplier]
  V[Gameplay progress counters] --> T[storage.ei.stats]
  T --> BVS[Optional Better Victory Screen interface]
```

## Invariants and interfaces

`init` rebuilds settings/prototype metadata and applies the multiplier. `on_research_finished` filters to the selected force, applies a previously unapplied relevant delta, and falls back to rebuilding the researched snapshot or full cache when necessary. Ignored/repeated completions do not increment totals again. `on_scripted_research_burst` refreshes once from the selected force's actual researched state. Age-ramp and the other configured curves use the same cached totals and normalized base-price assumptions; keep runtime/data consumers aligned when changing shared math.

`victory_disabler.init` disables native victory through available remote interfaces. `count_value` and `return_value` maintain `storage.ei.stats`; `add_interface` optionally exposes `exotic-industries-bvs` and currently reports the statistics under the player-force key. This module exposes bookkeeping, not a new victory detector.

<a id="tick-flow"></a>
## Tick flow

The scaling calculation does not need its own clock or periodic service. Normal research and scripted bursts reach it through the coordinator. Burst due ticks, ordering, and per-force coalescing belong to that coordinator; do not add a second delay queue here. If new time-sensitive research effects are added, pass the coordinator's current tick into the receiver.

<a id="lifecycle"></a>
## Lifecycle and migration contract

Init/configuration refresh the scaling caches; `refresh_tech_scaling` is the explicit repair command. Native and scripted research paths must both maintain derived state.

Migration `1.3.35.lua` moves the old repeatable electric-weapons tier-four progression into a finite tier-four gate plus repeatable tier five. It preserves completed levels, active/saved progress, and queued research where the API permits. Migration `1.3.36.lua` grants the replacement pump technologies/recipes from prior progress and rotates existing steam assemblers and ghosts to preserve world-space fluid hookups after the port change. These are upgrade-only repair actions, not recurring runtime work; do not replay their world mutations from periodic sanity checks.

<a id="verification"></a>
## Verification and limits

The broad final-data gate checks the current shooting-speed tier 6 and Space Age
mining-productivity tier 3 ages, predecessor prerequisites and science packs.
Obsolete tier references are removed from the active age tables. These checks
complement the native research suites and run before dump retirement.

test-suite: research-events
test-suite: research-bootstrap
test-case: research-events/candidate
test-case: research-events/reload

The [native catalogue](../test-suites.json) requires all four bootstrap startup combinations, ordinary laboratory completion and exact progress/inventory reload, plus scripted flood, force isolation, ordering and derived-state assertions. Historical snapshots below are provenance, not current acceptance.

The [scripted research QC helper](../../skills/esir-dev/references/scripted-research-qc-helper.md) and [research hitch helper](../../skills/esir-dev/references/research-hitch-qc-helper.md) expose burst behavior and cache results. They do not replace normal one-tech completion coverage or migration fixtures.

Verify a normal delta, repeated notification, scripted flood, disabled scaling, each configured curve, ignored secondary-force research, cache rebuild, queued/active electric-weapons migration, pump unlock preservation, and steam-assembler/ghost port preservation. No fresh migration or engine results are claimed by this source-derived model.

<a id="platform-travel"></a>
## Factorio 2.1 platform travel

Factorio 2.1 separates platform creation from personal rocket travel. ESIR uses
the native progression: `rocket-silo` alone does not grant personal travel;
the first researched `planet-discovery-vulcanus`, `planet-discovery-gleba` or
`planet-discovery-fulgora` grants `unlock-travel-to-space-platforms`. Their native
effects remain intact. Existing ESIR prerequisites, research costs and science
requirements remain unchanged. This is an explicitly approved progression change
from ESIR 2.0, replacing the earlier unreleased Rocket silo preservation override.

No 1.4.0 save correction is needed: the user confirmed no player save has used
that version. Migration coverage is 1.3.41 on 2.0.77 to 1.4.0 on 2.1.23. Verify
Rocket-silo-only and all three already-discovered cases, followed by save/reload.
The existing 1.4.0 migration applies travel effects from already researched
technologies, including compatible mods' grants. It does not grant travel from
Rocket silo alone or reset unrelated force effects.
Fresh ordinary research uses native technology effects; no research receiver,
periodic work, setting or remote API is added.
