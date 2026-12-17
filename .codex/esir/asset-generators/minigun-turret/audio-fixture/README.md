<a id="contract"></a>
# Native minigun audio comparison

**Active configuration: pre-cyclic one-shot playback, restored at the user's
request on 2026-11-14.** The scene opens stopped with **Reimagined: reduced overlap**
selected: volume .56, max_count 6, newest priority, removal enabled (updated at the
user's request on 2026-11-15). The original
four choices remain; cyclic choices and their prototype wiring have been removed
from the active fixture. Existing recordings, masters and cyclic investigation
artifacts are retained for history. No cyclic investigation or fallback is active.

Restoration validation on Factorio 2.1.24 passed 84 native phases at tick 16200,
final-data sound/presentation parity, matching minigun ammunition use at 1/4/8
turrets, and unchanged-code save/reload. All four reimagined recordings and the
remaster retain their pre-cyclic hashes. Focused strict static checks passed in
run `21a92ffe0da8479da40b6d0984360fb3`. That restoration's native input identity was
`92682ab337c0f03a9f31f177e694a6818bfae4695de40ca43bec1f3fcb1f54b0`.

The 2026-11-15 .56 / 6 tuning passed the same 84 native phases, sound/presentation
audit and save/reload under input
`133c5c2edb2de14ddbea11087c980b36b74a59da91d7ed2baa20cb9697853ee5`;
strict static run `fd8f955ff1374368857fa4e18d66cbab` passed. The managed live-source
check reported a changed `prototypes/geothermal-purge.lua` outside this task. Every
tested private main-source hash still matched its manifest. This receipt and replay
therefore cover the retained private audio snapshot, not the newer live repository.
All recordings retain their prior hashes. Detailed evidence is
`tuning-validation.json` in the current replay context's evidence directory.

Private audition helper, staged through the current managed native-test adapter.
No production prototype, user mod directory, game save or sound asset is modified.
The helper owns its own control dispatcher and bounded storage state. Draft clones
inherit the finalized ESIR minigun, including graphics, death and hit presentation;
only the selected firing sound fields change. Production conceptual models remain unchanged.

The four choices are the base gun turret, current ESIR minigun, original remaster,
and reimagined stereo (four report variations).
Reimagined one-shot files are newly synthesized single
reports, 44.1 kHz stereo, Vorbis nominal 160 kb/s, with 24-bit WAV masters. Vanilla
recordings supply duration and level references only. Matching their technical
format does not establish equal perceptual quality.

All minigun choices preserve native cooldown and range attenuation. The current
minigun and remaster retain original volume and aggregation. The reimagined
candidate uses the selected reduced-overlap profile: volume 0.56, max_count 6,
priority newest, remove true, count_already_playing true, progress_threshold 1.
No script plays the firing audio. Actual turret attacks
consume standard firearm ammunition. A separate unresearched force removes combat
research bonuses. The fixture refills ammunition and electrical buffers; targets
are indestructible and have no damaged-trigger effects. There is no target death
noise. Private wall targets are military targets so native AI can reacquire them
after folding; scripts do not continuously force a shooting target. Private
configuration mutes music and ambience. This is a controlled
comparison, not a recreation of the mix of an arbitrary combat save.

The panel selects a sound, starts/stops fire, cycles all choices, switches between
one/four/eight turrets, and moves the listener between 8 and 32 tiles behind the firing
line. Zoom starts at 1. Cycling plays six seconds then waits two seconds for tails.
The listener uses a normal invulnerable character on the audition surface. A
one-time correction after player creation exits any freeplay intro that replaced
the controller; readiness evidence records controller, character and position.
The native validation executes every choice at all three turret counts, records
ammo consumption, and checks equal minigun cadence over the last three seconds of
each firing window. It audits final-data parity outside the selected sound fields,
including full inherited presentation. GUI operation and listening remain separate.
The selected reimagined sound also receives the transition and save/reload checks.

## Retired cyclic experiment

The following cyclic contract and dated receipts describe the retired experiment,
not the active fixture. Generated drafts and diagnostic tools remain available as
historical work; `run.py` no longer generates, wires or selects cyclic sounds.

### Original cyclic playback contract

The two cyclic clones remove the projectile per-shot sound and use native
`attack_parameters.cyclic_sound` begin/middle/end sounds. Preparing and folding
audio is inherited unchanged; firing edges add no mechanical spin effect or delay.
Each original synthesized candidate has a 60 ms onset, two-second periodic sustain,
and 120 ms release, in stereo 44.1 kHz / nominal 160 kb/s Vorbis with 24-bit WAV
masters. Smooth and rotary share the bass body, with respective .15/.65 modulation
depths at 60 Hz. Their pulse envelopes remain above zero. Generation checks encoded
duration, clipping, mono compatibility, decoded seam steps, and matched sustain RMS
within .5 dB; offline join assemblies are review artifacts, not engine evidence.

All three stages use volume .525, weapon category, inherited audible distance, and
aggregation max_count 4, closest priority, remove false, count_already_playing true,
progress_threshold 1, volume_reduction_rate 2. This attenuates excess sound instances;
it is not a four-voice cap or a guarantee of continuous native playback.

`cases.json` owns choices, turret counts and phase durations. `run.py` derives native
case lists and deadlines from it and passes them through the identity-bound config.
The existing helper dispatcher owns a bounded sequence in `storage.audio_review`;
there is no production runtime module, playback controller, polling for firing, or
new production blueprint contract. The GUI's Transition sequence runs the selected
choice/count through short bursts, ten-second sustain, retargeting, target loss and
range loss, ammunition/power starvation and recovery, staggered starts, then removal.
Refill and power supply are explicitly suspended during the corresponding phases.
It ends stopped. Native transition cases cover both cyclic candidates at all counts.
Assertions check actual ammunition consumption in the settled half of each phase;
short bursts are observations because preparation can consume their entire duration.
These assertions cannot detect an audible gap, click or sound playing after firing.

Test-scenario execution suppresses saves. After the native matrix, a private server
bound only to loopback loads the stopped seed, fires the selected default candidate,
and saves one checkpoint. The runner verifies save completion and ZIP integrity,
terminates its owned producer, then reloads unchanged helper bytes to check continued
firing. The Save checkpoint button creates the private save
`_autosave-audio-review-manual-checkpoint`; use Factorio's load menu to audition its audio
resume behavior. This is separate from headless save/reload assertions.

Keep cyclic feasibility explicitly pending until audio-enabled review establishes
that the engine sustains the cycle across shots and stops it appropriately. If it
restarts per shot, gaps at joins, or persists after stopping, reject that behavior
without changing combat timing or silently adding a scripted fallback.

## Run

Python dependencies are numpy, imageio-ffmpeg and soundfile (libsndfile). The latter
is required for sample-accurate short Vorbis decoding: FFmpeg can emit block padding
or omit 128 samples on these clips. No samples are trimmed or padded to pass checks.
Dependencies can be installed privately under the run evidence's `python/` directory;
the runner adds that directory to its import path during asset preparation.

```powershell
python .codex/esir/asset-generators/minigun-turret/audio-fixture/run.py stage
# Use the returned context path for all subsequent commands.
python .codex/esir/asset-generators/minigun-turret/audio-fixture/run.py test --context <audio-context.json>
python .codex/esir/asset-generators/minigun-turret/audio-fixture/run.py launch --context <audio-context.json>
python .codex/esir/asset-generators/minigun-turret/audio-fixture/run.py close --context <audio-context.json>
```

Stage pins the managed run for review. Test requires fresh native completion;
zero exit at a tick limit is insufficient. Launch deliberately enables audio and
opens a visible client, starting stopped. Do not close the managed staging run
while a replay view is still needed: completion releases the mod view even when
evidence is pinned. Quit the client before close or retention work. Never edit
the immutable dependency/media links in the view. The generator and Lua sources
here are the durable reproduction inputs; managed paths are local evidence only.

The remaster input is the preceding retained draft at
`output/minigun-audio-review-20261111/original-remaster.ogg`.

## Verified native baseline

The 2026-11-11 Factorio 2.1.24 run completed at tick 1920 with four passing
one-turret cases. In each final 180-tick observation window, the gun turret
consumed 30 rounds and all three miniguns consumed 180 rounds. Thus the observed
rates were 10 and 60 rounds/second in this exact profile. Do not substitute the
nominal `60 / 0.25` cooldown calculation for this measured behavior. Final-data
checks confirmed that both candidate clones changed only the sound variations.
Encoded files passed decoding and clipping checks. Human listening approval,
multi-turret mix evaluation and manual near/far comparison remain separate.

Machine-local replay context:
`.factorio-qc/managed/6fabb7401f1341dd996dcd739d9e9374/audio-context.json`.

## Cyclic automation evidence (2026-11-14)

Managed run `aa2ce6d21c624601afd8259e16005a5e`, Factorio 2.1.24:
156 native phase checks passed at tick 29520 (18 steady comparison cases plus
six transition sequences). All five minigun choices consumed the same ammunition
at each count: 180, 720 and 1440 rounds per 180 ticks for one, four and eight turrets.
Final-data checks passed for the selected sound fields and inherited presentation.
The private server produced a verified firing checkpoint; an unchanged-code reload
continued firing and passed. This does not establish multiplayer or audio acceptance.

Encoded cyclic sustains differ by .023 dB RMS. Sample counts, decoded joins,
headroom and mono compatibility checks passed using libsndfile 1.2.2. Generated
masters, decoded join-review assemblies, reports and exact hashes are retained under
the managed evidence's `audio/` directory. Earlier failed fixture attempts remain
separate historical evidence. Current replay context:
`.factorio-qc/managed/aa2ce6d21c624601afd8259e16005a5e/audio-context.json`.

Actual playback continuity, transition comfort and the preferred tonal candidate
remain separate from these headless results. The first interactive review reported
silent cyclic candidates. The desktop-control native pipe was unavailable, so the
follow-up diagnostic advances its own native phases without desktop input.
`capture_loopback.py` is an optional playback-only recording aid (PyAudioWPatch);
it never selects a microphone, and other audio applications can contaminate captures.

`probe_cyclic.py` stages an isolated comparison of direct playback, projectile
cyclic playback with/without aggregation, and harmless stream cyclic playback
with/without aggregation. It records actual ammunition/fluid consumption, listener
state, phase times, audio hashes and a playback-only capture. Pass the review
context, `-` for a new diagnostic run, `0` or `1` for Environment volume, then
`character` for the corrected listener and optionally `esir` to clone the actual
ESIR minigun instead of the vanilla gun turret. Existing diagnostic contexts can
be reused only after retaining the preceding trial's evidence.

`analyze_playback.py <evidence> <sustain.ogg>` matches the recorded texture against
the exact sustain waveform. Nonzero RMS alone is insufficient: bullet impacts or
short firing edges can be audible while the sustain never plays. Compare matching
scores with direct playback in the same capture, not an uncalibrated threshold.
These probes terminate only their own diagnostic client. The ordinary review
fixture and all shipping prototypes remain independent.

Use `run.py prepare --reuse-audio --context <audio-context.json>` when changing
fixture code only. This verifies every existing audio hash before retaining the
same bytes; native receipts must then be refreshed for the updated input identity.

## Implementation sources

- [Control and native observation](control.lua)
- [Private final-data clones](data-final-fixes.lua)
- [Managed stage and replay](run.py)
- [Reimagined audio generator](../build_audio_v2.py)
- [Cyclic audio generator](../build_audio_cyclic.py)
- [Comparison and transition case definitions](cases.json)
- [Optional Windows playback capture](capture_loopback.py)
- [Isolated native playback diagnostic](probe_cyclic.py)
- [Sustain waveform matching](analyze_playback.py)
