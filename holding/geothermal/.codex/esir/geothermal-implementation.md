# Geothermal implementation ledger

Approved scope: the complete ESIR Geothermal Development, Deep Drilling, and Mantle Bloom plan,
including all twenty age-spread technologies, all six conversion routes, all six planet profiles,
the dedicated Geothermal group, engineered hazards, four Bloom stages, rescue, assets and eight locales.
Target: Factorio 2.1.24; keep the existing main-mod version.

Current scope amendment: complete an alpha implementation with the retained Meshy
models and rendered sprites; pipe artwork refinement and strict visual approval
are deferred. Geothermal media now belongs to **Graphics 7 (1.0.0)**, while the
main mod remains **1.4.04**. The latest resume checkpoint and checklist distinguish
alpha integration from the original final-art milestones below.

## Current checkpoint

Progress on the entire plan is saved in
[the current transfer handoff](handoffs/geothermal-next-thread.md), its companion JSON
manifest, and [the delivery checklist](geothermal-delivery-checklist.md).
These are the current entry points. The initial status below and subsequent
chronological evidence describe earlier source states and are retained as history.

The initial code/rendered-sprite alpha pass is complete. [Alpha acceptance](geothermal-alpha-acceptance.md)
records final native lifecycle/research/menu checks, twelve reviewed terrain
captures, its real two-client evidence, three isolated performance profiles
and package validation. Failed initial receipts and their corrective reruns are
retained explicitly; one superseded cleanup record remains protected.
That baseline contained eighteen static machinery families, two animated rigs, barrier
variants, icons, research art and feature sounds. Cultivation has a fresh textured
render. The thermal-lance motion was subsequently completed, accepted for alpha
after four-facing daylight/night playback, and installed from the exact reviewed
candidate; its current shipping validation is in
`output/geothermal-completion-r1/lance-placeholder-export-r1/README.md`. Further
Blender art renders remain deferred by the user. Current purge/Bloom acceptance,
holds and remaining presentation/audio gates are in the transfer handoff and
delivery checklist. No new paid generation: 470 of 840 credits consumed, 370 remain.
Fifteen source GLBs and the unsubmitted eight-source Bloom catalogue are preserved.
Use the transfer handoff for live native-job state. Main remains 1.4.04;
no deployment occurred.

## Initial progress (historical)

- Added, still under native validation: catalogue, twenty finite technologies, optional age-dummy
  exclusion, menu rows, conversion prototypes, persistent geology/bores, one-operation native
  drilling workers, reservoir accounting, commissioning/service/governors, incidents, colony
  resources and rescue, entity console/dashboard, circuits, Options and shared alert definitions.
- All eight catalogue, console, alert, setting and player-guide locales contain 352 keys with
  matching placeholders and no duplicate or missing keys. Japanese reuses accepted local terms;
  Traditional Chinese has separate regional wording. Rendered long-label review remains pending.
- Added finite mineral-bleed recovery, sparse surface clues, deep-completion/quench controls,
  paired accounting, object-destruction cleanup and native rescue. Colony edge cases,
  complete lifecycle coverage and final presentation still need work.
- All fourteen requested item/fluid sources are generated, reviewed at 128 pixels, exported
  through the existing mip workflow and integrated in Graphics 6. Mineral grades use separate
  mineral-symbol overlays. Twenty technology principal sources and six separate symbols are
  integrated, with source manifests and composed 128/64-pixel review images inspected.
- In progress: Meshy volumetric sources, deterministic Blender animation/rendering, final
  building/creature Graphics 6 integration and rendered/listening acceptance. Three original
  procedural OGGs and canonical native encyclopedia scenes have been added; scene validation
  passes 281 native scene checks. Rendered scene review is still pending.
- Generated and reviewed the category icon at 128 pixels; integrated Graphics 6
  `graphics/other/geothermal-group.png`. In-game comparison and reduced UI scale review remain pending.
- The user approved up to 840 Meshy credits on November 5, 2026, at 30 credits per textured
  source, generated one at a time. Starting balance: 1,380. Survey-station preview task
  `01a1ab71-a378-70aa-ba96-9a7f384109e4` has consumed 20 credits and was pending at handoff.
  Its 10-credit refine has not been submitted. Preserve the task; do not submit a duplicate.
  The exact request and credit ledger are in protected `output/meshy/geothermal/`.
