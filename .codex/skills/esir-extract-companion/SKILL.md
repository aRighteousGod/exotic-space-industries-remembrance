---
name: esir-extract-companion
description: Assess or extract an ESIR subsystem into a standalone Factorio companion with ESIR as a public API consumer. Use for extraction options, prototype and runtime ownership, old-save handoff, and verification with another overhaul.
---

# Extract an ESIR companion

Start with one question. What would another mod need to use the feature if ESIR were absent? Trace that use from settings through the final prototypes and, where applicable, into a running save.

## Find the boundary

Run the [read-only audit](scripts/audit.py) from the ESIR checkout with Python 3.9+ and `rg` on PATH. Start with the public IDs and repeat `--term` for old names, internal modules or helper prefixes. Supply `--companion` when a sibling exists.

```powershell
python -B .codex/skills/esir-extract-companion/scripts/audit.py --repo . --term sweeping-radar --term phased-array-radar --companion ../parallax-radar
```

The text view shows up to eight files per group. Add `--json` for every location, excerpt and review flag. The audit searches source, locale, named media and maintained ESIR maps. It follows simple same-file Lua import aliases and reports contextual lines in feature-named files and the companion's Lua. Hints identify places to inspect. Read callers and resolve generated IDs, indirect registrations, shared helper imports and mod-qualified asset paths in source. Search asset **consumers** before assigning each file to a pack.

For an options request, present the smallest viable public contract and alternatives that change compatibility, consumer effort or maintenance. Show who owns each affected surface, a concrete second-consumer example and the save impact. End at the choice. For an approved implementation, carry the selected contract through both repositories.

| Decision | What to record |
|---|---|
| Identity and progression | Standalone and existing host entity, item, recipe, technology and signal IDs. Include helpers, tags, unlocks, locale and presentation wherever players or saves reference them. |
| Public data contract | Settings-stage opt-outs and their scope, data-stage registration or binding, which defaults consumers can override, and what the consumer receives. |
| Runtime contract | Actual event receivers, GUI and circuit ownership, persisted state, research inputs, updater caller, work unit and idle behavior. A data-stage-only consumer can stop at registration. |
| Delivery | Owning package for code, assets and licenses, dependency direction, installable roots, development sources and fixtures affected by the move. |

## Implement the selected contract

- Make the companion installable on its own. Give standalone content its own namespace and progression. Have ESIR declare the dependency, retain its established IDs and supply its recipes, unlocks and upgrade technologies through the same public integration another overhaul can use. Keep mod-specific compatibility policy in the consumer where the stage permits.
- Put suppression in the stage that owns the decision. Allow an overhaul to suppress stock content while registering its own definitions. Preserve the player's underlying startup choice when suppression lasts only while the overhaul is installed. Distinguish global, per-consumer and per-prototype switches wherever the contract supports them. Detect duplicate ownership and keep consumer configurations independent. For reusable data-stage effects, returning fresh prototype fragments may be sufficient.
- For stateful features, give each registration a stable owner and route events, settings, GUI actions and wires to its entities. Put reusable behavior and storage in the companion. Keep host telemetry, throttling and cadence in the host adapter. If external stepping is selected, forward the event tick and the host's actual allowance, define what one unit buys, and give each registration one scheduling owner. Specify behavior for duplicate, skipped and idle ticks. Route research by technology IDs or keyed modifiers where consumers need progression hooks.
- Before retiring old code, capture a populated save from the source version. Map persisted identities separately from runtime tables. Use native prototype migrations for renamed IDs where applicable. Transfer state explicitly between mods, including shared references or paid work when these carry meaning. Make adoption retry-safe around registration and configuration changes, acknowledge import before clearing the old root, and recreate transient GUI or rendering handles from valid entities.
- Move only assets with established ownership. Check remaining users, bytes or LFS contents, licenses and package-relative paths. For ESIR, update the [dependency map](../esir-dependency-intel/SKILL.md), relevant [blueprint](../esir-conceptual-blueprints/SKILL.md) and source comments. Where QC stages local siblings, update the source pin and both staging paths so a stale installed ZIP cannot satisfy the test.

## Verify both sides

Choose the rows that exercise the agreed contract. Record the engine, package or source under test, and the observed assertions.

| Profile | Evidence to collect |
|---|---|
| Packaged companion alone | Load without ESIR. Inspect independent IDs, default unlocks, asset resolution and actual standalone use. |
| ESIR with its required dependency | Existing IDs, items, progression and admin behavior still work. Exercise GUI, circuits, research and the host's actual allowance where relevant. |
| Independent consumer | Register or bind differently named content through public entry points. Check suppression, custom values, and simultaneous owners if supported. For external service, pause calls, step with a small allowance and repeat a tick to verify the scheduling contract. |
| Populated save | Reload and upgrade with the feature in use. Check inventory, ghosts, blueprints, wiring, helpers and in-flight work as applicable. Exercise standalone-to-host adoption when promised. Record intentional losses or unsupported transitions. |

For ESIR, preview the explicit scope with `qc-quick -PlanOnly`, iterate with `qc-quick`, and run `qc-targeted -Strict` for acceptance. Select the suite explicitly if sibling-only changes would miss it. Use the companion's own package and native tests for its standalone and independent-consumer profiles. See the [native testing guide](../esir-dev/references/native-testing.md).

Read the [PARALLAX and SALVO worked examples](references/parallax.md) for the real entry points, the radar budget and save handoff, and a smaller data-stage contract.
