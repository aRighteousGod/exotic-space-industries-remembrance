# Geothermal alpha acceptance — November 5, 2026

The user-authorized **code and rendered-sprite alpha pass is complete**. The
original gameplay contract remains implemented: six planets, twenty age-spread
technologies, all conversion routes, persistent drilling, engineered hazards,
containment, Mantle Bloom progression and equipment rescue. Pipe refinement,
strict model/image acceptance and bespoke replacement art are deferred.

Main mod: **1.4.04**. Engine: **Factorio 2.1.24**. New media owner:
**exotic-space-industries-remembrance-graphics-7 1.0.0**. Work is local and
uncommitted; no deployment, publication or broad `qc-full` occurred.

## Changes completed

- Graphics 7 owns all geothermal media. The initial 175-file relocation from
  Graphics 6 preserved hashes. The final pack contains 194 files / 18,065,140 bytes,
  including metadata. No geothermal-, mantle- or bloom-named media remains in
  Graphics 6; shared general alert artwork retains its established owner.
- Main dependency/path wiring, pack/dependency catalogues, release staging,
  package tooling and replayable geothermal exporters recognize Graphics 7.
- Eighteen static directional machinery families and two animated rigs are
  integrated, with nine sterile-barrier topology sprites and matching icons.
  The advanced rig uses its complete 128-frame directional motion inventory;
  cultivation has a fresh textured render. Three superseded advanced static
  sheets were retired. The partial thermal-lance motion was not promoted.
- Purge and Bloom families use native placeholder artwork. Current retained
  Meshy sources remain valid alpha inputs; no additional credits were spent.
- Heat-export clones reset copied native heat to the prototype baseline.
  Cultivation honors shutdown, circuits, rescue custody and a latched breach trip;
  teleport preserves that trip. Bloom contact must remain uninterrupted before
  the full rescue countdown begins.
- Native regressions exercise real cultivation progress, physical contact,
  naturally funded Stage II growth and save/reload custody. Performance pads now
  remove ambient enemies and verify the intended colony populations after warmup.

## Evidence by category

| Category | Accepted evidence | Boundary |
| --- | --- | --- |
| Static | Scoped checks in `2b99ada011d548cd8e443b53d7670a1d`; repaired-fixture quick `d7fa566de31c4794a3dd9b221881855a` | No coverage gaps or omitted required native rows in the full selection |
| Final data | `177b2e9be87f4d74bafae7cdabd982ec` | Current ESIR/dependency selection, including Graphics 7 |
| Asset structure | `dd32924ab71247d4ab76bc4abc658300` | References and structural checks; separate from visual acceptance |
| Geothermal native | Quality on `af23f5630d784850a5c04425a09509bd`: 1519/66/66; off `cc1f7cd810664de09b2f852a6ff01803`: 1520/66/66 | Candidate/reload/configuration, including conservation and cultivation regressions |
| Bloom native | Quality on `b970f97f10d54f3490b6b1ebc283a9df`; off `8ac322e9526e433db1e5e57785498ab0`: each 563/69/69 | All assertions pass; Quality-off cleanup was separately retried successfully |
| Research/menu | Eight trigger/tree/scaling profiles and four companion profiles in the full run; clean unsorted/visible replacement `10bdbada880246f4bdf98f7183f53b48`, 2292 checks | Native catalogue, optional research dependencies, grouping and visibility; not interactive layout acceptance |
| Native presentation | `af04b139e99e49d2bb255b66ec0871e5`, 423 checks | Final prototype registration, directional sprites, rig frames and presentation coverage |
| Rendered alpha | `3d010043bc0042f6890a7b0a98b43ec1`, 372 checks, twelve reviewed images | 31 canonical families, six terrains, day/night, representative idle facings; overview acceptance only |
| Multiplayer | `5a05fbff8f874da79807dfbb36239592`, 45/56/60/63 checks | Two actual clients, late join, simultaneous programmatic GUI actions, force merge, save/rejoin, physical contact, rescue and single resumed drilling operation; matching peer reports |
| Performance | Targeted `229c932b05fb40fc8c92bfa25fded10e`, three profiles × 94 checks | Corrected fixture, isolated from rendering; 600 measured ticks after 120 warmup |
| Runner integrity | `feef9936afe34a32b46a9d2258cbe3d7`, 9/11 checks | Base-only candidate/reload; Graphics 7 does not leak into base-only staging |
| Package | `62c674920fc14bccaabefcef165ee839`, ten packages, zero errors/warnings | Archive construction/structure; no deployment or release ZIP engine-load claim |
| Localization | Eight sidecars, 352 matching keys each; placeholder/meaning review | Native-speaker review and rendered long-label layouts remain separate |