- Dedicated geothermal and Mantle Bloom native suites are registered. Geothermal catalogue,
  six-planet determinism, native drilling/surveying, native generator return and bore persistence
  have passing candidate evidence. The expanded reservoir fixture is under iteration.
  Bloom contact/rescue/consumption/disable-cleanup has passing candidate evidence.
  Full focused acceptance, rendered review, multiplayer and performance remain pending.

No pending category is waived by completing another category. Development donor graphics are
temporary implementation scaffolding and do not satisfy final asset acceptance.

## Fixed balance

512-tile candidate cells; maximum initial radius 128; survey radius 256, 60 seconds, 120 drill fluid.
Rig reaches 3,000/8,000/16,000/32,000 m; 60/30/20/15 seconds per 100 m;
4.2/7/14/28 drill fluid per second; rock time multipliers 1/1.5/2/3.
Layer sustainable heat 6/24/72/240/720 MW, with shared 30-minute stored reserve.
Manual extraction cap 150%; commissioning 120 seconds; pair spacing 48–128 tiles, 50% below 24.
Brine transfer 80%, binary generation 55%, heat export 90%, condensed steam water return 98%.
Treatment 1 unit per MW-minute; service 1 pack per 100 MWh; intensity `1+40*max(0,ratio-1)^2`.
Condition derates at 40%, trips at 20%; intrusion/anomaly service multipliers 2/4.
Stress warnings 40/60, trip 80, rupture 100 sustained 30 seconds under override;
overdrive stress `0.8*max(0,ratio-1)^2/s`, safe recovery 0.25/s.
Major rupture loses 10% initial sustainable yield, cumulative loss capped at 50%.
Bloom biomass thresholds 128/512/2048; caps 32768 tiles/64 organs/96 mobiles;
contact 30 seconds and rescue 180 seconds; growth range 256 tiles from living roots.

## Evidence

Initial worktree: two unrelated spreadsheet artifacts only; preserved.
Pinned development profile: `.codex/esir/factorio-development.json`, engine 2.1.24.
API feasibility: version-pinned local docs expose native generator spent fluid/output box,
native heat-buffer temperature, script disable flag and local-versus-segment fluid APIs.
These are source/API checks, not engine acceptance.

Scoped quick plans selected `geothermal/quality-enabled/candidate` and
`mantle-bloom/quality-enabled/candidate`. Early native runs corrected 2.1 prototype schemas,
`minable_flag`, `crafter_input/output`, active fluid-storage enumeration and native recipe-port
activation. Geothermal candidate receipts `4b3d7974ba53467484d929e6728c690e`,
`f44455ea64564ba08f3140eac26c1d4a` and `47a86b5769c04ba1b787573cc204ef78` passed
before the latest reservoir fixture extension. They do not cover the later changes.
The full native 60-second drilling/survey operations consume one casing/head and advance
exactly 100 m. Measured remaining drill/survey fluid includes native fuel-buffer granularity;
the fixture uses 0.2/0.1-unit tolerances around nominal 252/120-unit consumption.

Bloom candidate `85994264cf4a406e822746389bb4ab2d` passed 76 checks at tick 13020,
including effective dependency checks. Feature assertions cover 30-second contact,
180-second rescue/consumption, native identity/quality/inventory/recipe/fluid custody,
pre-existing flag preservation, bounded chest consumption, biomass ledgers, foundation and
hidden-tile preservation, and bounded disable cleanup. This is not all-stage colony,
rendered, multiplayer or performance acceptance.

