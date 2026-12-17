# Resume ESIR geothermal implementation in ChatGPT Codex

> Historical first handoff. Read [the current resume checkpoint](geothermal-resume.md)
> for present progress, evidence, credit use and stopped jobs. This file and its
> original JSON snapshot retain earlier history; their pending-task statuses are stale.

Saved November 5, 2026, America/Chicago. The user explicitly requested saving the
VS Code Codex work and preparing to resume in ChatGPT Codex. This is a handoff,
not feature completion. All changes are saved on disk and remain uncommitted.

## First actions

1. Open `C:/Users/Theorun/Documents/github/exotic-space-industries-remembrance`.
   Read `AGENTS.md`, this file, the implementation ledger, and the two subsystem models.
2. Recover the already submitted Meshy task below before submitting any generation.
   The user approved the whole 840-credit ceiling; do not ask again within that scope.
3. Inspect the active QC receipts below before editing gameplay, catalogue, or harness
   inputs. A running matrix fingerprints source across its rows. Let it finish or
   explicitly close an interrupted owned run; never accept a stale/partial receipt.
4. Continue the entire approved feature. Final models, animation, rendered acceptance,
   two-client multiplayer, and remaining native/profile checks are required work.

## Workspace and protected work

- Branch: `master`; HEAD at handoff: `b663ae144a4632c29beb77b7f8a84007f65211ed`.
- Exact engine: `.factorio-qc/engine-2.1.24/bin/x64/factorio.exe`, pinned by
  `.codex/esir/factorio-development.json`. Do not substitute 2.0 or 2.1.23 receipts.
- Main metadata currently says **1.4.04**. The `info.json` version change and the
  three-line empty current-version changelog header were concurrent work, not
  geothermal edits. Preserve them; no additional version bump is authorized.
- Preserve unrelated untracked spreadsheet artifacts:
  `outputs/esir-feature-checklist-2026-10-19/ESIR-feature-checklist.xlsx.inspect.ndjson`
  and `outputs/esir-feature-checklist-2026-10-19/~$ESIR-feature-checklist.xlsx`.
- No commit, push, deployment, or broad `qc-full` was performed. No subagents were used.
- Use `apply_patch`, scoped validation, the shared scheduler/alerts/Options owners,
  and the existing asset pipeline. Do not rewrite unrelated dirty work.
- A companion JSON handoff manifest records task-owned paths and SHA-256 values.
  Source and assets remain in their actual workspace locations; this document
  does not transfer files to another machine or remote checkout automatically.

## Approved scope and contract

The user approved **ESIR Geothermal Development, Deep Drilling, and the Mantle Bloom**
as a complete implementation. The detailed working contract is distributed across:

- [Implementation ledger](../geothermal-implementation.md): balance, progress and receipts.
- [Geothermal model](../blueprints/geothermal.md): accounting, lifecycle, research, GUI and scheduling.
- [Bloom model](../blueprints/mantle-bloom.md): resources, growth, encasement and cleanup.
- [Balance/research definitions](../../../exotic-space-industries-remembrance/lib/geothermal-config.lua).
- [Asset prompts and provenance](../art-prompts/geothermal/README.md).

Keep geothermal optional: never require its research for existing age gates,
planet discovery or victory. All twenty technologies are finite, age-assigned,
use deep-copied ESIR science templates, and preserve existing final cost and
runtime price normalization. Base count is 100. Age times are 20/30/45/60/90/120/180
seconds across Steam/Electricity/Computer/sub-age Computer/Quantum/Fusion Quantum/Exotic.
The full capability DAG and exact IDs are in `geothermal-config.lua`. Flattening
must retain capability dependencies, and defensive research precedes living-breach access.

Planet profiles cover Nauvis/Vulcanus/Fulgora/Gleba/Aquilo/Gaia with heat multipliers
1/1.75/0.75/0.8/0.6/1.25. Use planet identity, exclude platforms/unknown planets,
and preserve Gaia authored sites. Fields use deterministic 512-tile cells and
maximum radius 128. Frequency/size/richness have separate meanings. New Nauvis
games receive a modest land field 256–1,024 tiles from spawn. Existing saves use
lazy discovery without terrain regeneration. Geology is surface-owned; knowledge
is force-owned. Estimates, confirmations and unresolved boundaries stay distinct.

