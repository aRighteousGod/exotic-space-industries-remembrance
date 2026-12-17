# Open RV integration qualification

Qualified on this Windows checkout on November 14, 2026. This is development-tool
qualification and selected original-frame inspection, not turret artwork approval.

## Installed tools

- Open RV: IRONIC3D community CY2025 Release artifact `10477707813`, source commit
  `d3c69baeefe7f6fa34aff7e6f89d1ebc6fb4c066`. The supplied Downloads ZIP matched
  SHA-256 `a8606366e36dcea9df24bbcfa684a9d919e1ba4fc961ff0923e3fcfad3e9cd2d`.
  Its internal version banner is **4.0.0**, not an asserted upstream 4.0.2 build.
- Matched FFmpeg/FFprobe: Gyan 9.0.2 Essentials, archive SHA-256
  `60f467265b1e312373dbcd92200c2618a74850f98d3d078e94296bb3fa2047ba`.
- Both payloads installed under ignored, protected `output/media-review-tools/`
  on C:. Full archive validation and executable identity checks passed; the
  final wrapper doctor returned `overall_status: ok`. The 10 GiB reserve remains
  intact. No global PATH, association, compiler, or existing exporter was changed.

## Verified behavior

| Area | Evidence |
| --- | --- |
| Native timing | All 264 original PNGs verified; 96 two-tick and 167 three-tick gaps; sample 48 = tick 12529 = timeline frame 97. Including the two-tick terminal hold: 695 frames at 60 fps, 11.583333 seconds. |
| Receipt alignment | The passing `playback-sustained-after-impact` check supplies first-impact tick 12493. Default native/native alignment resolves to a one-second offset for this run. Missing/ambiguous impact metadata cannot silently invent alignment. |
| Actual Windows viewer | Private extension loading and tagged routing; play/pause, timeline/sample stepping, phase loops, 0.25/0.5/1/2 speeds, fit/1/2/4 zoom, pan, save/reopen, and clean shutdown. |
| MP4 | Numbered CFR and 30000/1001 clips with B-frames; exact first/last/backward seeking, original PTS indexing, selected decode/crop checks; 695-frame H.264/YUV444 foam review derivative. |
| Variable timestamps | Exact decoded PNG stepping retains original MP4/PTS identities. Continuous playback is unqualified and disabled. Both the ESIR play command and the ordinary RV play API guard were exercised. |
| Comparison | Known three-frame offset, unequal lengths, a 200-pixel changed region with exact crop-relative bounds, side-by-side/wipe/overlay/difference controls. |
| Crop | Separate source nodes reference the same files with source-group crop settings. Exported viewer images were inspected: the selected crop appears alongside its unchanged full-scene reference. View changes preserve the selected frame and loop. Cropped sessions reopen at the selected frame. |
| Persistence | Ordinary RVPaint text annotations survive `.rv` save/reopen; structured findings survive manifest reload. Closing an already-exited viewer retains its last saved session. |
| Paths and invalid input | Spaces and Japanese characters passed actual viewer seek/reopen; headless tests reject missing/corrupt media, stale source hashes, invalid crops, ambiguous selectors, and inconsistent native receipts. |
| Repository checks | 11 focused Python tests; existing native-motion rejection test with 28 subcases; PowerShell parsing; wrapper doctor and write-free `-PlanOnly` checks. |

The reported sequence error was caused by RV interpreting the hyphenated capture
names as a sequence range. The source-group warning came from connecting a file
source directly across graph-group boundaries. Native inputs now use explicit
original-file references, valid source groups, and an RVRetime group. A later
rendered-image check caught an ineffective downstream crop and per-view playhead
reset; both were corrected and the stronger display checks passed.

## Retained evidence

These local links refer to protected output on the qualified checkout. They are
not shipping assets and are not included in Git. The scripts reproduce the checks.

- [Native viewer timing and control receipts](../../output/media-review/reviews/adbf3a34360d4f57936caf6b758096d6/viewer-qualification.json)
- [MP4, ordinary annotation, and Windows path qualification](../../output/media-review/qualification/5d3987e63fcf4fa8b371edaf3b55abcd/qualification.json)
- [VFR ordinary-play guard](../../output/media-review/reviews/c6061182a2954524b1c62d00c99d7883/vfr-guard-qualification.json)
- [Known region, offset, unequal coverage and foam derivative comparisons](../../output/media-review/comparison-qualification/8fd26cac6aa94d2283bb0dcd4ef5d5e5/qualification.json)
- [Strengthened comparison/crop persistence checks](../../output/media-review/reviews/40d98ab4d42d4c128d2bfb4240ff44ac/display-qualification.json)
- [Actual viewer export: sample 48 crop plus full scene](../../output/media-review/reviews/40d98ab4d42d4c128d2bfb4240ff44ac/foam-sample48-crop-qualified.png)
- [Foam review report and selected-frame findings](../../output/media-review/reviews/40d98ab4d42d4c128d2bfb4240ff44ac/report.md)

## Shared foam review

The saved comparison is **original PNGs versus their labeled H.264/YUV444 review
derivative**, with explicit one-second offsets. It is not a comparison of two
artwork revisions. It reopens at native sample 48 / tick 12529 / timeline frame 97.

From the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 `
  -Task media-review `
  -Path output/media-review/reviews/40d98ab4d42d4c128d2bfb4240ff44ac/open-request.json -AsJson
```

The same folder supplies `sample48-request.json` and `close-request.json`.
Use the ESIR phase buttons for startup, sustained, starvation-tail, restart and
final-tail loops. The report links 15 selected original frames, full-resolution
crops, panels and eight aligned numerical comparisons. Four open findings record
the sampled first-impact footprint, stream attachment, starvation/restart states,
and final clearing. No continuous-playback appearance observation was recorded.

The actual Windows application was exercised through its script/control API and
rendered exports. Freehand mouse gestures were not independently qualified;
ordinary annotation persistence was tested with RVPaint text. Continuous foam
smoothness and final artistic acceptance remain unverified. No new Factorio
capture, Blender render, full QC, gameplay edit, asset promotion or mod-version
change was performed.

Assigned qualification viewers are closed. Selected evidence and review records
remain protected. Disposable caches have closed owners and follow the existing
housekeeping policy, including its latest-two-successful-runs reserve.

## November 15: playback layout stability

A wrapping status QLabel changed from 108 px to 135 px at different timeline
frames, shrinking the image viewport by 27 px in the same 1287x850 window. The
extension now uses a fixed-height, nonwrapping QPlainTextEdit with a permanently
reserved horizontal scrollbar and optional inner vertical scrolling. Frame,
sample, tick and phase text cannot change the dock's outer height.

`qualify_layout.py` records actual Qt geometry at sixteen selected boundaries and
during continuous playback, then restores the prior playhead and speed. An initial
attempt was inconclusive because the user resized the whole window. A fresh
top-facing native review passed 61 measurements, including 25 seconds of 1x
playback and loop wrap. Window 1331x850, HUD 1305x88, dock panel 1331x257 and
capture viewport 1331x507 remained constant. Both sources stayed 1600x1600.
The existing 11 tests also passed. This qualifies layout stability, not foam motion.

- [Reproduced old layout changes](../../output/media-review/reviews/68597faa7a35486e8c44abe7e0ca5e53/layout-before.json)
- [Passed live layout qualification](../../output/media-review/reviews/1f0110c5b30a44cbb20f9ca89bd8d49c/layout-qualified.json)