Geothermal candidate `5620c2f06aa748dabc0ab0422289e98f` passed after the shared environmental
work-ceiling change. It includes the expanded local-buffer, paired circulation, native pumping,
partial-output, sealed-loop, heat-export, circuit endpoint and actual overdrive-service probes.
Earlier receipt `284b0fd6143a48b0909fde5a921f9b81` covers those reservoir probes before the
shared ceiling change. Bloom receipt `7c31a9903a814de9b91382f83833824b` additionally proves
native sterilant firing, consumption, root death, sterile ground and inert harvest without fire.
The expanded stage/cap/root fixture in `2d64760a2a81411ead48c49fe65c7d31` exposed a mobile
command call on the entity instead of its 2.1.24 `LuaCommandable`. That call is corrected;
the expanded fixture still requires a fresh passing receipt.
Bloom candidate `8dd5cd28a0ad4f5fab719999ba5e7261` now passes the expanded fixture after also
fixing smaller-organ crowding of secondary-root sites. It verifies controlled native growth
stages, three imitation families, 64/96 organ/mobile caps, paid resource transfers, siphon local
enthalpy, dense occupied membership, secondary-root survival and rootless starvation. Its
growth stock is explicitly seeded test input; natural long-term progression remains unmeasured.
Receipts remain under `.factorio-qc/managed`, with compact logs in `evidence.zip`.
Geothermal candidate `c050b46f2d3e4d058b338f0535bc0788` passes the integrated technology-icon
checks and seven native conversion recipes. Five native generator cases cover binary input
temperatures, condensate and anomalous returns, electrical energy, full return blockage and
restart. The first hazard expansion `f2c8efa7d1f54a05a998bd2f7ec2c129` found a trivial-smoke
effect incorrectly sent through `create_entity`; it now uses the pinned native smoke API.
Geothermal candidate `92d83f01c82f466cb13939db0d345d74` passes the hazard expansion:
all four native rigs, exact inputs/fuel, missing-fluid custody, mechanical/unresolved/seal stops,
one-shot cold injection, actual 120-second commissioning, the sustained 30-second override
window, correct rupture ownership, permanent-loss cap and exact governor/condition boundaries.
Geothermal candidate `43966671e4eb4123bcd0255d24813035` passes the console, stale-target
authorization, paginated field/layer reports, colony root report, native clone and native blueprint
extensions. GUI creation exposed and corrected native 2.1 centering, reserved child-name and
synchronous opened-event behavior. These are programmatic native GUI checks, not rendered or
two-client acceptance. Save/lifecycle extensions added afterward need fresh evidence.
The first outer run also detected concurrent source changes; later runs held source inputs fixed.
Final-data receipt `390c96bb67a04988b0a70fd1f94ec5d6` passes the 2.1.24 data pass.
Native receipt `e05a7333415e4e46af6a5f62fd56aa17` passes candidate (1320 checks), ordinary
reload (65), and configuration change (65). It includes lifecycle, shared output ceilings,
native fluid precision, net incoming enthalpy and revoked drilling authorization. The saved
operation resumes exactly once while preserving reservoirs, paired heads, quality, heat,
local fluids and pending service ownership. This remains distinct from rendered and multiplayer evidence.
Bloom receipt `0b6cbda6e43946df9ef48b0df14f9995` passes candidate, ordinary reload and
configuration change before the later presentation/audio additions. Saved cocoons retain
their rescue deadlines and native entity state. Rescue, clone flag repair, ownership changes,
new scenario protection and surface removal pass the saved fixture.
The sandbox denied QC temporary directory creation; the scoped wrapper and artwork copies ran
with reviewed escalation. No approval rejection occurred.

Catalogue receipt `4c7a315168a34ac38100dd0ffc679f4a` passes 2,240 checks for
triggers-off/full-tree/scaling-on, including native lab consumption and scripted completions.
The final ESIR pass legitimately adds prerequisite-derived Space science to three branch
technologies; the fixture preserves that shared behavior. Seven other research combinations
and the new four-profile companion matrix still require acceptance.
Companion-default receipt `8192381fd49a421fb156df40d48b2a21` subsequently passed
2,241 checks, with outer scoped run `e78dc3bf5324482ebd5dca2a312623fd` also OK.
The other three companion setting profiles remain unverified.

Performance receipt `0f43d8066e9d4fcebcd9098670426cb8` reached every measured phase and
passed admission limits, but two fixture colonies were below their intended population caps.
Its timings are provisional: empty 0.019468 ms/tick; 100 pairs 0.205059; 1,000 pairs 1.917976;
open dashboard 1.985407; closed dashboard 1.900467; four seeded colonies plus 1,000 pairs
2.015871. These measure the feature dispatcher, not complete-engine UPS. The fixture's
native placement attempts have been corrected; a fresh run is pending.