Survey: radius 256, 60 seconds, 120 drill fluid; completed repeat surveys are free.
First 100 m confirms a field. Rigs reach 3,000/8,000/16,000/32,000 m, take
60/30/20/15 seconds per 100 m, and burn 4.2/7/14/28 drill fluid per second. Rock
resistance is 1/1.5/2/3. Each native operation consumes one casing and cutting head.
Persistent bores survive rig removal but cannot be cloned or blueprinted into depth.
Modules/productivity/quality cannot invent progress or geological reserves.

Thermal tiers are 6/24/72/240/720 MW before planetary/richness factors and conversion.
All accessible layers share one field budget and a 30-minute reserve. Normal requests
are at most 100%; manual overdrive caps at 150%. Commissioning takes 120 seconds.
Well spacing is recommended 48–128 tiles; below 24 caps output at 50%, interpolating
to no penalty at 48. Different forces cannot automatically pair wells.

All routes are required: direct steam, brine exchanger, binary cycle, sealed loop,
heat export and anomalous conversion. Brine transfer is 80%, binary generation 55%,
heat export 90%; condensing returns 98% water. Use native generators/spent output,
native fluids/crafting/heat networks and real pump buffers. Incoming enthalpy,
partial writes, blocked returns, mineral reserves and underground fluid must conserve.
Dedicated geothermal high-temperature fluids cannot bypass the nuclear economy.

Service: one treatment per MW-minute and one pack per 100 MWh, multiplied by
`1+40*max(0,extraction_ratio-1)^2`, then 2x intrusion or 4x anomaly. At 150% the
intensity is 11x before throughput. Derate at 40% condition; trip at 20% unless
deliberately overridden. Mineral recovery is optional and finite per field.

Stress thresholds 40/60/80; damaging rupture at 100 sustained 30 seconds under
override. Overdrive adds `0.8*max(0,ratio-1)^2/s`; safe recovery is 0.25/s. Safe
commissioned operation has no destructive lottery. Incidents follow local fault
corridors within 128 tiles. Each major rupture permanently removes 10% yield,
capped at 50%. Vents share the same heat/fluid ledger. Geological, biological and
absolute stops differ from mechanical reach. Bypass is bore-specific, manually
armed, not circuit/blueprint/settings-copy authorization, and resets on replacement
or target completion. Blackouts close compliant wells safely.

Bloom has a dedicated hostile force and resource ledger, not biter evolution.
Biomass stages: below128, 128–511, 512–2,047, 2,048+. Caps: 32,768 occupied tiles,
64 organs, 96 mobiles per colony; connected expansion within 256 tiles of a root.
Roots, ground, organs, mobile units and stock share one conserved biomass total.
Fixed mimic families are siphon, brood loom, furnace. No arbitrary machine cloning.
Contact lasts 30 seconds, then a 180-second rescue window. Supported native machines
keep their identity/inventories/fluids/quality/recipe; restore only flags the Bloom
changed. Characters/moving vehicles use combat. Protected entities/helpers/ghosts
are excluded. Preserve terrain, foundations, water collision and hidden tiles.
Disabling Bloom releases surviving captives and boundedly retires owned state.
Sterilization yields inert biomass; imprint gel benefits geothermal maintenance
and containment. Safe late cultivation consumes real feedstock/energy and remains sealed.

The main-mod-owned `ei-geothermal` group has eight ordered rows: exploration,
construction, power, service, processing, deep, containment, biotechnology. All public
placing items, relevant entities, fluids and recipes have explicit subgroup/order;
multi-output placement is explicit. Shared vanilla/ESIR equipment keeps its categories.
Internal helpers/hostiles never leak into crafting. Verify companion on/off and its
sorting/visibility selections. All eight locales, Informatron and Factoriopedia are required.

