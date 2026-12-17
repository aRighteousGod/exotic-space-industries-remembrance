# Arrival rituals: production sources

See [delivery files, measured costs and qualification evidence](DELIVERY.md) for
the current production run, and [rollback instructions](ROLLBACK.md) for reversal.

Graphics 8 contains the current 60 FPS arrivals. The Witness Engine runs for
336 frames (5.6 seconds), and the Palimpsest and the Black Suture each run for
288 frames (4.8 seconds).

The original production run described below used 288 frames for all three
arrivals. Frame `f` is authored at `(f-1)/60` seconds.
The first and final image are intentionally empty. The five phases are defined
in `timeline.json`; deliberate short Palimpsest holds affect its cavities while
other scene components continue moving.

`simulate.py` uses the licensed NeXus beta 3 engine in Blender 5.3's normal event
loop. `start(variant, fresh_output)` creates its own scene, records a native cache,
then exports all 288 poses in playback mode. The native recorder suppresses render
geometry; an empty evaluated object during recording is not a successful export.
Public particle attributes, IDs, transforms, mesh connectivity and persistent VDB
grids are retained beside each frame's SHA-256 manifest. `native-source.blend`
retains the editable native setup. No extension binaries or licensed bundle content
are included in shipped media.

`geometry.py` authors the machinery, fractures, cavities, membrane folds and
stitching as editable Python geometry. `render.py` combines this with exported
NeXus geometry in clean Blender without NeXus. It copies the original Factorio
preset's camera projection, world, color management and baked-light suns. Ground,
rear, foreground and luminous layers use the same origin, camera and frame clock.
The displaced shadow is an authored illusion, with no terrain modification.

```powershell
# In Blender MCP, import simulate and call start once per variant, sequentially.
# After complete cache + playback export, run clean workers, sequentially:
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' `
  --background --factory-startup --threads 14 `
  --python .codex/esir/asset-generators/arrival-effects/render.py -- `
  --variant witness-engine --simulation output/arrival-effects/production-v1/sim-witness-v2 `
  --output output/arrival-effects/production-v1/renders/witness-engine --samples 32

python .codex/esir/asset-generators/arrival-effects/generate_audio.py `
  --style dark --output output/arrival-effects/production-v1/audio-dark-v2
python .codex/esir/asset-generators/arrival-effects/pack.py `
  --renders output/arrival-effects/production-v1/renders `
  --output output/arrival-effects/production-v1/packed
python -B .codex/esir/asset-generators/arrival-effects/verify_pack.py `
  --renders output/arrival-effects/production-v1/renders `
  --packed output/arrival-effects/production-v1/packed
