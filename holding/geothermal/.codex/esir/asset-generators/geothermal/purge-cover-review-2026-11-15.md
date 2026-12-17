# Purge cover review — November 15, 2026

## Latest user boundary and bounded correction

The user accepted the complete top-facing foam motion at1x, including centering
and restart. Resolved OpenRV finding `2ff60356f33a4bcfb6fc25eccd9b7ec6` records this
in review `1f0110c5b30a44cbb20f9ca89bd8d49c`; that review is saved/exported/closed.
The resizing fix passed61 live observations through25seconds and loop wrap.

The user subsequently prohibited foundation adjustments and any further scale
increase, accepting best-effort outside-edge cover alignment with some diagonal
overhang. The completed two-view foundation derivative is therefore WITHDRAWN.
Its native run `ddc5fc50a8604a1d99a9ade29aaeac7e` passed848checks/224images and
closed normally; archiveCRC and all224original hashes verified. That result is
historical evidence, not permission to use the derivative. All eight original
base views are the active art basis.

The initial selection-only pilot shifted stock east/west cover/shadow/frozen leaves outward
by0.5tile and keeps north/south covers unchanged. Original media, scale, real ports,
head anchors and foam are reused. The first native alignment check is
`cca81d6ae7d746919fae0dd0c2a0ab8c`, with additional `can_place_entity` assertions
before creating each supply pipe and recorded native collision/selection bounds.