Runtime uses `control.lua` as the sole dispatcher. Field/bore/well state is under
`storage.ei.geothermal`; colonies/encasement under `storage.ei.mantle_bloom`.
Active pairs target 60 ticks, hard admission ceiling32 records/tick; environmental
and growth work share ceiling16 candidates/tick. Per-colony tokens prevent available
processor budget from accelerating biological growth. Closed GUIs do no refresh work.
Dormant recovery is analytical; no steady whole-surface/chunk rescans or unbounded catch-up.

## Meshy: approved and already submitted

The user's explicit approval: **"Approve up to 840 credits for this feature"**.
Approved unit cost: Meshy7.1 standard mesh preview20 + 4K PBR refine10 =30 credits
per textured GLB, one asset at a time. Blender owns variants and animation.
No paid remesh/split/rig/animation was requested. Check current ledger before spending.

- Starting balance1,380; submitted20; balance rechecked1,360; reserve another10 for the station refine.
- Preview task **`01a1ab71-a378-70aa-ba96-9a7f384109e4`**, type `text-to-3d`.
- Last observed **PENDING, 0%**, with20 consumed credits. Meshy reported a long queue.
  A pending task is not a failed task. Do not submit a duplicate or cancel it on handoff.
- Request: `output/meshy/geothermal/survey-station-preview-request.json`.
- Ledger: `output/meshy/geothermal/meshy-ledger.json`.
- Prompt is the exact staged3x3 survey station brief. Settings: `ai_model=meshy-7.1`,
  `model_type=standard`, `geometry_resolution=standard`, triangle30,000,
  `should_remesh=true`, GLB, `origin_at=bottom`, `auto_size=true`.
- Use configured Meshy MCP status/download/refine tools. Poll with `wait=false`
  while doing independent work. Save returned task JSON and download promptly.
- Refine has **not** been submitted. Match Meshy7.1, `enable_pbr=true`, texture4K,
  GLB, no `remove_lighting` (that field is Meshy6-only). Review before promotion.
- Official pricing/changelog were checked November5; 20+10 remains the selected cost.
- Protected pinned art run **`40e2124259794403938358dd4c923979`** owns
  `output/meshy/geothermal/`. Do not close/prune this source-art dossier mid-feature.

## Source and asset state

New main files: `lib/geothermal-config.lua`; `prototypes/geothermal.lua` and
`prototypes/mantle-bloom.lua`; control modules `geothermal-geology`, `geothermal-wells`,
`geothermal-incidents`, `geothermal`, `geothermal-gui`, `mantle-bloom`;
`scripts/data-final-updates/entity-presentation-geothermal.lua`; eight `locale/*/geothermal.cfg`.
Shared touched owners include control/data dispatch, tech structure, runtime Options,
alerts, ecology protection accessor, Informatron, death effects and entity presentation.

All8 geothermal locales have352 matching keys/placeholders, no duplicates/missing
keys at last check. Preserve native terminology, especially the accepted Japanese
baseline. Staged locale copies may have351 keys and are stale: do not overwrite shipping.
Native-speaker review and rendered long-label checks remain unverified.

Shipping Graphics6 currently contains14 generated item/fluid mip strips,20 technology
principal strips,6 separate symbol strips, the128x128 group icon, and3 procedural OGGs.
Item icons use128/64/32; technologies use512/256/128/64/32. The building/creature bodies
are still donor placeholders and are **not final art acceptance**. No Meshy GLB has
completed and no final building icon/model animation is integrated yet.

Original generated images remain under
`C:/Users/Theorun/.codex/generated_images/01a1a9a9-299d-79d2-87ba-512e29405363/`.
CSV manifests, source hashes, prompts and replayable exports are in the geothermal
art-prompts/asset-generators directories. Stage galleries/models/renders in ignored
output; promote reviewed graphics/sounds only to Graphics6.

Final art obligations: coherent oxidized/ceramic/brass Steam→organized Computer→
refractory Quantum→severe Exotic progression; Bloom mineral-black/ochre/ceramic/violet,
never generic green slime. Use modular wellheads/rig upgrades/collector hood and
encasement derivatives. Four orientations where required,32-frame machinery/root/organ
loops,16 directions with16-frame move and attack cycles for mobile units,4 encasement
stages. Separate base/shadow/light/ownership masks, Factorio preset lighting/framing,
native particles, death/hit/sounds and actual working encyclopedia scenes.

