# Factorio Lua Assumption Checklist

Use this checklist before importing a generic Lua pattern into Factorio mod code.

## Source Order

1. Official Factorio Lua API and auxiliary docs.
2. Official Factorio wiki scripting pages.
3. Lua 5.2 manual for baseline language behavior.
4. ESIR local conventions after Factorio behavior is clear.

The Lua baseline was rechecked on 2026-11-23 against the official Libraries and
functions page bundled with Factorio 2.1.25 build 88022: Lua 5.2.1 plus deterministic
changes and additions. The earlier 2.1.23 survey and 2.0.77 migration evidence
retain their original provenance.

## High-Risk Deltas

- Factorio is based on Lua 5.2.1, with Factorio-specific additions and deterministic changes. Do not assume Lua 5.1, LuaJIT, or Lua 5.4 behavior unless Factorio documents it.
- Startup/prototype stages and runtime/control stage are separate worlds. Startup stages share a Lua state while building prototypes; runtime gets a separate per-mod Lua state while a map is being played.
- `data.raw` and `data:extend()` are startup/prototype-stage concepts. Runtime code reads prototypes through runtime APIs such as `prototypes`, and mutable recipe/technology state is force-specific.
- Plain locals, globals, and module upvalues are not persisted. Persist mutable runtime state in `storage`.
- `storage` is not restored during top-level `control.lua` execution and must not be written in `on_load`. Use `on_init`, migrations, and `on_configuration_changed` for persistent-state setup and repair.
- Do not store functions in `storage`. If persisted tables need metatables, register them with `script.register_metatable`.
- Factorio allows storing many `LuaObject` references in `storage`, but they are live engine references. Recheck `.valid` after possible world-state changes, and prefer stable ids such as `unit_number` for durable indexing.
- Native LuaObject methods are already bound when passed to `pcall`: use `pcall(silo.launch_rocket, destination)` and `pcall(entity.get_wire_connectors, false)`. An extra entity argument shifts the documented parameters and can be hidden by the protected-call failure branch. Keep ordinary Lua module functions and intentional colon methods distinct; verify actual success, not just absence of a crash.
- `LuaCustomTable` is table-like, not a plain table. Iterate with `pairs()` and do not store it in `storage`.
- Standard Lua facilities are restricted. Do not assume `io`, `os`, `coroutine`, `dofile`, or `loadfile` exist. Factorio provides its own `package` behavior and a limited `debug` surface.
- Factorio `require()` is not normal package search. Absolute paths start at the mod root, `..` is disabled, core `lualib` modules can be required directly, and other mods use `__mod-name__.file`.
- Do not call `require()` from event listeners, console commands, or `remote.call()`. Load modules at file load time and route through existing dispatchers.
- `pairs()` and `next()` are deterministic in Factorio. Do not rewrite working Factorio code purely because generic Lua table order is unspecified.
- `math.random()` is deterministic in Factorio and `math.randomseed()` is a no-op. Use `game.create_random_generator()` or `LuaRandomGenerator` when independent seeded random streams are needed.
- Runtime work is lifecycle/event driven. Use `script.on_init`, `script.on_load`, `script.on_configuration_changed`, migrations, event registration, and `remote.add_interface()` instead of assuming a normal long-running Lua main loop.
- In 2.1 use `disabled_by_script` for script-owned activation, `minable_flag` for runtime writes, `helpers.create_profiler()`, and `defines.inventory.crafter_input/output/modules`. Read exact API contracts before translating aggregate state or private fluid buffers.
- Recipes use category arrays; item fuel-category arrays differ from burner category dictionaries. Products use `independent_probability` unless an explicitly shared roll is intended. Complementary `shared_probability` ranges require no extra independent gate.

## ESIR-Specific Overlay

- Before adding a shared-looking helper, inspect `exotic-space-industries-remembrance/lib/lib.lua` and prefer `ei_lib`.
- Before adding runtime queue, delayed bucket, tick, or telemetry plumbing, inspect `exotic-space-industries-remembrance/lib/runtime-scheduler.lua`.
- Propagate supplied `event.tick` through timing-dependent call chains. A payload's existence does not prove it supplies a tick: configuration-change data does not. Read `game.tick` only at a game-available boundary without a supplied tick, never during top-level loading or `on_load`; see the [tick-source contract](../../esir-dev/references/runtime-scheduler-guidelines.md#tick-source).
- Keep `control.lua` as the top-level dispatcher. Feature modules may own local state and cadence, but should not grow parallel top-level scheduling surfaces.

## Official Source Pointers

- Factorio Libraries and functions: `https://lua-api.factorio.com/2.1.25/auxiliary/libraries.html`
- Factorio Data lifecycle: `https://lua-api.factorio.com/2.1.25/auxiliary/data-lifecycle.html`
- Factorio Storage: `https://lua-api.factorio.com/2.1.25/auxiliary/storage.html`
- Factorio Mod structure: `https://lua-api.factorio.com/2.1.25/auxiliary/mod-structure.html`
- Factorio LuaBootstrap: `https://lua-api.factorio.com/2.1.25/classes/LuaBootstrap.html`
- Factorio LuaRemote: `https://lua-api.factorio.com/2.1.25/classes/LuaRemote.html`
- Factorio LuaRandomGenerator: `https://lua-api.factorio.com/2.1.25/classes/LuaRandomGenerator.html`
- Factorio data.raw wiki: `https://wiki.factorio.com/Data.raw`
- Lua 5.2 manual: `https://www.lua.org/manual/5.2/manual.html`