Presentation receipt `1b31f721d6f444109f6a7b00b18a8467` executed all scenes but failed seven
checks. Three generator death checks incorrectly rejected the shared owner's supplemental
effects. Three processing scenes lacked native grid supply, and the heat scene's pipe placement
needed checking against the actual body position. Those changes and diagnostic details are
now saved; the rerun remains pending. No rendered acceptance follows from scene execution.

The optional dependency staging extension passes 25 host checks in
`scripts/qc/native-tests/test_helpers.ps1`. It pins the companion archive name/version/hash,
enables only declared dependencies in private QC, and rejects changed identities.

The user requested a handoff to ChatGPT Codex. Start at
[the resume handoff](handoffs/geothermal-2026-11-05.md), which records running work,
scope boundaries, remaining acceptance, and protected concurrent edits.

Work resumed in ChatGPT Codex on November 5. All 125 handoff fingerprints matched.
Performance receipt `43d8508807b8406c930c531303606832` passes 85 checks, including
four seeded colonies at the declared organ/mobile caps. Mean dispatcher times were
0.021655 ms empty, 0.207760 ms for 100 pairs, 2.110236 ms for 1,000 pairs,
1.976209 ms with dashboard open, 2.002649 ms closed, and 1.998343 ms with those
pairs plus four critical colonies. Measurements cover 600 ticks per phase.

Presentation receipt `8e2755dd389b44ffaf4143a82d7733d8` confirms native heat transfer.
Six remaining failures concern inherited generator death cores and processor
recipes still locked in their preview force. The saved correction assigns the
new geothermal bodies their explicit death-family core and enables the preview
recipe locally. A fresh scene run is required.

Scene receipt `6b3fe9fb92e44c2ca12f48f6dd1b1669` now passes all 281 checks with
outer quick run `23b6d7b628df4b7497fbd9f77fabee73` OK. The full catalogue targeted
matrix is running under outer `54125cdcb39f4c8494e859b2a7362dca`.

The two-client driver and private fixture are prepared in
`scripts/qc/geothermal/multiplayer.py` and `multiplayer.lua`. Syntax and the
read-only plan pass. Actual client/server execution remains pending until the
current sequential native matrix finishes.

Source review identified a remaining protection case to repair after that matrix.
`mantle-bloom.release` validates the breach origin before locating a nearby free
root position. The actual chosen root position must also respect protected sites
and sterile ground, including secondary-root admission. Add a focused native
negative control. A failed root placement must also retain an unopened biological
seal on the bore so a later restart cannot erase the uncontained penetration.
Keep source inputs frozen until the active matrix reaches a terminal receipt.

Catalogue targeted run `54125cdcb39f4c8494e859b2a7362dca` finished OK, including
static checks, final data and all twelve native research/companion profiles.
Bloom candidate `7860c8ded58e4028bfa03cd8fd5dd849` passes the actual-destination
protection and unresolved-breach reopening regressions. Geothermal's first rerun
`b05c4c2222b54deb88b8542e0086e890` exposed a fixture assumption. Its hypothetical
deep boundary probes now explicitly represent previously completed biological
crossings. The production reopening guard correctly rejected the old unresolved
fixture depths. That fixture-only correction needs a new geothermal receipt.

Geothermal candidate `6fc2941fcf674fe0b1775a1ecc905270` passes after isolating the
commissioning head from the separate repeated-rupture fixture. Outer quick run
`6dc5ae53c222424f9df2fb860805671e` is OK. The protection changes still need fresh
save-backed and quality-disabled acceptance.

Eleven additional inventory/fluid source strips are integrated, bringing the
source catalogue to 25. Hot and returned fluid states use native overlay layers.
The stimulation pack uses reinforced-casing art with its existing explosives
ingredient overlay after two image-generation requests returned no image.
The two-client attempt `405d760021a74c1c899d39fbb2513888` exposed a missing base
recipe icon during graphical atlas loading. Its path is corrected to the pinned
engine's `heat-boiler.png`. The rerun is `9b30f6dc059b424ab5795239a6016c4d`.

The survey-station Meshy preview succeeded and passed four-direction geometry
review. Its ten-credit 4K PBR refine is task
`01a1abdd-14c4-7634-90c2-7a563dc84758`. Total submitted credits are 30 of the
approved 840. The replay notes and request are retained under the feature's
asset-generator and art-prompt directories. Final machinery rendering is pending.