The3 sounds are original deterministic synthesis via `generate-sounds.py` in the
asset-generators directory: geological-rumble5s, mantle-pulse6s, mantle-collapse1.2s.
Source WAV/OGG hashes and RMS/wrap metrics are staged. Native listening/mix not verified.

## Verification receipts and active work

Managed native receipts usually close to `.factorio-qc/managed/<ID>/evidence.zip`;
read `reports/candidate.json`, `reports/reload.json`, `reports/configuration.json`
and logs inside it. Outer scoped runs may retain plain `result.json` instead.
Do not rely on a global latest-summary or retired scratch/data-dump path.

| Receipt | Evidence |
| --- | --- |
| `390c96bb67a04988b0a70fd1f94ec5d6` | Passing final data before later audio/presentation additions. |
| `e05a7333415e4e46af6a5f62fd56aa17` | Geothermal candidate1320 checks, reload65, configuration65; before later presentation/helper-direction changes. |
| `0b6cbda6e43946df9ef48b0df14f9995` | Bloom candidate519, reload68, configuration68; before later presentation/audio. |
| `4c7a315168a34ac38100dd0ffc679f4a` | Catalogue2240 passing checks, triggers-off/full/scaling-on. |
| `8192381fd49a421fb156df40d48b2a21` | Companion-default2241 passing checks; outer `e78dc3bf5324482ebd5dca2a312623fd` is also OK. |
| `0f43d8066e9d4fcebcd9098670426cb8` | Provisional benchmark; caps held,2 colony placement fixture failures. Corrected, rerun pending. |
| `1b31f721d6f444109f6a7b00b18a8467` | Presentation281 checks,7 failures; fixes saved, rerun pending. |

The source includes native7 conversion recipes and5 generator cases, mixed input
temperatures, full returns/restart, exact drilling supplies/boundaries,120-second
commissioning, actual30-second override delay, service/governor boundaries, lifecycle,
GUI/stale target tags, cloning/blueprints, force merge, surfaces/chunks and protected
terrain. Saved geothermal state retains native worker progress/quality/buffers and
resumes exactly once; Bloom saves retain cocoons/deadlines/native machine state.
These are scoped native fixtures, not proof of all requested acceptance categories.

Recent fixes: shared one-second field extraction cap prevents new wells/late work
from implicitly overdrawing; native fluid quantum1/2^24 rejects tiny zero writes;
net incoming enthalpy reduces heat debit; too-hot input stops unchanged; revoked
force authorization pauses an in-progress drill; native GUI reserved-field and
opened-event fixes; scenario protection newly gained during encasement releases it.

Latest saved changes awaiting fresh native evidence: helpers inherit entity direction;
intro range includes exact256 boundary; native-grid supply for processor scenes;
heat scene pipes follow actual body position; death checks accept legitimate shared
supplemental effects; benchmark attempts enough placements to fill the96-mobile cap.