The user explicitly requested collision covering the ENTIRE base because this
turret has never been released, with flush covers the priority. The smaller2.4x2.4
proposal was rejected before execution. Final collision is3.4x3.4 (half-extents1.7,
enclosing the original base's maximum1.682), and selection is4x4. The4x3 alignment
grid preserves centered pipe-tile parity without constraining collision size.
Real cardinal ports move from+/-0.5 to+/-1.5 and diagonal alternatives from+/-1
to+/-2. Cover/shadow/frozen leaves then shift inward0.5tile E/W and1tile N/S: the
flush cover image positions relative to the original base remain those of the
selection-only pilot, independently of the larger exterior supply grid.

The selection-only pilot `cca81d6ae7d746919fae0dd0c2a0ab8c` passed912checks/224images
and closed normally. It cannot establish the enlarged collision's acceptance.
Full-collision intermediate `6e3e06d362c74c45aa6ae9ec40c92cc2` retained224images
but FAILED two neighbor-fixture placements out of912checks. All64pipe-placement
checks and all connections passed. The fixture's search was too short after
moving the real pipes outward; it now searches to6tiles, retaining the nearest
legal placement. The failed archive is closed and retained without relabeling.
Independent decoded-pixel comparison finds all8 capped day images exactly equal
to the flush-cover pilot. Connected views expose an exterior gap from the moved
pipe tile. Current `turret-edge-r4` adds stock straight horizontal/vertical and
frozen pipe pictures, shifted one tile inward and drawn only when connected.
This follows vanilla `fire.lua`'s flamethrower pipe-picture helper. It adds no model
mesh or permanent pipe under the base. `capture-connected-edge.py` checks capped,
ordinary/underground, removed, reconnected and neighbor states across all8.
No further model render is needed.

Final bridge run `96b8d139d05640d2a828dbd131889f18` passed912checks/224images and
normal managed closeout, driver0. ArchiveCRC and all224retained original hashes
verified. Its64native normal/underground placement checks all passed. Native
collision measures3.3984375 square after engine quantization, with4x4 selection
in all8 facings. `full-base-collision-proof.json` contains the measured original
low-foundation footprint in each native orientation, including quantization.
Main inspected ordinary/underground facings1-4 and independent review covered5-8,
including opposite rear contact. The exterior joins are seated. All8 capped and
all8 removed images are pixel-identical to their corresponding prior capture:
the conditional bridges leave no disconnected residue. Minor diagonal overhang
remains within the user's explicit best-effort acceptance. Scoped static passed
10files. The focused `geothermal-presentation -Strict` suite passed static,
final-data, assets and native tests with no omitted requirements. Parent run
`e8bf89b2a8d24cb1864e3c9d5b366cd2` closed successfully; its native child
`3d348e7969314d33ac116484eedbf937` passed 2307 assertions and archive CRC.
The compact result is `output/geothermal-foam-top-facing-r1/targeted-summary.json`.
Protected dossier `e61a8dc2780b4e5c87af58896a766a1c` is successful and task-closed;
all evidence is retained. This completes the bounded foam/cover/collision work.
Broader purge behavior, multiplayer, performance, package and shipping-path
acceptance remain open before promotion.

The remainder of this report preserves earlier investigation and is superseded
by this latest boundary where it discusses foundation correction or pending foam
motion approval.

The interrupted composition capture `f6b532dba6304984b209cff890c9c096` is now
recovered: managed status `success`, task closed, cleanup `compacted`. Its genuine
host receipt and result were already complete before the interruption. All 933
checks, 572 frame records, and three copies of the 572 PNGs matched before closeout.
The finished archive's 74 indexed entries verified, including the unchanged original
host receipt/result and all eight preserved fixture deltas. The historical driver
exit code remains unknown; no capture or render was repeated.

## Recovery custody

The interruption happened during source-view deletion. The 617 remaining canonical
files retained both recorded identities and hashes; one remaining fixture file
matched the saved reproducer. Canonical source fingerprints plus the preserved
fixture bytes recreated all 959 original frozen hashes in memory, with aggregate
`fd5392873f38cb0320fcf5d44610fcb0f8ee49425c265e69eb393787f7075dec`.
The maintained validator also passed all original canonical source/package inputs.

Recovery restored only seven missing fixture files and twelve recorded junctions
needed by normal cleanup. The maintained `managed.ps1 finish` then completed the
run. The partial view was never treated as runnable. The exact audit is archived
as `reports/host-recovery.json`; the task script and log are retained at
`output/geothermal-nexus-ultra-r1/recover-interrupted-composition-r1.py` and
`host-recovery-r1.log`. Review PNGs remain under
`output/meshy/geothermal/native-review/f6b532dba6304984b209cff890c9c096/`.

## Eight-facing findings

Main and independent read-only review inspected all eight daytime facings in
capped, connected-pipe and underground-pipe states (24 original captures).
Hash-traced crop panels and their original references are under
`output/geothermal-nexus-ultra-r1/cover-review-r1/{capped,connected,underground}/`.

| Chassis | Captured boundary |
| --- | --- |
| N / S (`purge-1`, `purge-5`) | Horizontal supply axis enters side faces; disconnected caps are mostly occluded. |
| NE / SW (`purge-2`, `purge-6`) | Horizontal supply axis meets the diagonal foundation near its side corners. |
| E / W (`purge-3`, `purge-7`) | Visible south cap meets a flat grey front face. |
| SE / NW (`purge-4`, `purge-8`) | Visible south cap meets the projecting front corner and reads low/outside the foundation. |

The native connections and conditional cover switching work. Their geometric
contact with the custom foundation remains open. The exact facing in the user's
earlier screenshot is still unidentified.

Exact 2.1.24 documentation confirms `alt_position`/`alt_direction` specify the
northeast case and rotate by native quarter turns. `FluidBox.pipe_covers` uses
`Sprite4Way`, so a shared south-cover shift also changes east/west chassis views.
Changing `alt_position` moves real connections. The current registrar uses stock
donor covers and no permanent pipe picture or modeled connector.

The bounded correction direction is the lowest grey foundation perimeter at the
diagonal contact regions. Preserve centered real ports, stock cover pixels and
switching, the accepted 1.77 fit, tanks, bearing/head transforms, and measured muzzle.
Only affected base/shadow views would need new renders after a measured derivative
exists; the 64 heads and all completed foam renders remain reusable. No mesh or
prototype correction has yet been applied; this is not repaired-fit acceptance.

`measure-purge-foundation.py` was executed against the retained prepared BLEND
without editing, saving or rendering it. Its source hash remained
`25e565710bd7f3ce1c3398d1c5f5fcb43890883e9857b47c2b2bae9a2d136159`.
The measurement receipt is `cover-review-r1/foundation-measurements.json` under
the same output root. It records the low perimeter's height bands and bounds;
an exact vertex displacement still needs a staged contact test.

Subsequent signed projection and stock-pixel matching narrow the defect. At the
zoom-2 idle fixture's port axis x=320, E/W foundation bottom is y=417, whereas
SE/NW is y=439/440. The unchanged stock south cover moves exactly 32 pixels,
confirmed by template matches around 0.995 correlation. Preserving cardinal
seating would put the diagonal boundary near y=449, so it is 9–10 pixels short.
The diagonal near-flat face spans roughly x=311–347, centered near329, while the
cap's upper attachment spans x=301–339, centered320. Correct reach and lateral
seating are both necessary; an inward chamfer is contraindicated.

`project-purge-foundation.py` completed without saving or rendering. Its signed
cross-sections reproduce those contours (at z=.025: E/W417.68/417.67,
SE/NW439.86/440.85) and identify the exact source triangles/vertices through six
low-wall heights. See `cover-review-r1/foundation-projection.json`. The camera
mapping is specific to the retained640x640, zoom-2 idle fixture. A global corner
outset also affects NE/SW side contact; do not claim a safe all-eight correction
from the front-facing target alone. Geometry and native fit remain unmodified.

## OpenRV foam review

The prepared comparison is
`output/media-review/reviews/329c4cddf2864bb0a3d0a61b49ed8c2d/review.json`,
review ID `557e575b871d48fca532eac9bc39bbe3`. Left is native run
`7e07b5ef5fba41dd979e81639da8e127`; right is recovered `f6b...`.
Both retain 264 original captures over 695 timeline frames at 60 fps
(11.5833 seconds), aligned by recorded first impact. The original timing and hashes
verified. OpenRV opened and the accessibility state showed playback progressing.
Neither opening nor observing the UI playhead constitutes viewed-motion acceptance.

The user reported a `crashpad_handler.exe` breakpoint popup after the tool doctor.
The dismissed popup could not be attributed conclusively; the only surviving helper
belonged to TeamViewer's service and was left alone. This OpenRV session was launched
with child-process-only `RV_CRASH_DUMPS_ENABLED=0`, using the documented switch.
Viewer logs remain enabled. No system environment or tool defaults changed.

Main inspected 18 exact candidate samples through the shared media-review inspector:
29, 30, 31, 32, 33, 35, 40, 48, 60, 90, 120, 145, 160, 180, 200, 220, 240, 263.
The structured findings and original-frame panels are in that review directory.
Initial landing sample 30 / tick 13930 presents a compact opaque plug below the
target before broader spreading; restart sample 200 shows the onset again. This
remains open. Later inspected frames preserve target identity and show cleared
terrain after stopping; they do not prove the exact clearance timing or smoothness.

The user rejected the candidate after the playback question: "the end hit effect
appears to animate as if the foam is dropping in the bottom middle instead of the
center". This is recorded in the existing open finding. Continuous-motion
acceptance has not passed. The viewer is saved and paused for a fresh native capture.

## Centered landing derivative

The original source is an advancing sheet. Its fixed anchor measures the held
spread at pose 11/source frame 21. The earlier surface is roughly four native
screen tiles below that anchor. Crop math and explosion height are correct;
moving the complete animation with one fixed shift would misplace the held spread.

`measure-purge-landing-motion.py` measured the retained grounded primary component
at each developing pose, using the clean owning scene and original preset camera.
`center-purge-landing.py` then applied rigid integer translations to new atlas cells,
preserving complete 16-bit RGBA source rectangles and color metadata. Pose 11 and
the full fade remain at their previous native world positions. Transparent poses
1/30/31/32 remain transparent. No render, simulation, timing or gameplay change
was needed. The three first-visible translations are (-13,-265), (-4,-267), and
(-14,-266) raw pixels; quantization error is below 0.466 raw pixels.

Draft and receipts: `output/geothermal-foam-centered-r1/`, with
`registration.json`, `turret/derivative.json`, and `turret/native-catalogue.json`.
Main recomputation and independent read-only review verified all 96 source/derived
cells, zero padding, transparent endpoints, source custody and native shift math.
This establishes static integrity, not motion acceptance. The padded cells have
about 35% greater area; a subsequent read-only check found all translated nonzero
RGBA bytes also fit inside the original cell sizes, so a later exact-equivalent
packing optimization can remove that overhead without rerendering.

Focused native run `9594123e0f9b44b5a1bfc718c1019ba1` passed all709 checks and
retained524 frames (foam matrix, playback, footprints and default views). The driver
exited0, host closeout completed, and the74-entry evidence archive passed CRC
verification. The original source renders, previous catalogue and recovered
capture remain unchanged.

Current OpenRV comparison:
`output/media-review/reviews/d6d9e706e0294422adc7013c94cb44a6/review.json`,
ID `d22b6c179ff640f994980395a34306be`. Rejected registration is left; centered
correction is right. Both264-capture sequences retain695 timeline frames at60fps,
first-impact alignment, and original two/three-tick holds. The viewer was started
at1x; the latest user-controlled position is startup sample32/timeline66 and was
saved without changing selection/playback. Main inspected17 exact new samples: onset and restart now begin at the target
and spread around it, with the selected held/fade/cleared-tail states intact.
The new structured finding was resolved for sampled placement. The user then
accepted centering but requested that the original impact bottom edge face the
firing turret at every bearing. The older
comparison was saved/exported/closed through the shared tooling.

Independent review also inspected new originals30/31/33/40/200 and their panels:
onset, developing spread, held age20 and restart occupy the target base without an
obvious remote-bottom origin or new lateral displacement. This finding is saved
in OpenRV; it remains sampled evidence. The reviewer confirmed signed foundation
projection within about1pixel of the native contour and found the opposite
diagonals have an opposite lateral bias. Material/visibility and actual collar
contact still need resolving before selecting a safe all-eight mesh deformation.

Protected draft retention run `20cdf141b0f64449b3cbd71951253da9` completed and
closed with individual evidence files. An earlier directory-only registration was
released after its completion validator rejected directory references; no asset or
native result failed and no source media was deleted. Both native run registries
are success/task-closed/compacted with no housekeeping error. The new OpenRV
session remains open for the user consumer.

## Directional landing follow-up

The complete render pixels remain immutable. `compact-purge-landing.py` removes
proved-zero padding from all96 centered cells, preserving full16-bit RGBA bytes
and color metadata. Main and independent review passed exact reconstruction and
world-placement algebra. Cell area falls25.36–26.25%; the compact receipt is
`output/geothermal-foam-direction-r2/compact/compaction.json`.

Two private observer attempts failed before usable captures and are closed with
their genuine failure evidence: `1da26b123def4d86b909381d076d8189` received no
trigger-created callback; `87416de6922e4f6cbf807e0fe9fa8c29` reached the creation
script observer but omitted optional position fields. Reading the validated new
explosion entity fixed the observer.

Native probe `2156d17035f64db1a9f1e7ebdaee9127` passed336 checks/288 images.
Creation-time and later LuaEntity orientation readings are zero even when the
rendered sprite rotates. Repeated original frames show stable rotated shapes;
do not substitute those Lua readings for the rendered angle.

Axis trace `e880c1a28479470ca0fe6c25c954cc95` passed144 checks/96 images. The
native `rotate=true, correct_rotation=false` mode puts the sprite top toward the
source. Sixteen blue-bottom measurements (eight bearings/two bursts) agree with
the outgoing ground vector within0.923degrees. The axis trace also shows an
unwanted pivot displacement from `correct_rotation=true` (east example about
−20,+24pixels), so that mode is excluded. Both archives and all original PNG
hashes verified. All diagnostic dossiers are closed and protected.

`orient-purge-landing.py` now reverses each complete compact cell180degrees and
negates its native shift. The registrar's opt-in `oriented_splashes=true` enables
native rotation and rotating shifts for both initial/full and recurring/soft
effects, with corrected rotation disabled. Thus the original bottom faces the
cannon without a runtime handler, extra gameplay action, timing change or render.
Independent review verified all96 transformed cells, depth/color metadata, cell
center algebra, and every candidate source/implementation/media hash. Ten affected
files passed maintained scoped static checks; quick scope planning has no gaps.

Current unmarked candidate:
`output/geothermal-foam-direction-final-r1/turret/native-catalogue.json`.
Its native run `191e9312cbdb400b92bf3f12da5ee69c` is active:528 captures, two
four-scene clips for all eight bearings, full startup/sustain/stop/restart/clear.
The neutral native lab floor keeps directional motion clear and storage compact;
the prior probes retain grass appearance. Reconcile host closeout before another
heavy job, then prepare the shared OpenRV request in the candidate dossier.
The full-motion user verdict, scoped targeted acceptance and promotion remain open.

Do not promote while cover fit and landing motion remain open. No new paid
generation, version change, shipping promotion, multiplayer/performance/package
acceptance, or broad QC occurred.

## Revised choice: authored top toward the firing turret

The user explicitly changed the requested edge from bottom to TOP.
`face-purge-landing-top.py` reuses the exact compact centered PNGs and original
shifts, retaining native rotation, rotating shifts and `correct_rotation=false`.
No pixels are re-encoded and no foam render or simulation is repeated. Current
catalogue: `output/geothermal-foam-top-facing-r1/turret-r2/native-catalogue.json`.
Independent full-catalogue comparison and all 11 file, 47 source and 31
implementation hashes passed. All 96 frames preserve the verified half-turn
relationship to the earlier draft; the validator also constrains provenance changes.

Native `aa019d4201cc43d0b41ef6fd7992f858` passed 48 checks/528 images and completed
normal managed closeout. Archive CRC and every original-image hash verified.
Main inspected cardinal040 and diagonal208; the independent reviewer additionally
inspected both040, cardinal210 and both263 quiet endpoints. These show centered
impacts, consistent incoming top orientation and cleared quiet ends. Continuous
motion remains pending the user's playback review. OpenRV review
`1f0110c5b30a44cbb20f9ca89bd8d49c`, ID `6cd2df862f6d4f36ad8871e8ede0c430`, shows
cardinals left and diagonals right, both from this candidate, with native ticks,
phases and the full 695/60-second loop.

The previous bottom-facing run191e... also passed48/528, but release failed on a
shared ZIP held by the separate audio audition. The user authorized closing that
session; PID52532 had already exited. A normal closeout retry then found the
prototype comments edited for the new choice, so the old run remains protected-error.
Its original driver exit1, genuine verdict, images and uncompacted evidence remain
retained. No registry rebase or validation bypass was used.

## OpenRV resizing correction

The wrapping status label changed height108->135px as metadata changed, reducing
the viewport490->463px in the same window. The fixed-height replacement preserves
text access through scrolling. Eleven tests passed; the fresh review's
`layout-qualified.json` passed61 geometry observations through25 seconds of1x
playback and loop wrap, with viewport1331x507 and HUD1305x88 constant. Both older
reviews were saved and closed. The current review is saved and temporarily paused
while the two corrected base views render.

## Two-view foundation correction

`inspect-purge-foundation-material.py` traced48 source contact triangles and texture
samples without altering the original. The local correction is staged under
`output/geothermal-foam-top-facing-r1/front-contact-fit-r1/`. It moves4226 existing
low corner vertices by up to[.235,.035,0] in signed XY, blending along the walls and
back to zero between z=.30 and.50. All vertices at or above.50, all Z coordinates,
UVs, material assignments, upper assembly and native ports remain unchanged by
construction. No connector geometry is added. `fit.json` binds both source and
derivative. Spatial selection, texture stretching and shading still need render review.

Only atlas facings4/8 may use the derivative; six original base views stay unchanged
to preserve side contact. At z=.025 the projected south edge moves from439.862/440.850
to449.180/450.044 versus449.68 desired. Face centers move from329.300/329.036 to
320.005/319.941 versus cap axis320. Independent review verified the measurements
and yaw mapping: two frames with initial135degrees produce original facings4/8.
The old crop bottom405 would clip rawY406.18/407.04, so the packer expands a common
crop and proves exact RGBA retention and zero placement change for the six reused
cells. Corrected cells retain the completed render within the validated alpha crop.

The two-view ultra base/shadow render is active under this dossier, using the
retained preset, ortho9.65625,618-square delivered output and six-worker/GPU policy.
No head or foam render is repeated. Remaining checks include front and opposite/far
cover contacts, all-eight capped/pipe/underground appearance, user foam motion,
scoped acceptance and promotion.
