# ESIR media review

Original-frame inspection and a shared Open RV review session for MP4s, explicit
image manifests, and archived native captures. This tooling never launches
Factorio, Blender, a compiler, or an existing render/export encoder.

## Start a review

Run from the repository root with Python 3.11+ and Pillow/NumPy available. The
checked-in `toolchain.lock.json` identifies the portable viewer and matched
FFmpeg/FFprobe pair. `doctor` verifies installed executable hashes and startup;
it does not approve media appearance.

```powershell
python -B scripts/media-review/media_review.py bootstrap --tool openrv `
  --archive "$env:USERPROFILE/Downloads/openrv-windows-CY2025-Release.zip"
python -B scripts/media-review/media_review.py bootstrap --tool ffmpeg
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 `
  -Task media-review -Path scripts/media-review/examples/doctor.json -AsJson
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 `
  -Task media-review -Path holding/geothermal/scripts/media-review/examples/foam-prepare.json -PlanOnly -AsJson
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 `
  -Task media-review -Path holding/geothermal/scripts/media-review/examples/foam-prepare.json -AsJson
python -B scripts/media-review/media_review.py open --review <returned-review.json>
```

`-PlanOnly` / `--plan-only` reports inputs, commands, storage assumptions and
intended outputs without launching RV or writing. All actions return JSON. To
change inputs, prepare a new review; reopening an existing review verifies every
original source hash before restoring its session and findings.