**A sequential QC shell was still active at handoff.** VS Code tool session91424
was running these two commands, with stdout suppressed but managed reports retained:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite geothermal-catalogue -TestProfile companion-default
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite 'geothermal-performance,geothermal-presentation'
```

The first companion run finished successfully during handoff. The second outer run is
**`e7260795db494968b825defa3f5f3db8`**, with performance row
**`43d8508807b8406c930c531303606832`** active at the last check. Resolve its later
presentation row and terminal verdict from that outer run's
`result.json`/registry rather than assuming this tool session ID transfers across apps.
If the old client stops its child processes, classify the run as interrupted and
rerun only the necessary scoped selection. Do not present partial output as passing.

The optional companion extension is now in managed.ps1/runner.py/version-staging.ps1:
profiles declare exact ZIP name/version/SHA/location; only declared packages enable
in private QC. Host `test_helpers.ps1` passes25 checks. The selected companion is
`recipe-icons-improvement-for-esir_1.1.29.zip`, from local Factorio user mods,
SHA256 `00cdfaedda3f60ee7a851997a15018b918e581bb505014d2edf70d0cc5c2d301`.
The8 research profiles plus4 companion profiles are in the suite catalogue. New
companion rows cover default, unsorted/visible, separated/minimum, intensive/full/extra.
Do not silently enable arbitrary installed mods or change user settings.

Presentation failure diagnosis:3 generators retain an authored death core and receive
owned supplemental effects, so the string-only assertion was wrong. Three processor
scenes need actual electrical networks. Heat transfer still needs the pending native
result; diagnostics now include positions, neighbours and temperatures. Do not assume
the relative-position change has fixed it until the receipt passes.

Benchmark provisional means in ms/tick: empty0.019468;100pairs0.205059;
1000pairs1.917976;dashboard-open1.985407;closed1.900467;4seeded colonies+1000pairs2.015871.
Only the feature dispatcher is measured; fixture supply loops are outside it.
Lean/normal/responsive profiles and corrected caps still need measured acceptance.

Structural audit: task-owned headers have all required keys and their export lists
were reconciled. The audit found duplicate Informatron ownership and unowned
tech-structure; both were corrected and the final handoff audit confirms those findings
are clear. The remaining two blueprint findings concern beacon-profiles only. Unrelated baseline
findings were missing gate-estimator header and beacon-profiles model ownership;
do not claim those are geothermal failures or modify them casually.

## Resume order and unfinished work

1. Recover paid Meshy task and running QC. Fix any actual failures before broadening.
2. Finish the8 research/startup combinations and4 companion options. Preserve existing
   inherited Space science: the final pass adds it to deep-thermal-confinement,
   abyssal-tomography and contained-thermobiotic-cultivation. No custom cost system.
3. Broaden native physical containment/quench/barrier/vent-capture and bio-seal
   commissioning/capping/recovery checks, multi-force shared ledgers, map controls,
   unsupported planets, cold/blackout and quality-enabled/disabled cases.
4. Complete Meshy sources sequentially within840credits, then Blender derivatives,
   mechanical/organic animation, Factorio preset exports, QA and Graphics6 integration.
   Review actual renders; donor art and model-generation success are not final acceptance.
5. Actual two-client multiplayer: scripts already exist to reuse in
   `scripts/qc/factory-passage/observer-multiplayer.py` and
   `scripts/qc/factorio-2.1/native_multiplayer.py`. They use loopback, private configs,
   fresh usernames, no account credentials, owned hidden child processes and matching
   per-peer reports. Build geothermal-specific late-join/save/load/force-merge and
   simultaneous GUI actions. Nothing geothermal multiplayer has run yet.
6. Render menu at early/mid/complete research, companion on/off, UI scales and all
   eight locales. Render day/night, four orientations, all planet terrains, zoom,
   ports/shadows/animations, rescue warnings and actual Factoriopedia. Audio mix review.
7. Finish meaningful typed state/module export annotations, reconcile models, update
   current-version changelog (without changing1.4.04), and refresh evidence ledger.
8. Scoped `qc-quick -PlanOnly`, iteration as needed, then complete `qc-targeted`
   profiles/phases and touched shared-owner checks. Run asset/package checks after
   final integration. Broad `qc-full` remains explicitly authorized release-only.
9. Final report must separate static, final data, native, rendered, multiplayer,
   locale/audio and measured performance. No one passing category substitutes for another.

Use the existing wrapper and native docs cache at `.factorio-lua-docs-cache/2.1.24`.
Useful exact API notes: profiler is `helpers.create_profiler`, local fluid methods
are `get_fluid(index)`, `set_fluid(index,fluid)`, `remove_fluid(index,amount)`;
connected segment totals are different. `disabled_by_script` is writable; `active`
is read-only. GUI child names can collide with native properties; `auto_center` is
boolean and `force_auto_center()` is the method. Units command through `.commandable`.
No native `game.create_player`; actual peers are needed for two-client evidence.