The production Lua/locale/configuration fingerprint was unchanged between the
full targeted run and final acceptance. Only the private performance fixture was
repaired afterward; its owner received fresh quick and targeted acceptance.
The multiplayer result records 650.849 seconds internally (767.497 seconds for
the enclosing invocation). Its saved checkpoint SHA-256 is
`c804052c40e7908293b9a3719e49de4535bdc07434790105b66a085422da7f95`.

The Graphics 7 package contains 194 entries; SHA-256:
`c7dc37505e39835fd1864c9cce7dbfca2f22d3e93acb2bbb5d85e86537d1c894`.
Managed retention may retire an unpinned archive after validation; its compact
receipt retains the package identity.

## Performance measurements

Mean milliseconds per **feature dispatcher tick**, not whole-engine UPS. Supply
setup and the fixture's external power/fluid replenishment are outside the timer.
The critical workload includes 1,000 pairs and four colonies, each verified after
warmup with at least 400 occupied cells, 64 organs and 96 mobile organisms.

| Workload | Lean | Normal | Responsive |
| --- | ---: | ---: | ---: |
| Empty | 0.022705 | 0.021016 | 0.016548 |
| 100 pairs | 0.222270 | 0.186219 | 0.208573 |
| 1,000 pairs | 1.932845 | 1.955167 | 2.002951 |
| Dashboard open | 1.916810 | 1.871147 | 1.887335 |
| Dashboard closed | 1.863260 | 2.140271 | 1.953503 |
| Critical colonies | 1.949496 | 1.971611 | 1.951919 |

Runs: lean `ddd9049d90c94ddbafe7c8939ad364cd`, normal
`52a9d1d6c2b54843abbfd6b5dd6f3174`, responsive
`983c762da3854778b2cf7e8d927cc576`. These short authored workloads verify bounded
work and measured cost; they are not a long-running balance or UPS guarantee.

## Failed receipts and their resolution

Full outer `2b99ada011d548cd8e443b53d7670a1d` remains **failed as recorded**.
Do not relabel it green or conceal its three failing closeouts:

1. Normal-performance `2fc824d2dcbc44e4981a58694837d115` failed while placing a
   critical colony before measurement. Ambient blockers were not fully cleared.
   The fixture was repaired without changing production protection; all three
   replacement performance profiles passed.
2. Companion `46488e5fd44e4f4d82cdd7ba84a73fe6` passed 2292 native checks but failed
   partial cleanup. Its scratch-owner file is absent, so guarded retry preserves
   it as `protected-error`. Clean replacement `10bdbada880246f4bdf98f7183f53b48`
   passed and closed. Preserve the old archive and registry; do not force-delete.
3. Bloom Quality-off `8ac322e9526e433db1e5e57785498ab0` passed all native phases
   but initially failed package-store collection. Guarded closeout retry succeeded;
   its registry now records `compacted`. The original outer result remains history.

The accepted feature verdict combines unchanged production-input evidence and
the explicit replacements above. It is not a claim that one outer command passed.

## Deferred polish and release boundaries

The twelve overview images show no alpha-blocking missing body, atlas clipping,
or severe offset. Native rock Bloom placeholders have low contrast on busy ground
and at night; deep rigs have coarse shading and mixed material finish. Those are
accepted alpha limitations, not final-art approval.

Still deferred: pipe/socket refinement; strict geometry review; bespoke Bloom and
purge artwork; full directional/animation/frozen-state review; contact tendrils and
four visual encasement stages; interactive menu/GUI and actual encyclopedia-scene
layout review; audio listening/mix review; native-speaker localization review.
Broad `qc-full` and actual packaged-ZIP engine loads remain release gates.

No new paid generation occurred. Ledger: 470 consumed of 840 approved, 370 left.
The eight planned Bloom sources remain unsubmitted; do not resume paid generation
merely to replace alpha placeholders without a renewed task direction.

## Retained entry points

- [Resume handoff](handoffs/geothermal-resume.md) and its JSON hash snapshot.
- [Delivery checklist](geothermal-delivery-checklist.md) and
  [implementation ledger](geothermal-implementation.md).
- `output/meshy/geothermal/alpha-integration/integration-receipt.json`.
- `output/meshy/geothermal/alpha-integration/native-overview-review.json`.
- `output/meshy/geothermal/alpha-integration/performance-acceptance.json`.
- Captures: `output/meshy/geothermal/native-review/3d010043bc0042f6890a7b0a98b43ec1/`.
- Managed evidence: `.factorio-qc/managed/<run>/evidence.zip`; authoritative
  cleanup status: `.factorio-qc/housekeeping/<run>.json`.