The first texture request failed with a refunded temporary service error. Retry
`01a1abe0-671d-7245-bd06-778662aa4e11` succeeded. Its GLB, four-direction material
comparisons, replayable preparation and native-preset render wrapper are saved.
The prepared station has a separate rotating recorder, moving ground probe and
amber lamp. The full 128-frame render is in progress. Boring-rig preview task
`01a1abea-c713-72e6-aaa2-1a30bf03ee94` also succeeded. Its initial review clipped
the tower, which the new all-pose centered framing check now detects. A larger
allowed orthographic fit is being reviewed. Net consumed Meshy credits are 50.

Multiplayer run `9b30f6dc059b424ab5795239a6016c4d` passed its first-client report
with 44 checks, then Steam rejected the second connection with
`UserWithThatNameAlreadyInGame`. The official standalone 2.1.24 build is now
verified under protected artifact `31540a22b0b74e31af6dce200ee9dd7d` at
`output/geothermal-multiplayer-engine-2.1.24/Factorio_2.1.24/`.
The driver accepts that exact engine path. The shared development profile keeps
its existing selection. A simultaneous managed staging attempt hit the registry
lock and ended before launching clients. Managed acceptance runs resume sequentially.

Native support-equipment fixture `scripts/qc/geothermal/containment.lua` covers
real pylons, membrane use and expiry, power loss, disabled support, quenching,
relief, vent capture and capping, followed by one native abyssal drilling craft
through a supported biological seal. Quench-stock now reserves enough native
buffer capacity for its intended ten-unit-per-second flow. Disabling a quench
assembly immediately revokes its completion support.
Candidate `075bc880fb4f41eb94df61d094c27b8b` reaches 1,357 checks. Its sole failure
was a fixture zero-loss expectation below native fluid precision. The accepted
vent output and its separately recorded 0.0059604644 J remainder exactly reconcile
the 2 MJ reservoir debit. The assertion now bounds that remainder by one native
fluid quantum and still requires full energy conservation. A fresh receipt is pending.

Candidate `e4018e065b5f406d9e40e46db8ae6a1e` now passes all 1,359 checks, with
outer quick run `9b976e2aa69b47bca8445e230f2633b4` OK.
The standalone multiplayer run `9915f42fca9246e886a34eaeb5ba1fd7` connected both
distinct players and reached its encased-equipment checkpoint. The native save
call exposed a missing fixture-local `saves` directory. The driver now creates
that directory before launch. Full save/rejoin acceptance still needs its rerun.

The survey station has completed and reviewed all 128 frames. Its three separate
passes are packed at 250 by 205 pixels per frame with a measured crop shift,
preserving 28.9% of the original canvas area. The placed body and model-derived
inventory strip are integrated through `prototypes/geothermal-graphics.lua`.
Every cardinal direction explicitly selects its own atlas band, and the light
pass uses additive blending. Native presentation validation is running after
this first building integration. Native quench/containment acceptance above
precedes the sprite-only registration change.

Presentation candidate `4ba0c1986c684b9c8ee172a7a7ef3bef` passes 301 checks after
the station integration. Outer quick run `038cc83c7d334f1fa550f411004d5e44` is OK.
The next standalone multiplayer rerun includes that integrated asset and the
save-directory fix. The complete thermal-lance source is retained and reviewed.
Production-wellhead preview `01a1ac41-1c0c-7604-9168-35e2f12d02c6` is downloaded
for geometry review. Net submitted consumption is 110 credits with 120 reserved.

Standalone multiplayer receipt `5a11f6f76790405d837aeb64670cf17a` passes in
630.22 seconds. Both real clients remain connected through the saved checkpoint,
rejoin and completion. Reports match the server at all four phases. The final
phase passes 61 checks and resumes the original native drilling craft once.
Its save hash is `86317dcc9f9c4a4c6a2d3f5fb5ac1af0364c3adfc407814652516b82e0cbc863`.
This verifies deterministic native networking and programmatic production GUI
actions. Rendered layout and physical mouse interaction retain separate scope.

Rendered survey-station capture is being added through the shared hidden native
client. First attempt `995f8a137aad47ab9e3a9baa40aab250` hit the native sprite
loader's Windows path limit. The referenced existing graphic is present, and
the driver now reuses the shared native path alias. Attempt
`2277e1d8457b425bbb4397f12fed9354` loaded the sprite atlas and reached the fixture,
then rejected its legacy fluidbox API. The fixture now uses the verified 2.1.24
`LuaEntity.get_fluid_box_pipe_connections`. Rerun
`6ecde54bc8a94de390cd53e63840276b` is active.

