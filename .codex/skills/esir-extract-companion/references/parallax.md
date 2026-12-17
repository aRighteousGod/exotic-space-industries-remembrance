# Two ESIR companion contracts

Paths starting with `../` in code spans are relative to the ESIR checkout. Check the live sources before reusing an interface or dependency version.

## PARALLAX owns radar behavior and ESIR owns when its radars run

| Stage | Where to look | What crosses the boundary |
|---|---|---|
| Settings | [ESIR settings](../../../../exotic-space-industries-remembrance/settings.lua), sibling `parallax-radar/lib/settings.lua` under `../parallax-radar/` | ESIR calls `disable_standalone()`. Other consumers can suppress either stock chassis or all runtime scripting. A fleet or chassis can also opt out of scripting in its own registration. |
| Data | [ESIR radar registration](../../../../exotic-space-industries-remembrance/prototypes/sweeping-radar.lua) | ESIR calls `api.new("exotic-space-industries-remembrance","ei","external")` and `api.register(fleet)`. The companion owns the radar, GUI and circuit definitions. ESIR supplies age-specific recipes and research and keeps its `ei-*` IDs. Standalone uses `parallax-*` IDs. |
| Runtime | [ESIR dispatcher](../../../../exotic-space-industries-remembrance/control.lua), [radar adapter](../../../../exotic-space-industries-remembrance/scripts/control/sweeping-radar.lua), sibling `parallax-radar/control.lua` | The dispatcher passes `ei_maxEntityUpdates` to the adapter. The adapter calls `step` with `script.mod_name`, `event.tick` and that allowance. It mirrors status into ESIR's scheduler. PARALLAX owns the scan, GUI and wire behavior. |
| Save handoff | [Runtime adapter](../../../../exotic-space-industries-remembrance/scripts/control/sweeping-radar.lua), [prototype migrations](../../../../exotic-space-industries-remembrance/migrations/parallax-radar.json), sibling `parallax-radar/lib/transfer.lua` | ESIR waits for registration, retires legacy GUI handles, encodes its old storage, calls `initialize`, then clears the old storage after acknowledgment. Fleet adoption, old tag names, signal aliases and native renames handle inbound standalone saves. |

The allowance counts **distinct radar chassis serviced that tick**. PARALLAX guards against a second step for the same fleet and tick. Skipped calls create no catch-up debt. GUI viewers and scan jobs have separate limits. Preserving the host's throttle required tracing the actual caller as well as the companion's inner loop. The [radar blueprint](../../../esir/blueprints/sweeping-radar.md) records the contract.

To see a second consumer, open `../parallax-radar/tests/parallax-fixture/data.lua`. It creates a differently named radar, binds an existing body and placing item, disables runtime for another chassis and supplies its own research ID. Its scenario tests the registered fleet via the public interface. For the transition case, `../parallax-radar/tests/parallax-transition/scenarios/transition/control.lua` captures a paid observation alongside a wired entity, ghost, tagged blueprint, research and inventory. Use the sibling README for the capture/reload commands. Exercise the pre-extraction ESIR save and the standalone save separately since their original state owners differ.

For development wiring, trace the [ESIR suite](../../../../scripts/qc/parallax-radar/native-suite.lua), [local source configuration](../../../esir/factorio-development.json), [PowerShell staging](../../../../scripts/esir-qc-version-staging.ps1) and [native runner inputs](../../../../scripts/qc/native-tests/source_inputs.py). Check that each runner actually stages the intended source or ZIP.

## SALVO returns data-stage components

Replay the same audit with the public mod ID. Then follow the import alias in the [ESIR magazine definitions](../../../../exotic-space-industries-remembrance/prototypes/computer-age/exotic-magazines.lua).

```powershell
python -B .codex/skills/esir-extract-companion/scripts/audit.py --repo . --term salvo-projectile-effects --companion ../salvo-projectile-effects
```

ESIR imports `__salvo-projectile-effects__.lib.graphics` and calls `salvo.register(family, {components={"magazine_picture"}})` for the picture used on its own ammunition. A different mod can request flight or impact effects with the same API. This integration ends when the caller attaches the returned values to its prototypes.

The sibling fixture `../salvo-projectile-effects/tests/salvo-consumer/data.lua` requests individual components, verifies that repeated registrations return independent tables, creates a projectile and checks that vanilla ammunition still matches its snapshot. According to SALVO's packaged README, switching to library-only removes its standalone magazine stacks from inventories and turrets. Decide the save promise for the feature being extracted before choosing the migration machinery.
