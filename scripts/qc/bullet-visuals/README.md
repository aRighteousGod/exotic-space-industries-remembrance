# Bullet presentation qualification

The current native suite uses the ESIR Factorio **2.1.25** profile. The adapter
reads the eleven family IDs from the sibling SALVO catalogue, verifies its flight
sheets against the sibling hash manifest, and instruments a private ESIR source
copy. Runtime fixtures consume an identifier-only `bullet-families.lua`.
The earlier staged Regular Final and Factorio 2.1.24 runs remain historical evidence.
The faceted revision replaces the outlined curved wakes with opaque material faces,
straight conventional tracers and distinct angular exotic particles. It retains
the existing 53 atlas names and native playback timing. Option D adds 22 body
atlases, allowing independent body and effect scales. Both use 256-pixel output
with export scale 0.5; startup defaults are 0.75 for bodies and 1 for effects,
with each control accepting 0.25-2. Flight now draws four layers. A rotated shift
keeps straight tracers attached to the resized body's rear; other particles retain
their projectile-centered origin.
Its render/packing review does not establish a fresh native suite result. The user
closed the prior native matrix early, and that incomplete result remains historical.

Run `./.tools/lua-5.4.8/lua54.exe scripts/qc/bullet-visuals/test_scale.lua` from the
repository root for the focused offline scale check. It executes the shipping
configuration and finalizer against small data fixtures at minimum/default/maximum
body/effect scale combinations, both delivery types and all three fidelity modes. It checks layer alignment,
catalogue immutability, Off preservation and unchanged damage/collision fields.
This host-Lua check is separate from Factorio 2.1 engine acceptance.

Six core profiles cover Off/Lean/Standard with Ballistic Divergence enabled and disabled.
Two additional profiles load the exact installed Bullet Trails 0.8.0 archive.
A ninth creates a shared foreign projectile and an unrelated consumer; this proves
private cloning without representing a test of a particular external mod.
Every candidate snapshots the real pre/post finalizer boundary and compares complete
ammo and projectile behavior records, including unrelated ammo, guns, turrets and
combat robots. The only normalized fields are the declared presentation changes.
Native firing covers eleven magazines through submachine guns, gun turrets, Gatling
turrets, handheld miniguns and cars, including rare quality and bullet damage research.
Connected native test players are placed in range of the real
`only_when_visible` condition. The playerless server checkpoint instead verifies
that those cosmetic tracers are suppressed; it never overrides the production flag.
Thirty-three pairs compare actual interception, fragile-blocker penetration and
missed-round expiry against pre-finalizer copies. Their positions, lifetime and
damage must match. These direct native launches supplement the actual weapon tests.
Ordinary reload verifies saved fixture state, a partially consumed magazine and a
projectile saved in flight, then waits for that projectile's payload to arrive.
Functional checkpoint creation uses game speed 16 to advance the same tick-based
cases faster. Graphical review and performance use independent fixtures at speed 1.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite bullet-visuals -PlanOnly
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite bullet-visuals
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-targeted -Suite bullet-visuals -Strict
```

`transitions.py <source-run-id> <off|lean|standard> <true|false>` consumes a retained
checkpoint, verifies its hash, changes the private startup settings and helper
version, and requires an actual configuration-change callback. It checks the
partially consumed magazine and saved projectile under the new settings.

`performance.py off lean standard` stages three independent, fixed-seed scenes:
100 gun turrets and one electric Gatling turret, all firing during warmup. It runs
three 3600-tick headless replays per mode and a separate 1920x1080 graphical replay.
Timing runs take no screenshots. The first 600 headless ticks are discarded;
the graphical report uses the shared native collector's continuous warmed
ten-second interval, retaining outliers and presentation waiting separately from
drawing cost. The camera has an explicit native anchor and world-view zoom limits;
warm/end witnesses require the actual surface, zoom and render mode. An independent
observer verifies fresh marker timing and the native 1920x1080 window.

The `bullet-visuals-review` suite captures actual firing at eight bearings by day
and night, at normal and distant zoom. Its postcheck verifies and explicitly
retains every PNG before managed compaction. `review_media.py` in the asset
generator builds players from those retained originals, not simulated game motion.

This suite does not inherit results from the historical 2.0.77 combat-doctrines
fixture. Startup transitions, actual external-mod overlap, rendered quality and
performance remain separate claims, accepted only by their dedicated receipts.
The real Distant Misfires 2.1 fork requires its exact package; the shared-foreign
profile cannot stand in for it. Final reports must distinguish unavailable checks.

The early three-family pilot is historical: native row
`0b9433a0469042d8bf78d0d96d934f38` passed fifteen firing cases on 2.1.24 before the
remaining families were rendered. Its former `bullet-visuals-pilot` selection is
superseded by the maintained eleven-family suite above; the current export must
not be repacked to three families merely to rerun that historical check.