Remaining presentation integration includes separate fixed/moving rig passes,
script-operated well motion, visible thirty-second contact tendrils, four native
encasement visual stages and footprint-matched purge-turret art. These belong to
the final asset milestone. Current colony/rescue gameplay evidence does not
establish those visual states. `prepare-rigs.py` and the render wrapper stage
fixed geometry and occluded motion layers for the four rig generations.

The first multi-planet graphical run stalled after two captures. The fixture now
uses a god-controller camera, explicitly unpauses its private player, and moves
that camera to each surface before capture. Receipt
`2218a8f663b74eddb06f8d7f962b5ecd` produces all twelve native day/night images and
passes 96 physical pipe-connection assertions. Images are retained under
`output/meshy/geothermal/native-review/2218a8f663b74eddb06f8d7f962b5ecd/`.
Visual inspection of Nauvis, Aquilo and Gaia found a north/south inlet-art gap.
East/west alignment is sound. A per-pose native-grid correction is now rendering
the station's pipe collars. Native port connectivity passes, and visual port
alignment still requires the corrected captures.

CUDA preset rendering passes the rig motion review. The replayable rig generator
now adds a visible cutter crown and carriage face, foundation joints and anchors.
The source family is still staged. Five textured source families are downloaded,
and binary-turbine preview `01a1acb3-67c8-710a-8a0b-5e62762e0ef5` is active.
Net Meshy consumption is 170 credits with 180 reserved against the 840 ceiling.

Corrected survey capture `db5798be1be34d78857919747a771387` passes all 96
native connections. All twelve day/night images have been inspected across
Nauvis, Vulcanus, Fulgora, Gleba, Aquilo and Gaia. The extended inlet now meets
the native pipe in every orientation. Working illumination and the separate
shadow remain readable. The corrected atlas is 250 by 235 pixels per frame,
with native shift `{0.38239870048758534,-0.2497297635837292}` and scale
`0.4994595271674584`. Menu layout, minimum zoom and encyclopedia GUI review
remain separate presentation gates.

The binary-turbine textured source is retained. Condensing-turbine geometry
passes review and refine `01a1acdb-fcf1-72be-b801-ca6126092a02` is active.
The first rig is rendering fixed and occluded moving passes. Per-direction
atlas packing keeps each shipping texture within the native size limit.
A native active-processor cloning probe is also running before final
conservation acceptance.

Cloning probe `870162fb00134df1b9ded83b7c0b3456` confirmed that native cloning
copied the already-paid recipe ingredients outside the ordinary fluid buffers.
All seven active conversion routes could finish a duplicated batch. The clone
handler now clears and restores an adjustable recipe with its selected quality,
then clears refunded local fluids and stored energy. Fixed-recipe progress and
completion counters also reset. Candidate `ca5cc853e8a648288f76ecb41cc5ee29`
passes 1,444 checks. Outer quick receipt `d0cda87f47574c26b4695f3df7a1303b` is OK.

The basic boring rig's fixed-body and 128-frame motion passes now finish with
all-pose framing and render-region alpha margins verified. Native export is
staged under `boring-rig/native-export/`. Its layered four-direction gallery
passes visual review. The moving pass occupies 3.59% of the original canvas,
with 228 by 232 pixel frames. The fixed body uses 620 by 538 pixel frames.
Shipping registration and native rendered review follow the active lifecycle
acceptance run. The other three rig variants are queued for final rendering.

Ten textured machinery sources are retained. The first sterile-barrier preview
has a cylindrical silhouette and was declined before texturing. A second
twenty-credit preview, `01a1ad04-2d30-760e-a4db-637315a06ff5`, is drawing from
the approved retry reserve. Its first request exceeded Meshy's prompt length
limit and created no task. The shortened request is retained with provenance.
Net completed consumption is 320 credits. Submitted tasks total 350 credits,
including the earlier refunded ten-credit texture failure and the active retry.

