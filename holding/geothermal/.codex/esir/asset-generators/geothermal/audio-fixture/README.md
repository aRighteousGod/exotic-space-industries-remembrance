# Geothermal native audio review

## Contract

Private, pinned Factorio 2.1.24 fixture for the three existing Graphics 7 sounds
and the inherited geothermal/Bloom presentation sounds.
It does not generate audio, change shipping prototypes or touch a user's save.
The helper owns its sole dispatcher and isolated audition surface. Start is
explicit; both the sound requests and factory are initially stopped.

Rumble and pulse use the actual registered sound prototypes and native spatial
mixer. Their fixture periods are 300 and 360 ticks. One, two and three simultaneous
requests exercise the configured two-voice aggregation cap, but source requests
are not a measurement of audible voice count. Gain 1/0.5/0 applies only to ambient
requests. These controls do not change the global effects setting or establish
production incident/colony admission, cadence or settings behavior.

Bloom death kills the actual root body with `die`, retaining its shipped death
explosion, particles and enemy-category collapse sound. Its gain stays authored.
Factory masking uses three actual assembling-machine-3 bodies crafting the
current iron-gear-wheel recipe, with native working sounds and supplied inputs.
The private force enables that recipe explicitly, and a substation plus silent
electric-energy-interface supplies a real network. Assigning energy directly to
unconnected assemblers did not produce anything in the first actual native run;
that failed receipt remains failed. Native product counters must advance in the automated fixture check.
Each assembler must advance its own counter; an aggregate cannot hide an idle one.

## Entity presentation

Entity mode reuses the actual registered encyclopedia init/update strings on an
isolated world surface. It is an audible world presentation, not the actual
Factoriopedia GUI. Select any of the 31 canonical bodies. Start supplies the
shipped scene; Stop removes the attack target and stops inputs/working activity,
allowing native sound tails and turret folding. Restart restores the target.
Native death calls the selected body's `die`, including both a creature's
inherited body death sound and its custom collapse explosion. Reset replaces the
scene after moving listeners safely back to the ambient surface. Open/close
uses the real entity GUI for machines, generators and the purge turret. Bodies
without an ordinary entity GUI have an explicit not-applicable result.

The review scene owns its directly created rig worker by exact entity reference.
Native death removes that worker immediately; the existing review tick also
retires it after external death or silent destruction. Cleanup is idempotent and
never searches for replacement or nearby helpers after the body has died.
Production rigs have a separate installation owner and retain their existing
removal handlers. Native regression covers all four lance facings plus the three
other rig families: review-button death, external death and silent destruction;
production death, mining, raised destruction and object-destroyed fallback.
An unrelated helper must survive scene cleanup. These are entity-lifecycle
checks, not new renders or an audible-sound acceptance result.

The final interaction review adds native player repair and mining for the Sterile
Barrier. Select it in Entity presentation, then use Repair barrier or Mine barrier;
Reset entity restores a mined body. The buttons set the real character's cursor,
selection and repair/mining state, not direct completion. Native repaired/mined
events and increased health attest the actions. Stop interaction cancels them.
Damage / hit effect applies nonlethal native damage to the selected live body.
The thirteenth automated case requires actual repair and mining events.
Hit into water creates the selected body's exact inherited hit effect on a small
water patch and moves the listener near it. This exposes conditional particle
landing sounds; it does not model the ordinary damage-filter cadence. The native
case also requires this effect to spawn successfully. Wall/rock debris has a
vanilla splash on water, so those effects must not be labelled wholly silent.

The data audit also retains full final prototypes reachable through the four
inherited hit effects, including particles and landing effects, plus final organ
minability. Graph completeness and actual audio content are audited separately;
an explosion without its own sound is insufficient evidence of silence.
The initial R4 graph collector omitted `particle-source`; its native13cases passed
but its final graph audit failed on `blood-fountain-hit-spray`. Preserve that run
as failed. The corrected collector includes particle sources and their `particle`
reference, in addition to directly created particles.

Five additional automated cases check purge startup/firing/stop/restart damage,
exchanger output, loaded binary turbine generation, and both mobile Bloom units'
native movement, attack damage and death. Each case lasts 720 ticks; machine
scenes stop at 480 and restart at 600; mobile units die at 600. These assertions
also require at least 60 idle samples after a 60-tick settling interval, with no
output changes, generation or shooting target as applicable, followed by resumed
crafting progress/generation/damage. They prove native activity, not audible
silence, timbre or acceptance.
Scene update functions are compiled locally and rebuilt after load. Persistent
state contains native objects and counters, never functions. The ambient factory
masking controls remain on the separate ambient surface.

Final data records every canonical body's sound fields and damage effect.
`audio-family-coverage.json` groups identical resolved definitions for a bounded
listening checklist. Listen to each applicable distinct family using a
representative, retaining any mixed body/explosion death layers. Mark silent
visual hit effects and bodies without entity GUIs explicitly, with their field
evidence. A shared filename alone is insufficient if volume, variation, category,
aggregation or another resolved sound field differs.

The private client enables environment and game effects audio. Music and world
ambient noise are muted for a reproducible first pass; changes made through its
sound settings stay in the private config. No system-volume setting is changed.
Near/far/left/right move the real character/listener. Stop prevents new requests;
already playing ambient tails can last six seconds. Allow tails to finish between
comparisons. Gain zero intentionally leaves unrelated factory and death sounds.

## Execution

The three shipped custom clips can first be reviewed without starting Factorio:

```powershell
python -B .codex/esir/asset-generators/geothermal/review-sounds.py --output output/geothermal-audio-review
```

