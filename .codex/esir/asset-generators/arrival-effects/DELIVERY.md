# Arrival rituals delivery

The Witness Engine, Palimpsest and Black Suture each have a one-in-three chance
of appearing. All three play at 60 FPS, reach 12 tiles across and draw over
buildings and the engineer. Players can move while the effect plays at its
original position. The choice, start tick, map-seeded RNG and render handles
persist through saves.

| Arrival | Duration | Peak particles | Graphics 8 atlases |
| --- | ---: | ---: | ---: |
| Witness Engine (Moth Eye) | 336 ticks / 5.6 s | 143,720 | 31 |
| Palimpsest (Ash Inheritance) | 288 ticks / 4.8 s | 64,000 | 59 |
| Black Suture (Returning Vein) | 288 ticks / 4.8 s | 2,160 | 13 |

The Moth Eye's upper and lower lids carry 17,760 and 29,400 particles at peak.
The whole globe seats behind the purple banks as they close. The extended sound
carries through the stare before the lids turn into a grin and its teeth disperse.
[Moth Eye Ultra film](../../../../output/arrival-effects/moth-eye-128000/whole-globe-r13/review/ultra/moth-eye-whole-globe-ultra.mp4) · [Lid comparison](../../../../output/arrival-effects/moth-eye-128000/whole-globe-r13/review/whole-eye-before-after/r12-r13-day.png) · [Atlas verification](../../../../output/arrival-effects/moth-eye-128000/whole-globe-r13/packed/roundtrip-verification.json) · [Ash and Vein share files](../../../../output/arrival-effects/ash-inheritance-64000/DELIVERY.md)

Factorio 2.1.25 captured all 336 Moth Eye poses in daylight and at night,
both standing and walking past the machinery. The share video pairs the
daylight capture with the selected sound cue.
[In-game video](../../../../output/arrival-effects/moth-eye-128000/whole-globe-r13/share/moth-eye-whole-globe-native.mp4) · [In-game WebP, 9,995,872 bytes](../../../../output/arrival-effects/moth-eye-128000/whole-globe-r13/share/moth-eye.webp) · [Native capture receipt](../../../../output/arrival-effects/moth-eye-128000/whole-globe-r13/native-final-r01/result.json)

## Graphics 8 package

Graphics 8 version 1.0.0 owns all 103 arrival atlases and all three positional
sound cues. The gameplay mod defines the animations and their timing. Two
lossless PNG compression passes reduced the ZIP from 299,703,990 bytes to
281,350,340 bytes (268.32 MiB). A 250 MiB upload target would require another
19,206,340 bytes of savings.

All 16-bit RGBA samples, PNG color metadata, frame layouts and sound files
match the approved Ultra delivery. The package inventory covers all 111 entries.
Factorio 2.1.25 loaded the sprites from the release ZIP in a graphical test.
[Native archive check](../../../../output/arrival-effects/graphics8-lossless/zip-smoke-final/result.json)

[Graphics 8 ZIP](../../../../output/arrival-effects/graphics8-lossless/final/exotic-space-industries-remembrance-graphics-8_1.0.0.zip) · [Size and integrity report](../../../../output/arrival-effects/graphics8-lossless/size-report.json) · [Current installation inventory](../../../../output/arrival-effects/graphics8-lossless/zopfli/promotion.json)

## Original production run

The original set used 43 PNG atlases and three OGG cues in Graphics 6, plus
the arrival runtime module and generated prototype/manifest descriptions.
The following sections document that run under main-mod version 1.4.04.
The user approved the darker second audio pass after listening. Ash and Vein
retain those cues. Moth Eye's cue was extended alongside its stare.

## Share files

All links below are relative to this repository. WebPs are silent, 672 × 672,
and exactly 4,800 ms. Their authored cadence is 60 FPS, represented by alternating
16/17 ms WebP durations. Witness's identical final empty images are combined by
the encoder with their duration preserved.

| Ritual | WebP | Bytes | Encoder quality |
|---|---|---:|---:|
| Witness Engine | [Download](../../../../output/arrival-effects/production-v1/discord-share/witness-engine-60fps.webp) | 9,198,176 | 98 |
| Palimpsest | [Download](../../../../output/arrival-effects/production-v1/discord-share/palimpsest-60fps.webp) | 7,571,048 | 100 |
| Black Suture | [Download](../../../../output/arrival-effects/production-v1/discord-share/black-suture-60fps.webp) | 5,742,160 | 100 |

[Synchronized MP4 previews](../../../../output/arrival-effects/production-v1/audiovisual-review/)
include the selected sound cues. Lossless masters and editable stems remain in
`output/arrival-effects/production-v1/audio-dark-v2/`.

## Measured costs

- Shipping PNGs: 40,723,013 bytes; OGG cues: 85,921 bytes.
- Combined shipping media: 40,808,934 bytes, before outer package compression.
- Decoded atlas RGBA: 453,377,224 bytes (432.4 MiB), including padding. This is
  the image-memory estimate, not a measurement of total Factorio VRAM use.
- At most four animation handles and one light per active arrival; the
  sixteen-arrival fixture permits at most 80 owned render objects.