Targeted lifecycle acceptance `d4e5b52fceec4c91b6e66a0f06090eed` is OK in
2,231.894 seconds. It includes static checks and final-data run
`fc03a71ee37a4bbc90b9fe316b1eaa19`, followed by all twelve required native phases.

| Suite and profile | Native receipt | Candidate | Reload | Configuration |
| --- | --- | ---: | ---: | ---: |
| Geothermal, Quality enabled | `fbbc21ad05e1481abb534e4c7ad55c5a` | 1443 | 65 | 65 |
| Geothermal, Quality disabled | `1d6e64640c264f399c17e708d3b032e1` | 1443 | 65 | 65 |
| Bloom, Quality enabled | `cdc4348b39ba46a688382c13242c1c59` | 535 | 68 | 68 |
| Bloom, Quality disabled | `08c5d3b5f44b472d96486cdc7e31ba65` | 535 | 68 | 68 |

These receipts include the protection and cloning fixes. They precede the basic
rig's shipping graphics and worker-orientation event added afterward. Focused
geothermal and presentation checks are running for those new changes. The final
asset, menu, multilingual layout and performance gates remain open.

Rig integration quick receipt `14e791c61cb246ceb811ec1037819981` is OK.
Geothermal candidate `07a089881d1b4397a18f95230a5261c8` passes 1,447 checks,
including immediate native player rotation and retention of the same worker and
paid progress. Presentation candidate `1fb3a186670a4365bf5fb50ff2ccacd2` passes
314 checks for the canonical scenes and separate rig layers.

Graphical rig run `3d6f2325e079484e85172ba8dd954315` produces twelve captures
and passes 192 native connection and working-state checks. Visual review finds
a north/south inlet gap. The basic rig's prepared scene predates the native-grid
port tags. The other three rig scenes contain them. Refreshing the basic scene
preserves the exact non-port geometry, materials and all 32 animated poses,
verified by hash `d57863b91918be7d3e78380ed4502d013a24f68d98d1f4460ed169c9628d7575`.
The fixed-body pass is being rerendered with corrected collars. Its approved
moving pass remains applicable under that equivalence proof. Rig visual
acceptance still awaits the corrected native captures.

Corrected rig capture `2c439962c5344de7946d63eeb2359cf1` passes all 192 native
connection and working-state checks. Inspection of Nauvis day, Aquilo night and
Gaia day confirms the north/south collar correction and aligned moving parts.
The fixed atlas is now 620 by 604 pixels, with shift
`{1.2497760068509254,-1.1404206062514692}`. Remaining captures are retained for
review. Future prepared scenes must supply native-grid bounds on every named
inlet before the renderer admits them.

Shared preparation scripts now cover conventional conversion, servicing, four
wellhead variants, relief/capture, pylons, wall junctions, the purge pressure
plinth with a separate rotating spray head and neutral ownership mask, quenching
and anomalous converter derivatives. These later families remain staged.
Fourteen textured machinery sources are retained. Cultivation preview
`01a1ad35-ef39-7111-ac7d-d394118420ef` has succeeded and awaits geometry review.

Public port-layout quick receipt `de5205d031364cf899630a041ae63c49` is OK and
closed successfully. It covers the explicit external port masks while retaining
the four local fluid-storage indices. Cultivation refine
`01a1ad43-d6c1-771a-9343-9fea5fa22d9f` is now confirmed successful, consuming
10 credits. Its textured source still needs download and review.

The user subsequently identified survey-station inlet and source-mesh defects
at close zoom. Earlier visual acceptance missed excessive south-facing
projection, a housing-side inlet gap and a disconnected square frame. Read-only
mesh inspection confirms the gap and isolated component. The survey station's
appearance is reopened, while its native connectivity evidence remains valid.
The proposed replacement uses an underground-style elbow seated in a foundation
recess with separate directional overlay art. Options and the unselected design
status live in `art-prompts/geothermal/port-design-review.md`. No shipping graphic
or gameplay prototype changed during this review.

Whole-plan save checkpoint now retains the cultivation GLB and four textures,
updates the Meshy ledger to 470 consumed / 370 remaining approved credits, and
adds an explicit pin for the verified standalone multiplayer engine. The current
resume handoff and delivery checklist separate implementation, native behavior,
rendered acceptance, multiplayer, performance and package/release evidence. The
checkpoint JSON records exact file hashes and protected concurrent changes.
