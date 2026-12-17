---
name: esir-runtime-gui
description: "Create, review, and standardize ESIR runtime GUI code. Use when Codex adds or refactors Factorio runtime GUI panels in `exotic-space-industries-remembrance/scripts/control`, chooses between `player.gui.relative`, `player.gui.screen`, `mod_gui`, or `player.gui.left`, audits GUI anchors, root names, `tags.parent_gui` routing, stale-root teardown, entity revalidation, close/update lifecycle, or brings older ESIR GUI modules into the house style."
---

# ESIR Runtime GUI

## Native test integration

Use `qc-quick -Suite induction-circuit` while editing lifecycle/circuit behavior, then `qc-targeted -Suite induction-circuit` once stable. Preview either with `-PlanOnly`; use exact task-owned `-ChangedPath` when routing several owners. The `candidate`, `reload` and `configuration` cases exercise native GUI elements, tags, filters, immediate edits, replacement and teardown. Follow [native testing](../esir-dev/references/native-testing.md); full QC is explicit/release-only. Direct dispatcher calls are programmatic event evidence; rendered layout, locale and mouse interaction require their own checks.

Follow [runtime alerts](../esir-dev/references/runtime-alerts.md) for alert preferences and source switches: native per-player settings are authoritative, source controls cannot override personal Off, and GUI changes use the shared setting-change path.

For save-wide mod settings, use [Administration Options](../../esir/blueprints/runtime-options.md#contract)
and its typed runtime owner. Keep a single cross-category draft and native setting
authority. Script assignments synchronously emit native setting events: batch ESIR
owner reconciliation rather than dispatching duplicate synthetic events. Keep
audit/feedback before administration self-disable, close every batch under protected
calls, and retain actual-state reconciliation after an incomplete rollback. Use
`qc-quick -Suite runtime-options` during settings/transaction/Options GUI iteration,
then `qc-targeted -Suite runtime-options` for both declared profiles and lifecycle cases.

Follow [runtime development standards](../esir-dev/references/runtime-development-standards.md) for required calls, cheap admission and tick context. Preserve session cleanup when unrelated entities open.

Use this skill before adding or refactoring ESIR runtime GUI. Keep it focused on GUI surface choice, layout vocabulary, event routing, and migration hygiene; use `esir-dev`, `factorio-lua-assumptions`, and `esir-lib-first` for broader runtime, Factorio Lua, or helper-surface decisions.

## Default Workflow

For the current 2.1.25 profile, `player.opened` may be a `LuaRecord`, and GUI open
or close events can carry `event.record`. Keep entity-panel routing guarded by
GUI kind and a valid `event.entity`; unrelated opens must still tear down stale
roots. See the [2.1.25 GUI and rendering contracts](../factorio-lua-docs/references/factorio-2.1.25.md)
for sprite opacity and camera zoom limits before adding those controls.

1. Classify the GUI surface:
   - Use `player.gui.relative` for entity-adjacent consoles opened beside a vanilla entity GUI.
   - Use `player.gui.screen` for modal confirms, intentionally detachable windows, proxy/core dashboards, or explicit fallback when a relative anchor is unsuitable.
   - Use `mod_gui` plus `player.gui.left` only for persistent mod-level buttons, status panels, or workflows not tied to one opened entity.
2. Match the existing ESIR style vocabulary before inventing controls:
   - Root frame with a stable `GUI_NAME` or equivalent root constant.
   - Titlebar with `frame_title`, `ei_titlebar_nondraggable_spacer` for relative panels, `ei_titlebar_draggable_spacer` for movable screen panels, and `frame_action_button` for close or informatron actions.
   - Body frame using `inside_shallow_frame`, section headers using `ei_subheader_frame` or `ei_subheader_frame_with_top_border`, and content flows using `ei_inner_content_flow` or its horizontal/centered variants.
3. Route events through tags:
   - Give interactive elements `tags = {parent_gui = GUI_NAME, action = "...", ...}`.
   - Carry entity/session identity in tags when rebuilds or screen fallbacks can outlive `player.opened`.
   - Keep `control.lua` as the dispatcher; module handlers should guard `event.element.valid` and `tags.parent_gui`.
4. Split lifecycle helpers:
   - Separate build/open, update/refresh, and close/destroy paths.
   - Destroy stale roots before rebuild and when the opened entity changes, closes, or becomes invalid.
   - Revalidate the target entity with `ei_lib.get_valid_entity` or `ei_lib.entity_check` before every runtime read or mutation.
5. Run the read-only audit when standardizing older GUI code:

```powershell
python .codex/skills/esir-runtime-gui/scripts/gui_pattern_audit.py --repo-root . --format markdown
python .codex/skills/esir-runtime-gui/scripts/gui_pattern_audit.py --repo-root . --module exotic-space-industries-remembrance/scripts/control/fusion-reactor.lua --format json
```

## Read Next

- [references/runtime-gui-patterns.md](./references/runtime-gui-patterns.md): canonical ESIR GUI construction patterns and style names.
- [references/gui-standardization-checklist.md](./references/gui-standardization-checklist.md): migration checklist and older module callouts.
- [references/agent-options.md](./references/agent-options.md): read-only sidecar prompts and forward-test prompts.

## Working Rules

- Use [esir-conceptual-blueprints](../esir-conceptual-blueprints/SKILL.md) when changing GUI lifecycle, ownership, or cross-module contracts. Pass the event's tick through timing-dependent refresh/status helpers using the [tick-source contract](../esir-dev/references/runtime-scheduler-guidelines.md#tick-source).
- Prefer relative-only for simple entity consoles. Add screen fallback only when the workflow genuinely needs detachment, modal behavior, proxy/core context, or anchor failure handling.
- Treat hybrid GUI modules as advanced patterns, not starter templates. `orbital-logistics.lua`, `crystal-accumulator.lua`, and `neutron-collector.lua` are useful when fallback behavior is intentional.
- Use `tags` for intent and context; avoid parsing captions, names, or localized strings to decide behavior.
- Administration registry owners may provide `localised_label` and `locale_prefix` while retaining a stable string `label`. The prefix owns `field-*`/`value-*` diagnostic captions and `repair-requested`, `repair-failed`, and `inspection-started` receipts. Keep all supported locales complete; `registry.peek` must detach stored localized receipt tables. See the [registry contract](../../esir/blueprints/admin-runtime-registry.md).
- When an Administration field edits a native runtime-global setting, allowlist its exact ESIR key and share its configuration definition and description. Read/write `settings.global` through the existing transaction; preserve edited draft baselines for conflict detection and rebase only untouched rows. Do not add a second GUI-owned value. See the [Map settings contract](../../esir/blueprints/map-settings.md).
- Administration registry metadata may supply a `diagnostic_note` locale key for an owner-specific explanation beneath scalar fields. Keep it pure and localize it in all supported locales; reason counts that overlap must explain their relationship to a deduplicated total.
- Preserve old root names only when needed for compatibility cleanup. Mark legacy aliases as debt in the audit or migration notes rather than copying them into new panels.
- If this skill changes the house GUI pattern, update the cross-reference in `esir-dev` and any affected reference file in the same patch.

## Resources

- `scripts/gui_pattern_audit.py`: read-only static inventory of GUI surfaces, anchors, root names, tags, handlers, close/update paths, and likely standardization warnings.
- `references/runtime-gui-patterns.md`: surface-specific construction patterns.
- `references/gui-standardization-checklist.md`: retrofit checklist for legacy or mixed GUI modules.
- `references/agent-options.md`: prompts for sidecar exploration and skill forward-testing.