- The renderer used Blender 5.3.0, GTX 1080 OptiX, GPU-only Cycles and no CPU
  co-rendering. Managed workers reserve at least 10% of logical CPUs, rounded up
  (at most 14 of 16), preserve stricter limits, and use Below Normal priority.
  Substantial GPU jobs run sequentially with at least 1 GiB free VRAM headroom.

## Evidence

Canonical evidence lives in
[`production-v1`](../../../../output/arrival-effects/production-v1/).

| Area | Evidence and result |
|---|---|
| Native NeXus sources | `source-verification.json`: 35 checks passed; particle channels, all expected cache frames, fluid meshes and persistent VDBs retained. |
| Atlas transfer | `packed/roundtrip-verification.json`: 10,400 checks passed; every packed frame compared with its source crop, including timing and empty tails. |
| Native appearance and timing | `native-review-v2/acceptance.json` and `native-sheets-v2/native-verification.json`: accepted; 76 rendered frame-clock probes passed, 288 animation frames captured, four terrain/lighting contexts inspected. |
| Final data and assets | `qc-final-targeted.json`: strict scoped static, final-data and asset checks passed. Shipping prototypes and media are unchanged since those checks. |
| Shipping lifecycle | `qc-identity-targeted.json`: candidate, reload and configuration passed after the character-reference fix; 392 / 269 / 269 assertions. |
| Diagnostic timing profile | The same final targeted run passed 536 / 349 / 349 assertions. `combined-native-acceptance-final.json` records all six required cases, no omissions, and 2,164 assertions. Earlier runtime receipts remain historical evidence. |
| Two real local clients | `multiplayer-v4/acceptance.json`: passed; server and both clients agreed, native save/rejoin preserved selections and original clocks, all four layers and the light survived, and owned handles cleaned up. Earlier attempts document the Steam identity issue, missing private save directory, and the now-fixed character-reference regression. |
| Sixteen-arrival graphics cost | `performance-verification.json`: both native runs passed; 16 simultaneous arrivals, 80 owned handles, complete cleanup. Saved-frame timings and normal-view presentation statistics are reported separately below. |
| Package dry-run | `package-dryrun.json`: passed with no warnings or errors; main and Graphics 6 canonical archives verified. Nothing deployed or published. |
| Share files | `discord-share/verification.json`: all three decode successfully, total 4,800 ms each, all below 10,000,000 bytes. |
| Helper syntax and version | `focused-helper-verification.json`: 17 Python files parse; main metadata byte-identical to the task-start copy. |
| Headers and blueprint | `focused-header-blueprint-final.json`: task-owned source headers and reciprocal blueprint contracts passed. Existing unrelated audit findings remain identified separately. |
| Blender MCP restoration | `mcp-restoration.json`: saved task scene reopened in Blender 5.3.0, matching protocol 15, port 9876, telemetry off, viewport returned. GTX 1080 OptiX enabled, CPU device disabled, 14 threads and Below Normal process policy verified. No manual preferences saved. |

The normal-view graphics run used Factorio 2.1.24, a GTX 1080, 1280 x 720,
medium graphics, low video-memory mode, light occlusion, zoom 1 and the CPU reserve.
Its 920 scene samples include repeated rituals across four contexts, scene creation,
the checkpoint autosave and the gaps between rituals. Median CPU frame time was
33.333 ms (about 30 presented FPS), with 32.315 ms median in `cpu-flip`.
The 95th percentile was 33.384 ms; the maximum was 207.583 ms, including setup/save
stalls. CPU render submission averaged 0.220 ms and scene preparation 0.399 ms.
These counters do not isolate the effect's incremental cost or establish 60 FPS
presentation. They show this capture was dominated by presentation waiting.
The separate uncapped saved-frame test averaged 0.824 ms at zoom 0.275 and
0.969 ms at zoom 0.1375, 1,200 samples each. Those engine-selected zooms are
explicitly different from the normal-view test. Native stress runs retained at
least 2.42 GiB free VRAM. The 60 FPS asset cadence does not guarantee the same
rendered frame rate on every machine.

The rendered calibration caught an engine behavior that handle getters alone
missed: negative animation offsets were ignored. The final implementation uses
`(-absolute_segment_start - 1) % segment_frame_count`, including restored handles.
The rejected first native review and its evidence remain explicitly superseded.
The multiplayer checkpoint also exposed a saved character reference becoming
invalid while its native unit number remained unchanged. Records now preserve
that stable identity and refresh the reference without consuming RNG or restarting
playback; genuinely new character units still replace obsolete arrivals.

Native visual review covered grass, sand, industrial clutter, darkness, close
detail, layer registration and disappearance. The assistant could inspect images
and numerical audio evidence; it could not listen to the audio. The user's
listening approval and numerical loudness/overlap checks are separate evidence.
No result here establishes every hardware configuration or sixteen network clients.

See [reproduction instructions](README.md) and [scoped rollback](ROLLBACK.md).
Sources, caches, masters and review media remain outside shipping mod folders.
No full Factorio QC, publication, deployment or version bump is part of this work.