Open the generated `audition.html` for isolated listening. It embeds the exact
shipping OGGs and offers loop controls for rumble and pulse. `sound-analysis.json`
records numerical checks and hashes, leaving listening unverified. Record a human
verdict separately; isolated approval does not cover native spatial mixing,
factory masking, entity activity or inherited sound families below.

The November 16 listening review requested a more discernible geological rumble
and a less cardboard-like collapse. The staged `r2` synthesis revision changes
those two clips only; retain the existing pulse Ogg exactly. It adds low-mid
rumble texture and a layered pressure/tissue/liquid collapse. The legacy synthesis
path remains available for replay. Generate revisions outside shipping folders:

```powershell
python -B .codex/esir/asset-generators/geothermal/generate-sounds.py <fresh-staging-folder> --revision r2
```

Copy the hash-verified unchanged pulse into that staging folder, then build an
isolated comparison using `review-sounds.py --sound-root <staging-folder>
--compare-to <retained-originals-folder> --max-rms 0.11 --output <review-folder>`.
The explicit RMS ceiling accommodates the revised rumble's 0.100 target; the
decoded peak ceiling stays 0.35. No native volume setting changes. Original and
candidate players are mutually exclusive. Check exact embedded hashes and retain
the listening verdict separately before promotion or native mixing review.

The user accepted the R2 collapse in isolation and subsequently accepted both
unchanged Mantle Pulse and Collapse R2 for in-game volume, presence and factory
mixing in native run `e87b6369d82b4168aed87c7859e0f6c7`. The exact answer and
hash bindings are in `audio-native-r2/human-acceptance.json` in the completion
dossier. Inherited sound families remain a separate review. Freeze the collapse Ogg
(`305ebf74da6055b3ec6252f6215639374cf218e2621d316274b5fd6576fbbb18`). R2 rumble
was too steady; R3's pitched growl and regular vibration sounded mechanical.
The current `--revision r4` generates only the rumble, using broad noise layers
and irregular smooth pressure/texture contours without pitched carriers or
rhythmic gating. Copy the accepted collapse and unchanged pulse into its fresh
staging folder, and compare against the previous staged revision using
`--compare-label 'Previous revision'`. The user deferred R4 and requested a
reminder. That reminder was answered: keep rumble deferred and review the other
sounds. Disable rumble in the private listening session with `--defer-rumble`;
do not reopen its comparison without new direction. R4 remains unaccepted; neither
source periodicity nor numerical checks establish its sound character.

Run only when the sequential native/render lane is free:

```powershell
python -B .codex/esir/asset-generators/geothermal/audio-fixture/run.py stage --defer-rumble --collapse-candidate output/geothermal-completion-r1/audio-revision-r2/mantle-collapse.ogg --collapse-sha256 305ebf74da6055b3ec6252f6215639374cf218e2621d316274b5fd6576fbbb18
python -B .codex/esir/asset-generators/geothermal/audio-fixture/run.py test --context <audio-context.json>
python -B .codex/esir/asset-generators/geothermal/audio-fixture/run.py launch --context <audio-context.json>
```

`stage` registers and pins a separate managed copy. `test` checks exact final-data
sound fields, native requests, death calls, actual factory output and five entity
presentation cases plus native player repair/mining (13 cases total), then creates
the stopped seed save. `launch` requires those checks and opens audio enabled.
The optional collapse candidate requires an exact SHA-256 before allocation and
is copied exclusively into the private helper. All nine death routes use that
copy with unchanged authored volume/category and native unit death layers.
The shared Graphics 7 pack is never modified. Without a candidate, shipping media
remain the default. Candidate and deferral options are fixed when staging.
Deferred rumble disables both rumble selectors, defaults to stopped Mantle Pulse,
and guards emission independently of the GUI. Silent automated request cases
retain their full coverage. The interactive player uses private cheat mode to
suppress the dependency welcome; this fixture does not handcraft anything.
The record pins enabled mods, settings bytes, copied sources and shipped OGGs.
Only first creation of an absent settings file is accepted, through the shared
native default-settings attestation. The test and seed must report identical
active mod versions and startup/global settings; selection changes fail launch.
Full configs before/after tests, at every launch and at close are retained. Native
UI/audio preference changes are allowed between listening launches while the
path and mod-selection contracts stay fixed.
Closing checks the normalized source/selection contract again after the client
exits, so a last-session change cannot bypass the launch check. Controls append native-tick events
to a JSONL transcript as well as updating the current snapshot. Native ticks and
host launch-to-close time do not prove attended listening duration; the reviewer
must report the actual interval and verdict separately.
After quitting the listening client, `close` closes its run while retaining the
pinned evidence. No automated result records human listening acceptance.

When rumble is admitted, listen to isolated rumble and pulse for distinguishability, low-frequency
pressure, harshness and repetition; then compare one/two/three sources, gain 0.5,
gain zero, and all four listener positions. Repeat with the factory active and
listen to the native collapse transient. Finish with at least one continuous
minute of both ambient sounds plus factory activity. While rumble is deferred,
perform these comparisons with Mantle Pulse alone and record the combined-ambient
check as deferred. Record actual controls,
duration, subjective result and any requested change in the completion dossier.
Then review purge starting, sustained fire, stopping, folding and restart;
processor and loaded turbine working/idle; real entity open/close; and both
creatures' movement, attack and layered death. Resolve any additional distinct
sound families from the generated coverage record through the scene selector.
Waveform analysis, headless tests and screenshots cannot establish timbre,
fatigue, audible mixing or user acceptance. This fixture is not a whole-factory
load benchmark or production ecology test. Representative family acceptance must
be recorded explicitly; neither automation nor an unvisited selector entry
establishes acceptance.
