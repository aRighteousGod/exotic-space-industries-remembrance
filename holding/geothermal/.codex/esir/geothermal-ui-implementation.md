# Geothermal guided interface and control center

Authorized implementation, November 6, 2026. This extends the accepted geothermal
alpha; it does not reopen pipe/model polish, paid art, or release gates. Main
version remains 1.4.04, engine 2.1.24, geothermal media Graphics 7.

## Selected contract

- Guided entity panels: identity/status, next action, contextual operation,
  expandable reservoir/service/automation/advanced sections. Explicit depth
  Apply/Enter, stable editing during refresh, clear circuit ownership.
- Inline two-action review for surveyed-stop bypass, governor override and
  cultivation bypass. Revalidate target/identity/conditions at commit. Closing
  cancels review, not previously committed operator authorization.
- Force-shared control center: overview, installations, reservoirs, containment;
  twenty-row pages, filters, return navigation, automatic surface/field/role
  organization and overlapping player-named groups, including area selection.
- Routine group start/stop and 0–100% extraction only. Skip circuits, native-only
  machines and protective equipment; never uncap, clear breach trips, arm danger
  or consume engineering items. Snapshot targets, revalidate, supersede stale
  commands, retain exactly-once batch progress across save/load.
- Native-only geothermal converters/turbines/purge equipment are monitored
  without installing script simulation helpers or changing their state.
- Unique-entity and unique-field aggregation; reservoir capacity is shared,
  thermal extraction and sampled electrical generation remain separate.
- Automatic placement overlays with personal hide and explicit pin: known extent,
  spacing/pairs, faults, protection/service coverage, field reserve/load. Eight
  fields and 64 well markers maximum per automatic view. Explicit point planning
  reads known geology only. Diagram shows schematic layers and one heat budget.
- One persistent read-only helper; main owns edits and sequential managed QC.
- Eight locales, native help links, unchanged gameplay/conservation/research.

## Implementation batches

1. Baseline/audit and read-only presentation plus shared operation contracts.
2. Guided entity controls, inline review, input/circuit correctness.
3. Control center, monitoring/group lifecycle and bounded command queue.
4. Overlays, planning tool and reservoir diagrams.
5. Locale/documentation and static/native/rendered/interaction/multiplayer/
   performance acceptance, then refreshed handoff.

## Evidence and status

Status: **implemented; automated acceptance passed**. Physical mouse/keyboard
acceptance remains unverified: after user-approved application access, Computer
Use could not capture or focus the private test window (Windows access denied).
See [the acceptance report](geothermal-ui-acceptance.md) for separate static,
final-data, native, rendered, multiplayer, performance and package results.
Pre-edit dirty-worktree hashes: `output/geothermal-ui/baseline.json`.
Existing alpha evidence remains in `geothermal-alpha-acceptance.md`; it is not
evidence for this new implementation. Keep existing mixed/unrelated work intact.

Required displays: 1280×720 at 100%, 1920×1080 at 100% and 150%, 2560×1440 at
200%; eight locale layouts, with enlarged German/Russian and CJK review.
Required tests include stale arming, draft preservation, exact 24/48/128 spacing,
overlapping groups, circuit skips, command supersession/save-load, read-only
adoption, geological non-mutation, force/surface lifecycle and two actual clients.
Performance: closed/empty, 100/1000 installations, multiple viewers, saturated
commands and overlays, bounded at 32 new control-center record operations/tick.
Use scoped quick planning/iteration and strict targeted acceptance; no qc-full.

Completed November 6: guided controls/reviews, shared named groups and routine
commands, known-geology overlays/location assessment, all eight locales and help.
Strict targeted `e72fc8f8b3cc42afb072134f27983008` passes both Quality profiles,
reload and configuration repair. Fixture-only follow-up `a78f8da69ea64640917df7e77a268f34`
passes 1,589 Quality-enabled candidate assertions. Final two-client
`52c689331e1a4f67a9fcc2fddd09ffd7` passes 79 checks, including partially completed
batch recovery with an observable replay witness. All three performance presets
pass 120 checks each. Eight final locale sets contain 176 native captures.
Clean replacement asset/package receipts and protected earlier failures are
identified in the report. No gameplay source changed after strict acceptance.