```

Use a fresh output directory for each revision. GPU-only Cycles, disabled CPU
co-rendering, at most 14 CPU workers, Below Normal priority, an affinity limit and
1 GiB physical free-VRAM headroom are enforced by the existing shared helpers.
No saved manual preferences are changed. GPU jobs are serialized with the shared
OS lock. Use the process's lower existing limit when launching with fewer workers.

`generate_audio.py` uses original seeded oscillators and filtered noise. It retains
four editable WAV stems and a lossless 48 kHz mono master per variant, then encodes
Vorbis cues. Its RMS, peaks, duration, byte count and hashes are recorded. The
overlap file is review material, not proof that arbitrary coincident arrivals can
never clip. Auditioning and native mixing checks remain separate acceptance steps.
The user rejected the first bright, metallic pass and selected the substantially
darker `audio-dark-v2` direction after listening. This is the shipping selection;
the original pass remains staging evidence only. `--style original` reproduces it.

`pack.py` verifies complete source-frame inventories, checks alpha margins,
spatially downsamples from 64 to 32 pixels per tile, crops each layer consistently
over its lifetime and trims only empty leading/trailing frames. It does not remove,
duplicate or retime nonempty frames. Multiple atlas stripes preserve row-major
order. The generated runtime manifest retains trim offsets; native playback uses
one authored frame per simulation tick. Package and decoded RGBA costs include
atlas padding. Animated WebP review durations alternate 16/17 ms and total 4800 ms.
Factorio limits individual animation prototypes to 255 frames. Longer layers are
split into adjacent timed segments; the complete master still plays for 288 ticks.
The exact-engine rendered calibration found that negative animation offsets are
ignored even though their getters retain the supplied values. Playback uses
`(-absolute_segment_start - 1) % segment_frame_count`; the minus one aligns the
first displayed frame after its callback tick. The same formula restores a lost
handle without restarting its authored sequence. The base-only `clock_probe.py`
retains rendered comparisons at four different start times; full artwork review
also checks the 255/33-frame segment handoff in every terrain/lighting context.

Arrival records also retain each character's native unit number. A native load
transition can invalidate its saved `LuaEntity` reference while the player's live
character still has that same unit number. Validation rebinds the live reference
without rerolling or restarting the sequence; a different unit remains a new
character arrival. The retained reload diagnostic and dedicated regression case
cover this distinction separately from animation frame-clock checks.

`discord_export.py --renders <render-root> --output <fresh-preview-folder>` creates
one full-resolution 672-square animated WebP per ritual. It tries lossless first,
then chooses the highest passing quality below 9,750,000 bytes, preserving all
288 frames and the exact 4800 ms duration. It verifies the encoded timing and
records actual bytes, hashes and quality. Files already below the limit at maximum
quality are retained without artificial padding. WebP carries no audio; the
selected OGG cues remain separate.
`av_preview.py --renders <render-root> --audio <selected-audio-folder> --output
<preview-folder>` also produces synchronized MP4 review copies. It preserves 288
video frames at 60 FPS and verifies the decoded duration. These are staging media;
the game uses the original OGG cues and lossless PNG atlases.
Use `--fast` for timely review: it starts at lossy quality 100 with encoding method
4, then checks 99/98 before searching lower qualities only if necessary. Witness's
full-resolution share file uses quality 98 and 9,198,176 bytes. WebP can merge
consecutive identical empty images; verification checks their combined duration
against the authored clock without inserting artificial pixel changes.

`verify_sources.py` checks native cache inventories and required channels.
`verify_pack.py` decodes every atlas cell and compares it to the corresponding
resized/cropped source frame. Its checks include registration shifts, segment
continuity, trimmed empty frames, hashes and measured memory/PNG costs.

`native_review.py --output <fresh-evidence-folder>` stages a private managed game
profile for the four terrain/lighting contexts. `--benchmark` instead measures a
native graphics run with sixteen overlapping arrivals. `multiplayer.py --output
<fresh-evidence-folder> --engine <licensed-standalone-2.1.24-executable>` stages a
private loopback server and two clients, compares
peer reports, saves during an active arrival and checks continuation after rejoin.
These helpers never modify the user's normal Factorio profile or original saves.
`native_review.py --motion-only --output <fresh-evidence-folder>` captures native
per-frame CSV counters through `--output-perf-stats` while the sixteen-arrival
fixture repeats across the four contexts. It verifies the peak inventory and
completion before closing the managed run. Retain the CSV and report its scene
interval separately from loading rows (the production summary selects the interval
from the first through last positive `sprite-count`). That interval includes scene
creation, autosave and gaps between rituals; it is not an isolated effect-cost
measurement. Keep `cpu-flip`, CPU submission and whole-frame timings distinct.
The separate `--benchmark` saved-frame test chooses its own zooms; report the
actual zoom values from the engine log, never label them as zoom 1.
The multiplayer driver rejects Steam builds because their cloud account identity
overrides the private peer names. The retained production engine receipt identifies
the existing licensed standalone executable and its verified hash. Only private
profiles cache their sprite atlases for the reconnect phase.
Their existence is not a passing result; retain the actual run receipts.
`verify_native.py --source <live-capture-folder> --output <review-sheets>` decodes
the native binary frame-number probe at initial, phase and segment boundaries,
checks the complete 288-frame native capture inventory, and creates four terrain
and lighting contact sheets. The probe tests rendered frames, separately from
native handle-property assertions.
The graphical helper performs this verification before managed closeout and keeps
the contact sheets and decoded checks in its output folder. Managed evidence
retains logs/reports and retires raw screenshot frames; do not assume its evidence
ZIP contains the PNG sequence. Selected native benchmark and multiplayer checkpoint
saves are explicitly retained in their production evidence folders.

After source and atlas verification, `promote.py --packed <complete-pack>
--audio <selected-audio-folder>` copies only the manifest-listed PNGs, three OGG
cues and generated Lua descriptions. It refuses partial variant sets, changed
verified atlases and existing destinations with different bytes. Add the generated
prototype import to `data.lua` before native acceptance. Run the `arrival-effects`
suite with the default profile for shipping media; its `timing-fixture` profile
qualifies diagnostic timing only. Use `qc-targeted -Suite arrival-effects
-TestProfile default -Strict` through `scripts/invoke-esir-dev.ps1`, after reviewing
the matching `qc-quick -PlanOnly` selection. Follow with `qc-test -Suite
arrival-effects -TestProfile timing-fixture` to cover the remaining diagnostic
profile without repeating already-passed final-data and asset checks. Alternatively,
omit `-TestProfile` from targeted QC to run both profiles together.

The final evidence must separately identify source/cache checks, atlas round trips,
native candidate/reload/configuration assertions, rendered appearance, two-client
save/rejoin agreement, sixteen-arrival frame measurements and package dry-run.
No single one of these proves the others. The user's listening approval covers the
darker cue direction; record numerical loudness/overlap checks separately.
See [rollback instructions](ROLLBACK.md) for a scoped reversal that preserves the
worktree's unrelated edits.

`render-batch.ps1 -Resume` preserves completed variants and resumes a validated
contiguous frame prefix. Retained failed-attempt manifests explain interruptions.
The volume renderer explicitly removes orphaned VDB data after each frame; this
prevents persistent native volume allocations from eroding GPU headroom. The
task-owned interactive scene is saved before its idle process is closed for the
remaining render batch.

Production staging is registered under `output/arrival-effects/production-v1`.
Review media, caches, source scenes and audio masters stay outside shipping packs.
Reviewed PNG atlases and OGG cues ship in Graphics 8. Their generated Lua
descriptions ship in the gameplay pack. See that run's evidence for actual qualification;
source availability alone does not establish visual, lifecycle or multiplayer acceptance.