The pinned Open RV download is the **IRONIC3D community CY2025 Release snapshot**,
commit `d3c69baeefe7f6fa34aff7e6f89d1ebc6fb4c066`, artifact `10477707813`.
Its internal version banner says 4.0.0; it is not identified as upstream 4.0.2.
[Authenticated GitHub artifact](https://github.com/IRONIC3D/OpenRV/actions/runs/35164345621/artifacts/10477707813)
expires December 15, 2026. Supply that archive if authenticated download is
unavailable. Never substitute a build or install a compiler automatically.

The archive is verified before extraction. ZIP traversal/symlinks are rejected.
Installation preserves a 10 GiB reserve, uses C: first and considers D:/ESIR only
for capacity overflow. Tool files are protected registered evidence, ignored by
Git. No PATH, file association, or existing encoder is changed. Each viewer uses
its own support/preferences directory, review ID, network tag, extension copy and
command receipts. `rvpush` auto-launch is disabled; commands never discover or
control another viewer. Native desktop execution may require ordinary desktop
permissions in an agent sandbox.

## Requests

Every request uses `schema_version: 1` and an `action`. Actions other than
`doctor` and `prepare` also need `review`, the returned manifest path or folder.
Invoke a request with either the wrapper above or:

```powershell
python -B scripts/media-review/media_review.py --request request.json
```

| Action | Required or useful request fields | Result |
| --- | --- | --- |
| `doctor` | none | Pinned tool availability and startup diagnostics |
| `prepare` | `sources` (one or two), `name`, optional fresh `output`, comparison `offsets` | Versioned source and timing manifest |
| `open` | `review`, optional `decoded_frames: true` | Tagged viewer, preserved `.rv` and view state |
| `control` | `command` and its fields below | Acknowledged viewer state and actual evaluated media |
| `inspect` | `source: 0`, `selection`, `crop`, `zoom: 1/2/4` | Original-resolution frames/crops, nearest-neighbor panels, change scores |
| `compare` | Two-source review, optional `times`, `offsets`, matching `crop` | Aligned three-panel pixel differences and numerical diagnostics |
| `record` | `finding`, optional `playback_observation` | Persistent structured findings |
| `export` | `review` | Readable Markdown report, manifest, findings and saved session |
| `close` | `review` | Saved session/report and consumer-safe cache closeout |

Sources are `{"kind":"video","path":"C:/captures/clip.mp4"}`,
`{"kind":"native","run":"<32-hex-id>","capture_kind":"foam-playback"}`, or
`{"kind":"sequence","path":"C:/captures/sequence.json"}`. Relative media paths
are relative to the command's working directory. An explicit sequence manifest
contains `fps` (integer or rational string) and `frames`, each with `path`, optional
`duration` in seconds, `sample`, and `sha256`. Frame paths are relative to the
sequence manifest. Missing native ticks/phases remain unknown.
Image-manifest durations must be whole timeline-frame counts at the declared FPS;
the explicit map repeats references for those holds.

MP4s are indexed in decoded presentation order with original timestamps and time
base, dimensions, codec, rotation/side data, color metadata, audio streams and
source hashes. Evidence extraction disables automatic rotation; crops address
stored pixels with **exclusive right/bottom** bounds. Pixel differences require
matching original dimensions and crop coordinates. Viewer color/display settings
and raw decoded RGB numerical comparisons are different evidence.

Exactly one selection key is allowed: `indices` (zero based decoded/capture
ordinal), `samples`, `ticks`, `times` (seconds or rational strings),
`timeline_frames` (one based), or `interval: [start,end]` (half open seconds).
Selections can add `neighbors: 0..8`. Missing/ambiguous ticks are rejected.
Times select the source interval containing that presentation time. Omit selection
from `inspect` to rank pixel changes and inspect surrounding frames. Scores locate
intervals; they do not diagnose foam quality or smoothness.

```json
{
  "action": "inspect",
  "review": "<review.json>",
  "selection": {"samples": [48], "neighbors": 2},
  "crop": [200, 220, 620, 480],
  "zoom": 2
}
```

## Viewer controls and timing

The ESIR dock and overlay show review identity, timeline frame, displayed time,
source frame/time, captured sample/tick, held status and recorded foam phase.
The dock reserves a fixed number of status rows so frame/phase text cannot resize
the image viewport during playback. Long status lines scroll horizontally and
remain selectable; the horizontal scrollbar always occupies the same space.
It provides playback, timeline stepping, captured-sample stepping, speed and zoom,
direct sample/tick/time entry, phase loops, crop coordinates, and a full-scene
reference beside the crop. Standard RV controls provide interactive pan, loop
handles, wipes, drawing and text annotations. Save the session before closing a
manually controlled viewer; the command `close` saves it automatically.

`control` accepts these commands:

| Command | Fields |
| --- | --- |
| `status`, `play`, `pause`, `save`, `close` | none |
| `step`, `sample` | `direction: -1` or `1` |
| `seek`, `loop` | `selection`, optional `source` |
| `bookmark` | `phase`: `startup`, `sustained`, `starvation-tail`, `restart`, `final-tail` |
| `speed` | `value`: `0.25`, `0.5`, `1`, `2` |
| `zoom` | `value`: `"fit"`, `1`, `2`, `4` |
| `pan` | `value`: `[x,y]` in viewer coordinates |
| `crop` | `value`: `[left,top,right,bottom]`, or `null` to return to full scene |
| `comparison` | `value`: `"side-by-side"`, `"wipe"`, `"overlay"`, `"difference"` |
| `annotate` | Optional `text` for an ordinary RVPaint text annotation; otherwise activates drawing |
| `snapshot` | Optional fresh PNG basename `name`, exported through the viewer's color chain |

Native images are explicit original-PNG inputs in an EDL. `RVRetime` repeats
references for recorded two-/three-tick holds, at 60 timeline frames per second;
no images are duplicated or motion interpolated. The final image has the existing
explicit two-tick hold. Run `7e07b5ef5fba41dd979e81639da8e127` therefore has 264
captures, 695 timeline frames (695/60 seconds), and sample 48 / tick 12529 starts
at timeline frame 97. A timeline step can remain on the same capture; a sample
step skips that hold.

Constant-rate MP4s use their original viewer media and frame rate. Variable-rate
inputs use explicitly labeled decoded PNGs for exact stepping. Continuous VFR
playback is unqualified and disabled, including the `play` command; do not call
that a constant-rate playback replacement. Their original PTS remain in the
manifest and HUD. `decoded_frames: true` also provides a documented inspection
fallback for codecs the viewer cannot decode. Original source and decode identities
remain available; closing a viewer cannot remove original media.

Two native reviews default to first-impact alignment when both receipts provide
it. Otherwise supply two offsets in seconds: aligned time = source time minus
offset. The manifest records intersection and unmatched coverage. Comparison
display maps are explicit; a numerical comparison uses each source's presentation
timestamps. An offset does not invent native ticks or missing observations.

## Findings, evidence and retention

```json
{
  "action": "record",
  "review": "<review.json>",
  "finding": {
    "category": "stream attachment",
    "observation": "Describe the visible result at the selected frames.",
    "reviewer": "reviewer name",
    "status": "open",
    "selection": {"samples": [48]},
    "region": [200, 220, 620, 480]
  }
}
```

Use a returned finding `id` to update its observation or mark it `resolved`.
For actual motion review, add `playback_observation` with `actually_viewed: true`,
`reviewer`, `observation`, `interval: [start,end]`, and `speed`. This records that
coverage, not blanket approval. Input integrity, native capture results, inspected
appearance and continuous-motion observations retain separate statuses.

Review directories contain `review.json`, `findings.json`, `session.rv`,
`viewer-state.json`, `report.md`, selected evidence and command receipts.
Decoded caches have separate housekeeping ownership. Commands lock one review;
an interrupted `.busy` lock requires checking its recorded PID before recovery.
Source hash mismatch stops reopen. Close through this tool after all inspection
consumers finish. Protected review records and selected evidence are retained.
Closed caches enter the existing housekeeping retention policy, including its
latest-two-successful-runs reserve; closing does not delete unrelated outputs.
If the application already exited, `close` preserves the last saved session and
records that subsequent unsaved edits are unknown before releasing cache ownership.
The historical HTML review remains available for lightweight playback.

## Qualification

```powershell
python -B scripts/media-review/test_media_review.py
python -B scripts/media-review/qualify_viewer.py --review <native-review.json>
python -B scripts/media-review/qualify_media.py --viewer --foam
python -B scripts/media-review/qualify_comparison.py --viewer --foam-derivative <qualified-foam.mp4>
```

The fixture suite tests B-frames, fractional rates, variable timestamps, numbered
frames, seeking, crops, known changed bounds, unequal coverage, bad inputs, source
hash rejection, Unicode paths and structured findings. The viewer scripts retain
actual command replies and annotation round-trips. They do not declare continuous
appearance acceptance. No new Factorio capture, Blender render or full QC is needed.
See [recorded qualification](QUALIFICATION.md) for the installed build, exercised
features, retained evidence and explicit remaining appearance boundaries.

Implementation references: [scripted control](https://aswf-openrv.readthedocs.io/en/latest/rv-manuals/rv-user-manual/rv-user-manual-chapter-eighteen.html),
[source groups and EDL](https://aswf-openrv.readthedocs.io/en/latest/rv-manuals/rv-reference-manual/rv-reference-manual-chapter-two.html),
[retime and source properties](https://aswf-openrv.readthedocs.io/en/latest/rv-manuals/rv-reference-manual/rv-reference-manual-chapter-sixteen.html).
