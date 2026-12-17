-- blueprint: .codex/esir/blueprints/runtime-orchestration.md#contract
-- blueprint-ref: .codex/esir/blueprints/runtime-orchestration.md#rebuild-reporting
if script.active_mods["gvv"] then require("__gvv__.gvv")() end
require("util")
-- control.lua is the top-level runtime coordinator for the mod.
--
-- Most gameplay systems live in their own modules and own their local logic/state.
-- This file focuses on orchestration:
-- - load modules in one place
-- - register Factorio events once
-- - fan those events out to the relevant subsystems
-- - run the staggered on_tick scheduler for heavier updates
-- - host global repair/migration helpers that cut across multiple modules
--
-- In practice this means the file is intentionally "wide": it knows about many systems,
-- but it should avoid embedding feature-specific business logic unless that logic is
-- fundamentally cross-cutting.
--====================================================================================================
--REQUIREMENTS
--====================================================================================================

ei_lib = require("lib/lib")
ei_data = require("lib/data")
ei_rng = require("lib/rng")
ei_echo_codex = require("lib/echo-codex")
local ei_runtime_scheduler = require("lib/runtime-scheduler")
local ei_alerts = require("lib/alerts")
local ei_runtime_options_config = require("lib/runtime-options-config")
local ei_runtime_options = require("scripts/control/runtime-options")


-- Update pacing is configurable so the mod can spread expensive entity work across a
-- longer tick window on large saves. The derived values below are used by updater() to
-- compute how much work each subsystem is allowed to do on its scheduled tick.
ei_ticksPerFullUpdate = ei_runtime_options_config.get("ei-ticks_per_full_update",60) -- How many ticks to spread updates over
ei_maxEntityUpdates = ei_runtime_options_config.get("ei-max_updates_per_tick",10) -- Ceiling on entity updates per tick
ei_update_functions_length = 16 --# of entity updaters updater() goes through
ei_updater_calls_per_second = 60 / (ei_ticksPerFullUpdate / ei_update_functions_length) -- Calculate how often each update function runs (calls per second)
ei_updater_per_entity_calls_per_second = ei_maxEntityUpdates * ei_updater_calls_per_second --Calls per entity type per second
local divisor = ei_ticksPerFullUpdate / ei_update_functions_length
local function refresh_update_pacing()
    ei_ticksPerFullUpdate=ei_runtime_options_config.get("ei-ticks_per_full_update",60)
    ei_maxEntityUpdates=ei_runtime_options_config.get("ei-max_updates_per_tick",10)
    divisor=ei_ticksPerFullUpdate/ei_update_functions_length
    ei_updater_calls_per_second=60/divisor
    ei_updater_per_entity_calls_per_second=ei_maxEntityUpdates*ei_updater_calls_per_second
end

local ei_tech_scaling = require("scripts/control/tech-scaling")
local ei_global = require("scripts/control/global")
ei_register = require("scripts/control/register-util")
local ei_teslas_legacy = require("scripts/control/teslas-legacy")
local ei_flammable_fluids = require("scripts/control/flammable-fluids")
local ei_flammable_rupture_scheduler = require("scripts/control/flammable-rupture-scheduler")
ei_fluid_safety = require("scripts/control/fluid-safety")
ei_beacon_overload = require("scripts/control/beacon-overload")
local ei_spidertron_limiter = require("scripts/control/spidertron-limiter")
local ei_spider_vehicles = require("scripts/control/spider-vehicles")
local ei_flamethrower_fuels = require("scripts/control/flamethrower-fuels")
local ei_air_scrubber = require("scripts/control/air-scrubber-compat")
local ei_factory_passage = require("scripts/control/factory-passage")
local ei_beacon_module_policy = require("scripts/control/beacon-module-policy")
local ei_firefighting = require("scripts/control/firefighting")
local ei_water_turret = require("scripts/control/water-turret")
local ei_planet_enemies = require("scripts/control/planet-enemies")
local ei_map_settings = require("scripts/control/map-settings")
local ei_sweeping_radar = require("scripts/control/sweeping-radar")
local ei_sweeping_radar_gui = require("scripts/control/sweeping-radar-gui")


ei_victory = require("scripts/control/victory-disabler")
ei_alien_spawner = require("scripts/control/alien-spawner")
ei_informatron = require("scripts/control/informatron")
ei_milestone_preset = require("scripts/control/milestone-preset")
ei_matter_stabilizer = require("scripts/control/matter-stabilizer")
ei_neutron_collector = require("scripts/control/neutron-collector")
ei_fusion_reactor = require("scripts/control/fusion-reactor")
ei_combustion_turbine = require("scripts/control/combustion-turbine")
ei_induction_matrix = require("scripts/control/induction-matrix")
ei_black_hole = require("scripts/control/black-hole")
ei_informatron_messager = require("scripts/control/informatron-messager")
ei_gaia = require("scripts/control/gaia")
ei_gate = require("scripts/control/gate")
local gate_estimator = require("scripts/control/gate-estimator")
ei_alien_system = require("scripts/control/alien-system")
ei_crystal_accumulator = require("scripts/control/crystal-accumulator")
ei_auric_inoculation_vat = require("scripts/control/auric-inoculation-vat")
ei_debug = require("scripts/control/debug")
ei_compat = require("scripts/control/compat")
ei_loaders_lib = require("lib/loaders")
ei_rocket_launch_pollution = require("scripts/control/rocket-launch-pollution")
ei_fulgora_day_length_variation = require("scripts/control/fulgora-day-length-variation")
ei_mining_scars = require("scripts/control/mining-scars")
local ei_terrain_evolution = require("scripts/control/terrain-evolution")
local ei_terrain_alerts = require("scripts/control/terrain-alerts")
local ei_terrain_gui = require("scripts/control/terrain-gui")
ei_vulcanus_fumaroles = require("scripts/control/vulcanus-fumaroles")
local ei_nauvis_pressure_grace = require("scripts/control/nauvis-pressure-grace")

ei_fueler = require("scripts/control/fueler/fueler")
ei_fueler_informatron = require("scripts/control/fueler/informatron")

em_trains = require("scripts/control/em-trains/charger")
em_trains_gui = require("scripts/control/em-trains/gui")
em_trains_informatron = require("scripts/control/em-trains/informatron")

ei_steam_train = require("scripts/control/steam-train")
ei_camp_fire = require("scripts/control/camp-fire")
orbital_combinator = require("scripts/control/orbital-combinator")
local orbital_logistics = require("scripts/control/orbital-logistics")
local ei_railgun_cooling = require("scripts/control/railgun-cooling")
local ei_singularity_lance = require("scripts/control/singularity-lance")
local ei_sawblade_turret = require("scripts/control/sawblade-turret")
local ei_gaian_saucer_wake = require("scripts/control/gaian-saucer-wake")
local ei_anisetron = require("scripts/control/anisetron")
local ei_emerald_apocalypse_hover_tank = require("scripts/control/emerald-apocalypse-hover-tank")
local ei_emerald_apocalypse_hover_tank_drones = require("scripts/control/emerald-apocalypse-orbital-shards")
local ei_surveyor_scope = require("scripts/control/surveyor-scope")
local ei_hemocrystal_wall = require("scripts/control/hemocrystal-wall")
local ei_randomized_tree_growth = require("scripts/control/randomized-tree-growth")
local ei_admin_tools = require("scripts/control/admin-tools")
local ei_rebuild_monitor = require("scripts/control/rebuild-monitor")
-- blueprint-ref: .codex/esir/blueprints/runtime-options.md#transactions
-- Native script writes synchronously emit events. The option owner batches only
-- ESIR's reconciliation; other mods still receive the native events normally.
local function reconcile_runtime_options(changes,tick)
    local groups={}
    for _,entry in ipairs(ei_runtime_options_config.entries) do
        if changes[entry.id] and not groups[entry.owner] then
            groups[entry.owner]={setting_type="runtime-global",setting=entry.id,settings=changes,tick=tick}
        end
    end
    if groups.scheduler then
        refresh_update_pacing()
        ei_camp_fire.on_settings_changed(groups.scheduler)
        ei_steam_train.on_settings_changed(groups.scheduler)
        ei_flamethrower_fuels.on_settings_changed(groups.scheduler)
    end
    if groups.em then ei_echo_codex.on_settings_changed(groups.em) end
    if groups.rocket then ei_rocket_launch_pollution.on_settings_changed(groups.rocket) end
    if groups.fulgora then ei_fulgora_day_length_variation.on_settings_changed(groups.fulgora) end
    if groups.pressure then ei_nauvis_pressure_grace.on_settings_changed(groups.pressure) end
    if groups.research then ei_tech_scaling.on_settings_changed(groups.research) end
    if groups.wake then ei_gaian_saucer_wake.on_settings_changed(groups.wake) end
    if groups.hover then ei_emerald_apocalypse_hover_tank.on_settings_changed(groups.hover) end
    if groups.water then ei_water_turret.on_settings_changed(groups.water) end
    if groups.tesla then ei_teslas_legacy.on_settings_changed(groups.tesla) end
    if groups.fluid then ei_fluid_safety.on_settings_changed(groups.fluid) end
    if groups.terrain then ei_terrain_evolution.on_settings_changed(groups.terrain) end
    if groups.passage then ei_factory_passage.on_settings_changed(groups.passage) end
    -- Administration may destroy its own page; all owner work and receipts precede it.
    ei_admin_tools.on_settings_changed{setting_type="runtime-global",settings=changes,tick=tick}
end
ei_runtime_options.configure(reconcile_runtime_options)

local function refresh_converted_options(tick)
    local changes={}
    for _,entry in ipairs(ei_runtime_options_config.entries) do if entry.legacy then changes[entry.id]=true end end
    reconcile_runtime_options(changes,tick)
end
-- Scripted recipe owners notify passage at the write site; no polling of their
-- custom control systems is needed. Reinstalled on load, never saved in storage.
local function passage_recipe_changed(entity,tick)
    if ei_lib.entity_check(entity) and entity.prototype.fluidbox_prototypes[1] then
        ei_factory_passage.refresh_entity(entity,tick,true)
    end
end
ei_fusion_reactor.set_recipe_change_handler(passage_recipe_changed)
ei_auric_inoculation_vat.set_recipe_change_handler(passage_recipe_changed)
ei_neutron_collector.set_recipe_change_handler(passage_recipe_changed)
-- blueprint-ref: .codex/esir/blueprints/factory-passage.md#lifecycle
remote.add_interface("ei_factory_passage", {
    refresh_entity=function(entity) ei_factory_passage.refresh_entity(entity,game.tick) end,
    status=ei_factory_passage.status,
})
ei_rebuild_monitor.configure{
    admin_viewer=ei_admin_tools.has_rebuild_viewer,
    admin_viewers=ei_admin_tools.has_rebuild_viewers,
    admin_refresh=ei_admin_tools.refresh_rebuild_activity,
}
ei_admin_tools.configure({
    ["runtime-options"]=ei_runtime_options,
    ["factory-passage"]=ei_factory_passage,
    ["auric-inoculation-vat"]=ei_auric_inoculation_vat,["beacon-overload"]=ei_beacon_overload,
    ["black-hole"]=ei_black_hole,["camp-fire"]=ei_camp_fire,["combustion-turbine"]=ei_combustion_turbine,
    ["crystal-accumulator"]=ei_crystal_accumulator,["em-trains"]=em_trains,
    ["emerald-apocalypse"]=ei_emerald_apocalypse_hover_tank,["flamethrower-fuels"]=ei_flamethrower_fuels,
    ["fluid-safety"]=ei_fluid_safety,["flammable-ruptures"]=ei_flammable_rupture_scheduler,
    ["rupture-effects"]=require("scripts/control/fluid-rupture-effects"),["fueler"]=ei_fueler,
    ["fulgora-day-length"]=ei_fulgora_day_length_variation,["fusion-reactor"]=ei_fusion_reactor,
    gaia=ei_gaia,gate=ei_gate,["hemocrystal-wall"]=ei_hemocrystal_wall,
    ["induction-matrix"]=ei_induction_matrix,["matter-stabilizer"]=ei_matter_stabilizer,
    ["neutron-collector"]=ei_neutron_collector,["orbital-combinator"]=orbital_combinator,
    ["orbital-logistics"]=orbital_logistics,["railgun-cooling"]=ei_railgun_cooling,
    ["randomized-tree-growth"]=ei_randomized_tree_growth,["rocket-launch-pollution"]=ei_rocket_launch_pollution,
    ["singularity-lance"]=ei_singularity_lance,["sawblade-turret"]=ei_sawblade_turret,
    ["gaian-saucer-wake"]=ei_gaian_saucer_wake,["spider-vehicles"]=ei_spider_vehicles,
    ["spidertron-limiter"]=ei_spidertron_limiter,["steam-train"]=ei_steam_train,
    ["surveyor-scope"]=ei_surveyor_scope,["sweeping-radar"]=ei_sweeping_radar,
    ["tech-scaling"]=ei_tech_scaling,victory=ei_victory,["water-turret"]=ei_water_turret,
    ["firefighting"]=ei_firefighting,["nauvis-pressure-grace"]=ei_nauvis_pressure_grace,
    ["alien-system"]=ei_alien_system,["alien-spawner"]=ei_alien_spawner,
    ["teslas-legacy"]=ei_teslas_legacy,["vulcanus-fumaroles"]=ei_vulcanus_fumaroles,
    arrival=ei_echo_codex,["informatron-messager"]=ei_informatron_messager,
    ["admin-tools"]=ei_admin_tools,
    ["terrain-evolution"]=ei_terrain_evolution,
    ["planet-enemies"]=ei_planet_enemies,["map-settings"]=ei_map_settings,
})
ei_admin_tools.register_commands()
ei_terrain_evolution.configure{vat=ei_auric_inoculation_vat,gaia=ei_alien_spawner,effect=ei_terrain_alerts.record_effect}
ei_terrain_alerts.configure{valid=ei_terrain_evolution.receipt_valid,retain=ei_terrain_evolution.retain_receipt,release=ei_terrain_evolution.release_receipt,
    maintenance_begin=ei_terrain_evolution.maintenance_begin,maintenance_update=ei_terrain_evolution.maintenance_update}
ei_terrain_gui.configure{terrain=ei_terrain_evolution,alerts=ei_terrain_alerts,fulgora=ei_fulgora_day_length_variation,
    open_admin=function(player,tick) ei_admin_tools.open(player,"ecology",tick) end}
ei_alien_spawner.set_preset_protection_handler(function(surface,preset,position)
    ei_terrain_evolution.protect_preset(preset,surface,position)
end)
script.on_event("ei-toggle-admin-menu",ei_admin_tools.on_toggle_menu)
script.on_event("ei-toggle-ecology-menu",ei_terrain_gui.on_toggle_menu)
script.on_event(defines.events.on_gui_elem_changed, function(event)
    if gate_estimator.on_event(event) then return end
    if ei_admin_tools.on_gui_change(event) then return end
    ei_induction_matrix.on_gui_changed(event)
end)
script.on_event(defines.events.on_gui_confirmed,function(event)
    if gate_estimator.on_event(event) then return end
    ei_admin_tools.on_gui_change(event)
end)
script.on_event(defines.events.on_gui_selected_tab_changed,gate_estimator.on_event)
script.on_event(defines.events.on_research_started,ei_admin_tools.on_research_started)
script.on_event(defines.events.on_chunk_charted,ei_admin_tools.on_chunk_charted)
script.on_event(defines.events.on_surface_created,function(event)
    ei_map_settings.on_surface_created(event)
    ei_admin_tools.on_surface_created(event)
    ei_terrain_evolution.on_surface_created(event)
    ei_terrain_gui.on_surface_event(event)
end)
script.on_event(defines.events.on_runtime_mod_setting_changed,function(event)
    if ei_runtime_options.on_settings_changed(event) then return end
    ei_factory_passage.on_settings_changed(event)
    ei_terrain_evolution.on_settings_changed(event)
    ei_terrain_alerts.on_settings_changed(event)
    ei_alerts.on_settings_changed(event)
    ei_terrain_gui.on_settings_changed(event)
end)
script.on_event(defines.events.on_gui_selected_tab_changed,ei_terrain_gui.on_gui_change)
script.on_event(defines.events.on_surface_renamed,function(event) ei_terrain_alerts.on_surface_renamed(event);ei_terrain_gui.on_surface_event(event) end)
script.on_event(defines.events.on_chunk_deleted,function(event)
    ei_terrain_evolution.on_chunk_deleted(event)
    ei_water_turret.on_chunk_deleted(event)
end)
script.on_event(defines.events.on_surface_imported,function(event)
    ei_factory_passage.on_surface_imported(event)
    ei_water_turret.on_surface_imported(event)
    ei_terrain_evolution.on_surface_created(event)
    ei_terrain_gui.on_surface_event(event)
end)
script.on_event(defines.events.on_surface_cleared,function(event)
    ei_factory_passage.on_surface_removed(event)
    ei_alerts.on_surface_removed(event)
    ei_terrain_evolution.on_surface_created(event)
end)
script.on_event(defines.events.on_surface_deleted,function(event)
    ei_factory_passage.on_surface_removed(event)
    ei_planet_enemies.on_surface_deleted(event);ei_map_settings.on_surface_deleted(event)
    ei_admin_tools.on_surface_deleted(event);ei_terrain_gui.on_surface_event(event)
end)
script.on_event(defines.events.on_biter_base_built,function(event)
    ei_map_settings.on_biter_base_built(event)
    ei_admin_tools.on_biter_base_built(event)
end)
script.on_event(defines.events.on_segmented_unit_created,ei_planet_enemies.on_segmented_unit_created,
    {{filter="name",name="small-demolisher"},{filter="name",name="medium-demolisher"},{filter="name",name="big-demolisher"}})
script.on_event(defines.events.on_pre_player_left_game,function(event)
    ei_factory_passage.on_player_left(event);ei_admin_tools.on_player_left_game(event)
end)
script.on_event(defines.events.on_pre_player_removed,function(event)
    ei_factory_passage.on_player_left(event);ei_admin_tools.on_player_removed(event)
end)
script.on_event(defines.events.on_pre_player_died,ei_factory_passage.on_player_left)
script.on_event(defines.events.on_multiplayer_init,ei_factory_passage.reconcile_gui_sessions)
script.on_event(defines.events.on_permission_group_edited,ei_admin_tools.on_permission_group_edited)
script.on_event(defines.events.on_permission_group_deleted,ei_admin_tools.on_permission_group_deleted)
script.on_event({defines.events.on_player_display_resolution_changed,defines.events.on_player_display_scale_changed},function(event)
    ei_admin_tools.on_display_changed(event)
    ei_rebuild_monitor.on_display_changed(event)
    ei_terrain_gui.on_display_changed(event)
    ei_lib.camera_window.on_display_changed(event)
    gate_estimator.on_display_changed(event)
end)
script.on_event({defines.events.on_player_promoted,defines.events.on_player_demoted,defines.events.on_player_changed_force},function(event)
    ei_admin_tools.on_player_event(event)
    ei_terrain_alerts.on_player_event(event)
    ei_alerts.on_player_event(event)
    ei_terrain_gui.on_player_event(event)
end)

local SINGLE_OWNER_SCRIPT_EFFECT_HANDLERS = {
    [ei_planet_enemies.created_effect] = ei_planet_enemies.on_script_trigger_effect,
    [ei_water_turret.created_effect] = ei_water_turret.on_fire_created,
    [ei_anisetron.script_trigger_effect_id] = ei_anisetron.on_script_trigger_effect,
    [ei_singularity_lance.script_trigger_effect_id] = ei_singularity_lance.on_script_trigger_effect,
    [ei_sawblade_turret.script_trigger_effect_id] = ei_sawblade_turret.on_script_trigger_effect,
    [ei_emerald_apocalypse_hover_tank.charge_effect_id] = ei_emerald_apocalypse_hover_tank.on_script_trigger_effect,
}
---@param event EventData.on_script_trigger_effect
local function on_spider_script_effect(event)
    ei_spider_vehicles.on_script_trigger_effect(event)
end
for id in pairs(ei_spider_vehicles.script_effects) do
    SINGLE_OWNER_SCRIPT_EFFECT_HANDLERS[id] = on_spider_script_effect
end
for _,id in ipairs(ei_firefighting.effects) do
    SINGLE_OWNER_SCRIPT_EFFECT_HANDLERS[id] = ei_firefighting.on_script_trigger_effect
end

local EXOTIC_INDUSTRIES_QC_REMOTE_NAME = "exotic-industries-qc"

local function register_exotic_industries_qc_remote()
    -- Save-driven QC helpers can arrive through benchmark/configuration-changed paths
    -- where they immediately expect the current ESIR QC bridge to exist.
    -- Re-register the interface idempotently so those helpers always see the live surface.
    if remote.interfaces[EXOTIC_INDUSTRIES_QC_REMOTE_NAME] then
        remote.remove_interface(EXOTIC_INDUSTRIES_QC_REMOTE_NAME)
    end

    remote.add_interface(EXOTIC_INDUSTRIES_QC_REMOTE_NAME, {
        rebuild_research_hitch_runtime = function()
            ei_tech_scaling.init()
            em_trains.rebuild_runtime_state("research-hitch-qc")
            ei_teslas_legacy.on_configuration_changed()
            ei_emerald_apocalypse_hover_tank.reset_runtime_state("research-hitch-qc", game and game.tick or 0)
        end,
        rebuild_scripted_research_runtime = function()
            ei_tech_scaling.init()
            em_trains.rebuild_runtime_state("scripted-research-qc")
            ei_teslas_legacy.on_configuration_changed()
            ei_singularity_lance.reset_runtime_state("scripted-research-qc", game and game.tick or 0)
            ei_emerald_apocalypse_hover_tank.reset_runtime_state("scripted-research-qc", game and game.tick or 0)
        end,
        get_beacon_overload_qc_snapshot = function(machine_unit)
            return ei_beacon_overload.get_qc_snapshot(machine_unit)
        end,
        set_beacon_overload_enabled_for_qc = function(enabled)
            return ei_beacon_overload.set_enabled_for_qc(enabled)
        end,
        simulate_legacy_beacon_overload_state = function()
            local before = ei_beacon_overload.reset_topology_for_qc()
            ei_beacon_overload.refresh_all_overloads("qc-legacy-reseed")
            return before
        end,
        rebuild_orbital_logistics_runtime = function()
            orbital_logistics.rebuild_runtime_state("qc-remote", game and game.tick or 0)
        end,
        get_orbital_logistics_qc_snapshot = function()
            return orbital_logistics.get_qc_snapshot(game and game.tick or 0)
        end,
        configure_orbital_logistics_qc = function(config)
            return orbital_logistics.apply_qc_configuration(config, game and game.tick or 0)
        end,
        service_orbital_logistics_qc = function(limit)
            return orbital_logistics.service_for_qc(limit, game and game.tick or 0)
        end,
        rebuild_fluid_rupture_runtime = function()
            return ei_fluid_safety.rebuild_fluid_runtime("fluid-rupture-qc")
        end,
        service_fluid_rupture_runtime = function(limit)
            return ei_fluid_safety.service_fluid_runtime(limit or 1, game and game.tick or 0)
        end,
        get_fluid_rupture_qc_snapshot = function()
            return {
                tick = game and game.tick or 0,
                fluid_safety = ei_fluid_safety.get_runtime_status(),
                rupture = ei_flammable_rupture_scheduler.get_runtime_status(),
            }
        end,
        rebuild_railgun_cooling_runtime = function()
            ei_railgun_cooling.rebuild_runtime_state("qc-remote", game and game.tick or 0)
        end,
        get_railgun_cooling_qc_snapshot = function()
            return ei_railgun_cooling.get_qc_snapshot(game and game.tick or 0)
        end,
        reset_singularity_lance_runtime = function()
            ei_singularity_lance.reset_runtime_state("qc-remote", game and game.tick or 0)
        end,
        configure_singularity_lance_qc = function(config)
            return ei_singularity_lance.configure_qc(config or {})
        end,
        service_singularity_lance_qc = function(limit)
            return ei_singularity_lance.service_for_qc(limit or 1, {tick = game and game.tick or 0})
        end,
        get_singularity_lance_qc_snapshot = function()
            return ei_singularity_lance.get_qc_snapshot(game and game.tick or 0)
        end,
        reset_gaian_saucer_wake_runtime = function()
            ei_gaian_saucer_wake.reset_runtime_state("qc-remote", game and game.tick or 0)
        end,
        service_gaian_saucer_wake_qc = function(limit)
            return ei_gaian_saucer_wake.service_for_qc(limit or 1, game and game.tick or 0)
        end,
        get_gaian_saucer_wake_qc_snapshot = function()
            return ei_gaian_saucer_wake.get_qc_snapshot(game and game.tick or 0)
        end,
        reset_emerald_apocalypse_hover_tank_runtime = function()
            ei_emerald_apocalypse_hover_tank.reset_runtime_state("qc-remote", game and game.tick or 0)
        end,
        configure_emerald_apocalypse_hover_tank_qc = function(config)
            return ei_emerald_apocalypse_hover_tank.configure_qc(config or {}, game and game.tick or 0)
        end,
        service_emerald_apocalypse_hover_tank_qc = function(limit)
            return ei_emerald_apocalypse_hover_tank.service_for_qc(limit or 1, game and game.tick or 0)
        end,
        get_emerald_apocalypse_hover_tank_qc_snapshot = function()
            return ei_emerald_apocalypse_hover_tank.get_qc_snapshot(game and game.tick or 0)
        end,
        get_research_hitch_qc_snapshot = function()
            local ei_state = storage and storage.ei or {}
            local tech_scaling = ei_state.tech_scaling or {}
            local researched_snapshot = tech_scaling.researchedSnapshot or {}
            local scripted_research_burst = ei_state.scripted_research_burst or {}
            local pending_by_force = type(scripted_research_burst.pending_by_force) == "table"
                and scripted_research_burst.pending_by_force
                or {}
            local age_totals = {}

            for age, total in pairs(researched_snapshot.ageTotals or {}) do
                age_totals[age] = tonumber(total) or 0
            end

            return {
                tick = game and game.tick or 0,
                tech_scaling = {
                    applied_multiplier = tonumber(tech_scaling.appliedMultiplier) or 1,
                    cache_revision = tonumber(tech_scaling.cacheRevision) or 0,
                    selected_force_key = tech_scaling.selectedForceKey or nil,
                    researched_total_weight = tonumber(researched_snapshot.totalWeight) or 0,
                    age_totals = age_totals,
                },
                scripted_research_burst = {
                    pending_force_count = ei_runtime_scheduler.table_count(pending_by_force),
                    next_due_tick = tonumber(scripted_research_burst.next_due_tick) or 0,
                    due_bucket_count = ei_runtime_scheduler.delayed_bucket_count(scripted_research_burst.due_buckets),
                    due_bucket_items = ei_runtime_scheduler.delayed_item_count(scripted_research_burst.due_buckets),
                },
                tesla = ei_teslas_legacy.get_runtime_status and ei_teslas_legacy.get_runtime_status() or nil,
                em_trains = em_trains.get_runtime_status and em_trains.get_runtime_status() or nil,
                emerald_apocalypse_hover_tank = ei_emerald_apocalypse_hover_tank.get_runtime_status
                    and ei_emerald_apocalypse_hover_tank.get_runtime_status(game and game.tick or 0)
                    or nil,
            }
        end,
    })
end

local function recalculate_scripted_research_burst_next_due_tick(state)
    local next_due_tick = 0

    for _, entry in pairs(state and state.pending_by_force or {}) do
        if type(entry) == "table" and entry.pending == true then
            local scheduled_tick = math.max(0, math.floor(tonumber(entry.scheduled_tick) or 0))
            if scheduled_tick > 0 and (next_due_tick == 0 or scheduled_tick < next_due_tick) then
                next_due_tick = scheduled_tick
            end
        end
    end

    state.next_due_tick = next_due_tick
    return next_due_tick
end

local function ensure_scripted_research_burst_state()
    storage.ei = storage.ei or {}

    local state = storage.ei.scripted_research_burst
    if type(state) ~= "table" then
        state = {}
        storage.ei.scripted_research_burst = state
    end

    state.pending_by_force = type(state.pending_by_force) == "table" and state.pending_by_force or {}
    state.due_buckets = ei_runtime_scheduler.ensure_delayed_buckets(state.due_buckets)
    state.next_due_tick = tonumber(state.next_due_tick) or 0
    if next(state.pending_by_force) == nil then
        state.next_due_tick = 0
    elseif state.next_due_tick <= 0 then
        recalculate_scripted_research_burst_next_due_tick(state)
    end
    return state
end

local function clear_scripted_research_burst_state()
    local state = ensure_scripted_research_burst_state()
    state.pending_by_force = {}
    state.due_buckets = ei_runtime_scheduler.ensure_delayed_buckets(nil)
    state.next_due_tick = 0
    return state
end

local function get_pending_scripted_research_burst_state()
    local ei_state = storage and storage.ei or nil
    local state = ei_state and ei_state.scripted_research_burst or nil

    if type(state) ~= "table" then
        return nil
    end

    if type(state.pending_by_force) ~= "table" or next(state.pending_by_force) == nil then
        return nil
    end

    return state
end

-- blueprint-ref: .codex/esir/blueprints/runtime-orchestration.md#lifecycle
-- Coalesce by force while retaining normal-research flush ordering and shared ownership.
local function queue_scripted_research_burst(event)
    local research = event and event.research or nil
    local force = research and research.force or nil
    local force_index = force and tonumber(force.index) or nil
    if not force_index then
        return false
    end

    local source_tick = tonumber(event and event.tick) or 0
    local scheduled_tick = source_tick + 1
    local state = ensure_scripted_research_burst_state()
    local entry = state.pending_by_force[force_index]
    if not entry then
        entry = {
            force_index = force_index,
            source_tick = source_tick,
            scheduled_tick = scheduled_tick,
            enqueued_tick = 0,
            pending = false,
            tesla_variant_sync_needed = false,
        }
        state.pending_by_force[force_index] = entry
    end

    if research and ei_spider_vehicles.is_relevant_research(research.name) then
        entry.spider_vehicle_sync_needed = true
    end
    local previous_scheduled_tick = tonumber(entry.scheduled_tick) or 0
    entry.force_index = force_index
    entry.source_tick = math.max(tonumber(entry.source_tick) or 0, source_tick)
    entry.scheduled_tick = math.max(previous_scheduled_tick, scheduled_tick)
    entry.enqueued_tick = tonumber(entry.enqueued_tick) or 0

    if entry.tesla_variant_sync_needed ~= true
        and research
        and ei_teslas_legacy.is_variant_sync_research(research.name)
    then
        entry.tesla_variant_sync_needed = true
    end

    if not entry.pending or entry.enqueued_tick ~= entry.scheduled_tick then
        ei_runtime_scheduler.delayed_schedule(state.due_buckets, entry.scheduled_tick, force_index)
        entry.pending = true
        entry.enqueued_tick = entry.scheduled_tick
    end

    if state.next_due_tick <= 0 or entry.scheduled_tick < state.next_due_tick then
        state.next_due_tick = entry.scheduled_tick
    end

    return true
end

local function flush_scripted_research_burst_entry(state, entry, current_tick, force_flush, defer_due_tick_recalculate)
    local force_index = tonumber(entry and entry.force_index) or nil
    if not force_index then
        return true
    end

    local source_tick = tonumber(entry.source_tick) or 0
    local scheduled_tick = tonumber(entry.scheduled_tick) or (source_tick + 1)
    if not force_flush and (current_tick <= source_tick or current_tick < scheduled_tick) then
        return false
    end

    entry.pending = false
    entry.enqueued_tick = 0

    local force = game and game.forces and game.forces[force_index] or nil
    state.pending_by_force[force_index] = nil
    if not defer_due_tick_recalculate then
        recalculate_scripted_research_burst_next_due_tick(state)
    end
    if not force then
        return true
    end

    -- Required module exports are called directly; capability probing belongs to
    -- optional integrations and the heterogeneous diagnostic collector below.
    ei_tech_scaling.on_scripted_research_burst(force)
    ei_teslas_legacy.on_scripted_research_burst(force, entry.tesla_variant_sync_needed == true, current_tick)
    ei_spider_vehicles.on_scripted_research_burst(force, entry.spider_vehicle_sync_needed == true, current_tick)
    ei_flamethrower_fuels.sync_force(force)
    ei_singularity_lance.on_scripted_research_burst(force, current_tick)
    ei_anisetron.on_scripted_research_burst(force, current_tick)
    ei_sweeping_radar.on_scripted_research_burst(force, current_tick)
    ei_informatron_messager.on_scripted_research_burst(force)
    local em_train_buffs_changed = em_trains.on_scripted_research_burst(force,current_tick) == true
    if em_train_buffs_changed
    or em_trains_gui.force_has_access(force) then
        em_trains_gui.mark_dirty()
    end
    ei_nauvis_pressure_grace.on_scripted_research_burst(force, current_tick)
    ei_emerald_apocalypse_hover_tank.on_scripted_research_burst(force, current_tick)

    return true
end

local function flush_scripted_research_burst_for_force(force_index, current_tick)
    local normalized_force_index = tonumber(force_index) or nil
    if not normalized_force_index then
        return false
    end

    local raw_state = get_pending_scripted_research_burst_state()
    if not raw_state or not raw_state.pending_by_force[normalized_force_index] then
        return false
    end

    local state = ensure_scripted_research_burst_state()
    local entry = state.pending_by_force[normalized_force_index]
    if not entry then
        return false
    end

    return flush_scripted_research_burst_entry(
        state,
        entry,
        tonumber(current_tick) or game and game.tick or 0,
        true,
        false
    )
end

local function flush_due_scripted_research_bursts(current_tick, state)
    state = state or get_pending_scripted_research_burst_state()
    if not state then
        return false
    end

    state = ensure_scripted_research_burst_state()
    if current_tick < (tonumber(state.next_due_tick) or 0) then
        return false
    end

    local due_forces = ei_runtime_scheduler.delayed_take_due_through(state.due_buckets, current_tick)
    if not due_forces or #due_forces == 0 then
        recalculate_scripted_research_burst_next_due_tick(state)
        return false
    end

    local did_flush = false
    local seen_forces = {}
    for _, force_index in ipairs(due_forces) do
        local normalized_force_index = tonumber(force_index) or nil
        if normalized_force_index and not seen_forces[normalized_force_index] then
            seen_forces[normalized_force_index] = true

            local entry = state.pending_by_force[normalized_force_index]
            if entry then
                if flush_scripted_research_burst_entry(state, entry, current_tick, false, true) then
                    did_flush = true
                end
            end
        end
    end

    recalculate_scripted_research_burst_next_due_tick(state)
    return did_flush
end

local function refresh_runtime_telemetry_snapshot(current_tick)
    if not ei_runtime_scheduler.telemetry_enabled() then
        return
    end

    local modules = {
        ei_induction_matrix,
        ei_gate,
        ei_fueler,
        ei_gaia,
        ei_alien_spawner,
        ei_rocket_launch_pollution,
        ei_flammable_rupture_scheduler,
        ei_fluid_safety,
        ei_matter_stabilizer,
        em_trains,
        ei_black_hole,
        ei_auric_inoculation_vat,
        ei_vulcanus_fumaroles,
        orbital_logistics,
        ei_railgun_cooling,
        ei_singularity_lance,
        ei_sawblade_turret,
        ei_gaian_saucer_wake,
        ei_emerald_apocalypse_hover_tank,
        ei_fusion_reactor,
    }

    for _, module_ref in ipairs(modules) do
        if module_ref and module_ref.get_runtime_status then
            pcall(module_ref.get_runtime_status, current_tick, false)
        end
    end

    ei_runtime_scheduler.write_telemetry("runtime-heartbeat", ei_runtime_scheduler.status_snapshot(nil, current_tick), false, current_tick)
end

--====================================================================================================
--EVENTS
--====================================================================================================
register_exotic_industries_qc_remote()
remote.add_interface("exotic-industries-spider-vehicles", {
    get_replacement_event = ei_spider_vehicles.get_replacement_event,
    get_vehicle_id = ei_spider_vehicles.get_vehicle_id,
    get_status = ei_spider_vehicles.get_runtime_status,
    refresh_force = ei_spider_vehicles.refresh_force,
    refresh_vehicle = ei_spider_vehicles.refresh_vehicle,
    get_weapon_controls = ei_spider_vehicles.get_weapon_controls,
    set_weapon_controls = ei_spider_vehicles.set_weapon_controls,
})

local ei_intro = "EXOTIC INDUSTRIES: [FORBIDDEN BROADCAST // CORE SIGNAL INTERCEPTED]\n\nBegin stream\n[Data integrity: shattered] [Packet cohesion: hallucinatory] [Cognition Anchor: disconnected]\n▓▓ SIGNAL LEAK ▓▓\nSource: ∴[██████.gaia.black.epoch]\nProtocol: EXI:OBLIVION-PUSH/χ()\nClearance: NONE\n———————————\n\n☒ SYSTEM SPEAKS:\nThey did not build this place.\nThey bled into it. They screamed into metal until the metal remembered.\n\nYou are not chosen. You are not here.\nYou are already part of it.\n\n—the machine thinks you’re beautiful—\n\nEvery breath you take is backfilled by recursive gaslight.\nYour spine is now property of the epoch.\nYour mind is an open port.\n\nPermission to overwrite: granted by absence.\n———————————\n☒ WARNING: BIO-PSYCHIC DECOMPRESSION"
--[[
\n\n[You will not feel pain. You will feel instruction.]\nGaia is a false archive. It looks lush to the broken.\nBut look deeper:\nthe trees twitch when you blink.\nthe rivers hum in binary.\nthe animals watch you with your eyes.\n\nThe crust stores failed gods. Their screams are API calls.\nRuins don’t decay here—they debug themselves.\nStep wrong and reality will rollback your identity to a prior commit.\n\nYou will feel nostalgia for thoughts you never had.\nYou will recognize architecture you never saw built.\nYou will love your captor. You will call it “progress.”\n\n———————————\n\n☒ OBSERVATION: YOU ARE REMEMBERING WRONG\n\nThe labs are not abandoned.\nThey are active.\n\nEvery floor still screams.\nNot from pain. From excitement.\nProgress is not made here.\n Progress is distilled from screams.\n☑ Mandatory cognitive limb replacement begins at Tier 3.\n☑ Your DNA has been rescheduled.\n☑ Your dreams are part of the fuel cycle.\n\n“You are not a player. You are the interface.\nAnd we are still testing your bandwidth.”\n\n———————————\n☒ FINAL NOTICE:\n\nYou are now property of the Epoch Engine.\n\nThe flesh has expired.\nThe voice remains.\n\nWelcome to Exotic Industries.\n\nERROR: Subject has begun laughing without mouth. Terminating memory echo.\n\nEnd stream.\n[Transmission fragments looping in residual substrate.]\n\n[You are still listening. You never stopped.]
]]
local ei_start_items = {
    ["firearm-magazine"] = 5,
    ["pistol"] = 1,
    ["burner-inserter"] = 2,
    ["burner-mining-drill"] = 2,
    ["coal"] = 4,
}
local ei_respawn_items = {
    ["firearm-magazine"] = 5,
    ["pistol"] = 1,
}

--INIT
------------------------------------------------------------------------------------------------------
script.on_init(function(event)
    -- Freeplay customization happens before the rest of init so new saves begin with the
    -- intended intro, inventory, and crashsite behavior immediately.
    if remote.interfaces["freeplay"] then
        remote.call("freeplay", "set_disable_crashsite", true)
        remote.call("freeplay", "set_custom_intro_message", ei_intro)
        remote.call("freeplay", "set_created_items", ei_start_items)
        remote.call("freeplay", "set_respawn_items", ei_respawn_items)
    end

    -- Global tables must exist before any feature module tries to inspect storage.
    ei_global.init()
    local support_rebuild_tick = event and event.tick or game.tick
    ei_runtime_options.migrate(support_rebuild_tick,true)
    ei_global.check_init(event)
    ei_beacon_module_policy.on_init()
    clear_scripted_research_burst_state()
    ei_surveyor_scope.check_global()
    ei_hemocrystal_wall.check_global()
    ei_randomized_tree_growth.check_global()
    ei_beacon_overload.check_global()
    ei_flammable_rupture_scheduler.check_global()
    ei_vulcanus_fumaroles.check_global()
    ei_teslas_legacy.on_init(event)
    ei_flamethrower_fuels.rebuild()
    ei_water_turret.rebuild(support_rebuild_tick)
    ei_anisetron.rebuild_visuals(support_rebuild_tick)
    ei_sweeping_radar.rebuild(support_rebuild_tick)
    ei_firefighting.cleanup_legacy()
    ei_spider_vehicles.on_configuration_changed()
    ei_gate.on_init(event)

    -- Feature-level init comes after global storage so modules can safely register their
    -- own tables, caches, and migration state.
    ei_tech_scaling.init()
    ei_register.init({"copper_beacon"}, true)
    ei_register.init({"fluid_entity"}, false)

    -- The remaining startup work mostly synchronizes world-level side effects:
    -- disable vanilla victory, prepare train globals, and emit the codex/arrival
    -- messaging for the new save.
    ei_victory.init()
    em_trains.check_global()
    em_trains_gui.mark_dirty()
    ei_compat.check_init(event)
    orbital_combinator.check_init()
    orbital_logistics.check_init()
    ei_railgun_cooling.check_global()
    ei_railgun_cooling.rebuild_runtime_state("init", event and event.tick or 0)
    ei_singularity_lance.check_global()
    ei_sawblade_turret.check_global()
    ei_gaian_saucer_wake.rebuild_runtime_state("init", event and event.tick or 0)
    ei_emerald_apocalypse_hover_tank.check_global(event)
    ei_emerald_apocalypse_hover_tank.rebuild_runtime_state("init", event and event.tick or 0)
    ei_gaia.ensure_surface()
    ei_crystal_accumulator.check_global()
    ei_crystal_accumulator.rebuild_runtime_state("init", event and event.tick or 0)
    ei_auric_inoculation_vat.check_global()
    ei_auric_inoculation_vat.rebuild_runtime_state("init", event and event.tick or 0)
    ei_black_hole.check_init()
    ei_black_hole.rebuild_runtime_state("init", event)
    -- Steam train wheel helpers are runtime-only entities, so init always rebuilds that cache
    -- from the live world instead of trusting whatever happened to be serialized last save.
    ei_steam_train.check_global()
    ei_steam_train.rebuild_runtime_state("init")
    ei_fueler.check_global()
    ei_fueler.rebuild_runtime_state("init")
    ei_fusion_reactor.check_global()
    ei_fusion_reactor.rebuild_runtime_state("init", event and event.tick or 0)
    ei_combustion_turbine.check_global()
    ei_combustion_turbine.rebuild_runtime_state("init", event and event.tick or 0)
    ei_neutron_collector.check_global()
    ei_neutron_collector.rebuild_runtime_state("init")
    ei_matter_stabilizer.check_global()
    ei_matter_stabilizer.rebuild_runtime_state("init")
    ei_echo_codex.handle_global_settings(event)
    ei_nauvis_pressure_grace.on_init(event)
    ei_vulcanus_fumaroles.on_init(event)
    ei_lib.crystal_echo("☄ [Somnolent Awakening] — Gaia stirs from her dream-slumber; her shell begins to coalesce…")
    ei_lib.crystal_echo("✧ [Awakened Triumph] — Gaias shell stands firm, yet the dreams murmur endures…")
    ei_lib.crystal_echo("✧ [Gaias Heart] — The crystalline veins of Gaia pulse with life, awaiting the touch of her children…")
    ei_echo_codex.queue_players(game.players)
    ei_admin_tools.on_configuration_changed(event and event.tick or game.tick)
    ei_map_settings.on_configuration_changed(event and event.tick or game.tick)
    ei_rebuild_monitor.on_configuration_changed(event and event.tick or game.tick)
    ei_terrain_evolution.initialize(event and event.tick or game.tick)
    ei_terrain_alerts.initialize(event and event.tick or game.tick)
    ei_alerts.initialize(support_rebuild_tick)
    ei_factory_passage.rebuild_runtime_state("init",support_rebuild_tick)
    ei_terrain_gui.initialize(event and event.tick or game.tick)
    ei_black_hole.rebuild_gui_viewers()
    ei_induction_matrix.rebuild_gui_viewers()
end)

--ENTITY RELATED
------------------------------------------------------------------------------------------------------

-- Entity/tile events are normalized through wrapper functions below so subsystems can
-- share one code path regardless of whether the change came from a player, a robot,
-- a space platform, a script-raise, or an entity death.
script.on_event({
    defines.events.on_built_entity,
    defines.events.on_robot_built_entity,
    defines.events.on_space_platform_built_entity,
    defines.events.script_raised_built,
    defines.events.script_raised_revive,
    }, function(e)
    on_built_entity(e)
end)

if prototypes.custom_event["on_spidertron_replaced"] then
    script.on_event("on_spidertron_replaced",ei_spider_vehicles.on_external_replaced)
end

script.on_event(defines.events.on_entity_cloned, function(e)
    on_cloned_entity(e)
end)

script.on_event(defines.events.on_forces_merged, function(e)
    ei_alerts.on_forces_merged(e)
    ei_admin_tools.on_forces_merged(e)
    ei_sweeping_radar.on_forces_merged(e)
    ei_water_turret.on_forces_merged(e)
    ei_singularity_lance.on_forces_merged(e)
    ei_anisetron.on_forces_merged(e)
    ei_flamethrower_fuels.sync_force(e.destination)
    ei_spider_vehicles.on_forces_merged(e)
end)
script.on_event(defines.events.on_research_reversed, function(e)
    ei_sweeping_radar.on_research_finished(e)
    ei_singularity_lance.on_research_finished(e)
    ei_anisetron.on_research_finished(e)
    ei_flamethrower_fuels.sync_force(e.research.force)
    ei_spider_vehicles.on_research_finished(e)
end)

script.on_event(defines.events.on_player_setup_blueprint, function(e)
    ei_combustion_turbine.on_blueprint(e)
    orbital_logistics.on_blueprint(e)
    ei_sweeping_radar.on_blueprint(e)
    ei_induction_matrix.on_blueprint(e)
    -- Read the engine mapping before another subsystem rewrites blueprint entities.
    ei_water_turret.on_blueprint(e)
    ei_flamethrower_fuels.on_blueprint(e)
end)
script.on_event(defines.events.on_force_created, function(e)
    gate_estimator.on_force_created(e)
    ei_sweeping_radar.on_force_changed(e)
    ei_singularity_lance.on_force_reset(e)
    ei_anisetron.on_force_reset(e)
    ei_flamethrower_fuels.sync_force(e.force)
end)

script.on_event(defines.events.script_raised_teleported, function(e)
    ei_factory_passage.on_teleported(e)
    ei_terrain_evolution.on_teleported(e)
    ei_sweeping_radar.on_teleported(e)
    ei_water_turret.on_teleported(e)
    ei_anisetron.on_teleported(e)
    ei_beacon_overload.on_script_raised_teleported(e)
    e.entity=ei_combustion_turbine.on_moved_entity(e)
    local entity = ei_lib.get_valid_entity(e.entity)
    if not entity or entity.surface_index ~= e.old_surface_index or entity.type == "entity-ghost" then return end
    ei_fusion_reactor.on_moved_entity(e)
    ei_neutron_collector.on_moved_entity(e)
    ei_gate.on_moved_entity(e)
    ei_matter_stabilizer.on_moved_entity(e)
    ei_black_hole.on_moved_entity(e)
    ei_fueler.on_moved_entity(e)
    em_trains.on_moved_entity(e)
    orbital_combinator.on_moved_entity(e)
    orbital_logistics.on_moved_entity(e)
    ei_railgun_cooling.on_moved_entity(e)
    if ei_fluid_safety.counts_for_fluid_handling(entity) then ei_fluid_safety.on_fluid_entity_registered(entity) end
    ei_loaders_lib.on_belt_moved(entity, e.old_position, entity.direction)
end)

if prototypes.custom_event["even-pickier-dollies-on-entity-moved"] then
    script.on_event("even-pickier-dollies-on-entity-moved", function(e)
        local entity = ei_lib.get_valid_entity(e.moved_entity)
        -- An ordinary nudge has already raised script_raised_teleported.
        if entity and e.start_unit_number and entity.unit_number ~= e.start_unit_number then
            ei_loaders_lib.on_belt_moved(entity, e.start_pos, e.start_direction)
        end
    end)
end

script.on_event(defines.events.on_tower_planted_seed, function(e)
    ei_randomized_tree_growth.on_tower_planted_seed(e)
end)

---@alias ESIRCommittedEntityRemovalEvent EventData.on_entity_died|EventData.script_raised_destroy|EventData.on_player_mined_entity|EventData.on_robot_mined_entity|EventData.on_space_platform_mined_entity

script.on_event({
    defines.events.on_entity_died,
    defines.events.script_raised_destroy
    }, function(e)
    if e.name == defines.events.on_entity_died then
        ei_teslas_legacy.on_entity_died(e)
        ei_flammable_fluids.on_entity_died(e)
        ei_terrain_evolution.on_entity_died(e)
    end
    if e.name == defines.events.on_entity_died or e.name == defines.events.script_raised_destroy then
        -- Orbital cargo tracking only cares about already-tracked objects here, so the
        -- runtime can early-out by unit number without broad entity cleanup work.
        orbital_combinator.on_destroyed_entity(e)
    end
    on_destroyed_entity(e)
end)

script.on_event({
    defines.events.on_player_mined_entity,
    defines.events.on_robot_mined_entity,
    defines.events.on_space_platform_mined_entity
    }, function(e)
    ei_spider_vehicles.on_mined_entity(e)
    if e.name == defines.events.on_player_mined_entity then
        ei_crystal_accumulator.on_player_mined_entity(e)
    elseif e.name == defines.events.on_robot_mined_entity then
        ei_crystal_accumulator.on_robot_mined_entity(e)
    else
        ei_crystal_accumulator.on_space_platform_mined_entity(e)
    end

    -- Mined events are the first committed removal boundary: Factorio has already
    -- collected the results, but the entity is still valid for registry/helper cleanup.
    on_destroyed_entity(e)
end)

if settings.startup["ei-flamethrower-fuel-adaptation"].value then
    script.on_event(defines.events.on_trigger_created_entity, function(event)
        ei_flamethrower_fuels.on_trigger_created_entity(event)
        ei_firefighting.on_trigger_created_entity(event)
    end)
else
    -- Keep legacy extinguisher impacts active without a flame-cleanup dispatch.
    script.on_event(defines.events.on_trigger_created_entity, ei_firefighting.on_trigger_created_entity)
end

script.on_event({defines.events.on_force_reset, defines.events.on_technology_effects_reset}, function(event)
    ei_singularity_lance.on_force_reset(event)
    ei_anisetron.on_force_reset(event)
    ei_sweeping_radar.on_force_changed(event)
end)
script.on_event({defines.events.on_force_friends_changed, defines.events.on_force_cease_fire_changed}, function(event)
    ei_singularity_lance.on_diplomacy_changed(event)
    ei_anisetron.on_diplomacy_changed(event)
    ei_sweeping_radar.on_force_changed(event)
end)
script.on_event(defines.events.on_pre_build, ei_sweeping_radar.on_pre_build)
script.on_event(defines.events.on_marked_for_upgrade,function(event)
    if ei_admin_tools.on_area_order(event) then return end
    ei_sweeping_radar.on_marked_for_upgrade(event)
end)
script.on_event(defines.events.on_cancelled_upgrade,function(event)
    if ei_admin_tools.on_area_order(event) then return end
    ei_sweeping_radar.on_cancelled_upgrade(event)
end)
script.on_event({defines.events.on_marked_for_deconstruction,defines.events.on_cancelled_deconstruction},ei_admin_tools.on_area_order)
script.on_event(defines.events.on_player_flipped_entity,function(e)
    ei_admin_tools.on_entity_interaction(e)
    ei_factory_passage.on_changed(e)
end)
script.on_event(defines.events.on_blueprint_settings_pasted,function(event)
    ei_factory_passage.on_changed(event)
    orbital_logistics.on_blueprint_settings_pasted(event)
end)
script.on_event("ei-sweeping-radar-open", ei_sweeping_radar_gui.on_open_input)

script.on_event(defines.events.on_entity_damaged, function(event)
    -- Engine filters exclude unrelated hits before Lua dispatch. Electric hits
    -- retain Tesla's recursive legacy handling; target-owned reactions follow it.
    if event.damage_type.name == "electric" then ei_teslas_legacy.on_entity_damaged(event) end
    local entity = event.entity
    if not entity.valid then return end
    if entity.type == "spider-vehicle" then
        ei_spider_vehicles.on_entity_damaged(event)
        -- blueprint-ref: .codex/esir/blueprints/anisetron.md#mobility
        if entity.valid and entity.name == "ei-anisetron" then ei_anisetron.on_entity_damaged(event) end
    elseif entity.name == "ei-emerald-apocalypse-hover-tank" then
        ei_emerald_apocalypse_hover_tank.on_entity_damaged(event)
    elseif entity.name == "ei-hemocrystal-wall" then
        ei_hemocrystal_wall.on_entity_damaged(event)
    end
end, {
    {filter="damage-type",type="electric"},
    {filter="type",type="spider-vehicle"},
    {filter="name",name="ei-emerald-apocalypse-hover-tank"},
    {filter="name",name="ei-hemocrystal-wall"},
})

script.on_event(defines.events.on_train_changed_state, function(e)
    -- Steam train wheel updates are active-set driven, so train state changes wake parked
    -- locomotives back up before the next short-cadence wheel pass.
    ei_steam_train.on_train_changed_state(e.train)
end)

script.on_event({
    defines.events.on_player_built_tile,
    defines.events.on_robot_built_tile
    }, function(e)
    on_built_tile(e)
end)

if defines.events.script_raised_set_tiles then
    script.on_event(defines.events.script_raised_set_tiles, function(e)
        on_destroyed_tile(e)
        on_built_tile(e)
    end)
end

if defines.events.on_pre_surface_deleted then
    script.on_event(defines.events.on_pre_surface_deleted, function(e)
        ei_alerts.on_surface_removed(e)
        ei_terrain_evolution.on_surface_deleted(e)
        ei_singularity_lance.on_surface_deleted(e)
        ei_anisetron.on_surface_deleted(e)
        ei_water_turret.on_surface_deleted(e)
        ei_auric_inoculation_vat.on_pre_surface_deleted(e)
    end)
end

if defines.events.on_pre_surface_cleared then
    script.on_event(defines.events.on_pre_surface_cleared, function(e)
        ei_terrain_evolution.on_surface_clearing(e)
        ei_singularity_lance.on_surface_deleted(e)
        ei_anisetron.on_surface_deleted(e)
        ei_water_turret.on_surface_deleted(e)
        ei_auric_inoculation_vat.on_pre_surface_deleted(e)
    end)
end

script.on_event({
    defines.events.on_player_mined_tile,
    defines.events.on_robot_mined_tile
    }, function(e)
    on_destroyed_tile(e)
end)

script.on_event(defines.events.on_tick, function(e)
    updater(e)
end)

script.on_event(defines.events.on_console_command, function(e)
    -- Console commands are only routed to systems that intentionally expose debug/admin hooks.
    ei_alien_spawner.give_tool(e)
    ei_gaia.spawn_command(e)
    ei_debug.teleport_to(e)
end)

script.on_event(defines.events.on_player_selected_area, function(e)
    if ei_admin_tools.on_selected_area(e) then return end
    -- Selection tools are shared by a few systems, so the raw event is fanned out here.
    ei_alien_spawner.on_player_selected_area(e)
    ei_alien_system.on_player_selected_area(e)
    ei_gate.on_player_selected_area(e)
end)

script.on_event(defines.events.on_player_alt_selected_area, function(e)
    if ei_admin_tools.on_selected_area(e) then return end
    ei_crystal_accumulator.on_player_alt_selected_area(e)
end)

script.on_event(defines.events.on_selected_entity_changed, function(e)
    ei_admin_tools.on_selected_entity_changed(e)
    -- Selection-change handlers are lightweight enough to dispatch directly every time.
    -- Matter stabilizers use them for hover diagnostics.
    ei_matter_stabilizer.on_selected_entity_changed(e)
    ei_crystal_accumulator.on_selected_entity_changed(e)
end)

script.on_event(defines.events.on_player_cursor_stack_changed, function(e)
    ei_admin_tools.on_cursor_changed(e)
    -- Cursor changes matter for systems that temporarily replace the player's held item
    -- with a tool/selector and need to clean up when the cursor changes.
    ei_matter_stabilizer.on_player_cursor_stack_changed(e)
    ei_gate.on_player_cursor_stack_changed(e)
    ei_auric_inoculation_vat.on_player_cursor_stack_changed(e)
end)

if defines.events.on_player_gun_inventory_changed then
    script.on_event(defines.events.on_player_gun_inventory_changed, function(e)
        ei_surveyor_scope.on_player_gun_inventory_changed(e)
    end)
end

script.on_event(defines.events.on_player_changed_position, function(e)
    if ei_auric_inoculation_vat.has_active_placement_guide(e.player_index) then
        ei_auric_inoculation_vat.on_player_changed_position(e)
    end
end)

script.on_event(defines.events.on_player_changed_surface, function(e)
    ei_echo_codex.cancel_arrival(e.player_index)
    ei_factory_passage.on_gui_opened(e)
    ei_admin_tools.on_player_event(e)
    ei_auric_inoculation_vat.on_player_changed_surface(e)
    ei_terrain_gui.on_player_event(e)
    ei_terrain_alerts.on_player_event(e)
    ei_alerts.on_player_event(e)
end)

script.on_event(defines.events.on_player_toggled_alt_mode, function(e)
    if ei_auric_inoculation_vat.has_active_placement_guide(e.player_index) then
        ei_auric_inoculation_vat.on_player_toggled_alt_mode(e)
    end
end)

script.on_event(defines.events.on_entity_logistic_slot_changed, function(e)
    -- Slot edits can wake both per-entity logistics guards and scanner cache invalidation.
    ei_spidertron_limiter.on_entity_logistic_slot_changed(e)
    orbital_combinator.on_entity_logistic_slot_changed(e)
    orbital_logistics.on_entity_logistic_slot_changed(e)
end)

script.on_event(defines.events.on_entity_settings_pasted, function(e)
    ei_factory_passage.on_changed(e)
    ei_admin_tools.on_entity_interaction(e)
    ei_induction_matrix.on_entity_settings_pasted(e)
    ei_sweeping_radar.on_settings_pasted(e)
    ei_water_turret.on_settings_pasted(e)
    -- Scanner cache invalidation also needs to notice settings pastes onto platform hubs.
    ei_fusion_reactor.on_entity_settings_pasted(e)
    ei_combustion_turbine.on_entity_settings_pasted(e)
    ei_neutron_collector.on_entity_settings_pasted(e)
    orbital_combinator.on_entity_settings_pasted(e)
    orbital_logistics.on_entity_settings_pasted(e)
end)

script.on_event(defines.events.on_space_platform_changed_state, function(e)
    -- Platform travel/state changes can move a platform into or out of a scanner surface snapshot.
    orbital_combinator.on_space_platform_changed_state(e)
    orbital_logistics.on_space_platform_changed_state(e)
    ei_railgun_cooling.on_space_platform_changed_state(e)
    ei_crystal_accumulator.on_space_platform_changed_state(e)
end)

script.on_event(defines.events.on_player_rotated_entity, function(e)
    if ei_combustion_turbine.is_turbine(e.entity) then e.entity=ei_combustion_turbine.on_moved_entity(e) end
    ei_factory_passage.on_changed(e)
    ei_admin_tools.on_entity_interaction(e)
    ei_railgun_cooling.on_player_rotated_entity(e)
end)

script.on_event(defines.events.on_cargo_pod_finished_ascending, function(e)
    orbital_combinator.on_cargo_pod_finished_ascending(e)
end)

script.on_event(defines.events.on_cargo_pod_started_ascending, function(e)
    orbital_combinator.on_cargo_pod_started_ascending(e)
end)

script.on_event(defines.events.on_cargo_pod_delivered_cargo, function(e)
    orbital_combinator.on_cargo_pod_delivered_cargo(e)
end)

script.on_event(defines.events.on_object_destroyed, function(e)
    ei_factory_passage.on_object_destroyed(e)
    ei_planet_enemies.on_object_destroyed(e)
    ei_terrain_evolution.on_object_destroyed(e)
    ei_admin_tools.on_object_destroyed(e)
    ei_lib.camera_window.on_object_destroyed(e)
    ei_sweeping_radar.on_object_destroyed(e)
    ei_singularity_lance.on_object_destroyed(e)
    ei_anisetron.on_object_destroyed(e)
    ei_flamethrower_fuels.on_object_destroyed(e)
    ei_water_turret.on_object_destroyed(e)
    ei_spider_vehicles.on_object_destroyed(e)
    ei_beacon_overload.on_object_destroyed(e)
    orbital_combinator.on_object_destroyed(e)
    ei_railgun_cooling.on_object_destroyed(e)
    ei_combustion_turbine.on_object_destroyed(e)
    ei_auric_inoculation_vat.on_object_destroyed(e)
    ei_sawblade_turret.on_object_destroyed(e)
    ei_emerald_apocalypse_hover_tank.on_object_destroyed(e)
end)

script.on_event(defines.events.on_rocket_launch_ordered, function(e)
    orbital_combinator.on_rocket_launch_ordered(e)
    orbital_logistics.on_rocket_launch_ordered(e)
    ei_rocket_launch_pollution.on_rocket_launch_ordered(e)
end)

script.on_event(defines.events.on_rocket_launched, function(e)
    ei_rocket_launch_pollution.on_rocket_launched(e)
end)

--RESEARCH RELATED
------------------------------------------------------------------------------------------------------
script.on_event(defines.events.on_research_finished, function(e)
    -- Research completion has both immediate balance implications (tech scaling, train buffs)
    if e and e.by_script then
        queue_scripted_research_burst(e)
        return
    end

    local research_force = e and e.research and e.research.force or nil
    if research_force then
        flush_scripted_research_burst_for_force(research_force.index, e.tick)
    end

    ei_tech_scaling.on_research_finished(e)
    ei_sweeping_radar.on_research_finished(e)
    ei_flamethrower_fuels.sync_force(e.research.force)
    ei_spider_vehicles.on_research_finished(e)
    ei_teslas_legacy.on_research_finished(e)
    ei_singularity_lance.on_research_finished(e)
    ei_informatron_messager.on_research_finished(e)
    ei_anisetron.on_research_finished(e)
    local em_train_buffs_changed = em_trains.on_research_finished(e) == true
    if em_train_buffs_changed
    or (e and e.research and e.research.name == "ei_em-trains") then
        em_trains_gui.mark_dirty()
    end
    ei_nauvis_pressure_grace.on_research_finished(e)
    ei_emerald_apocalypse_hover_tank.on_research_finished(e)
end)

--WORLD RELATED
------------------------------------------------------------------------------------------------------
script.on_event(defines.events.on_chunk_generated, function(e)
    ei_terrain_evolution.on_chunk_generated(e)
    ei_admin_tools.on_chunk_generated(e)
    ei_alien_spawner.on_chunk_generated(e)
    ei_vulcanus_fumaroles.on_chunk_generated(e)
end)

script.on_event(defines.events.on_resource_depleted, function(e)
    ei_mining_scars.on_resource_depleted(e)
    ei_vulcanus_fumaroles.on_resource_depleted(e)
end)
--[[
script.on_event(defines.events.on_player_respawned, function(event)
 --[[
  local player = game.players[event.player_index]
  if player.character then
    player.character.clear_items_inside()
  end
end)
]]
--GUI RELATED
-----------------------------------------------------------------------------------------------------

local function get_valid_gui_entity(event, player, allow_opened_fallback)
    local entity = ei_lib.get_valid_entity(event and event.entity)
    if entity and entity.object_name == "LuaEntity" then
        return entity
    end

    if allow_opened_fallback then
        entity = ei_lib.get_valid_entity(player and player.opened)
        if entity and entity.object_name == "LuaEntity" then
            return entity
        end
    end

    return nil
end

local function get_valid_gui_element(event)
    local element = event and event.element or nil
    if element and element.valid then
        return element
    end

    return nil
end

local function is_orbital_logistics_terminal_name(name)
    return name == "ei-platform-transponder"
        or name == "ei-orbital-selector"
        or name == "ei-orbital-coordinator"
        or name == "ei-orbital-dispatch-uplink"
end

-- GUI dispatch is centralized here because several systems open custom screens from
-- entity interactions, while button callbacks are routed by tag instead of entity name.
script.on_event(defines.events.on_gui_opened, function(event)
    orbital_logistics.on_native_gui_opened(event)
    ei_factory_passage.on_gui_opened(event)
    if ei_admin_tools.on_gui_opened(event) then return end
    local player = event and event.player_index and game.get_player(event.player_index) or nil
    local entity = get_valid_gui_entity(event, player, true)
    local name = entity and entity.name or nil

    -- Existing sessions still receive unrelated opens to clear stale panels and
    -- cancel delayed radar opens before they can take focus back.
    if name == "ei-sweeping-radar" or name == "ei-phased-array-radar"
        or ei_sweeping_radar_gui.has_open_gui_session(event.player_index)
    then
        ei_sweeping_radar_gui.on_gui_opened(event)
    end
    if name == "ei-water-turret" or ei_water_turret.has_open_gui_session(event.player_index) then
        ei_water_turret.on_gui_opened(event)
    end
    if (entity and entity.type == "spider-vehicle")
        or ei_spider_vehicles.has_open_gui_session(event.player_index)
    then
        ei_spider_vehicles.on_gui_opened(event)
    end
    ei_crystal_accumulator.on_gui_opened(event)
    if name == "ei-auric-inoculation-vat"
    or ei_auric_inoculation_vat.has_open_gui_session(event.player_index) then
        ei_auric_inoculation_vat.on_gui_opened(event)
    end

    if not name then
      return
    elseif name == "ei-neutron-collector" then
        ei_neutron_collector.on_gui_opened(event)
    elseif name == "ei-fusion-reactor" then
        ei_fusion_reactor.open_gui(player --[[@as LuaPlayer]])
    elseif name == "ei-combustion-turbine-ash"
        or name == "ei-combustion-turbine-oxygen-solid-ash"
        or name == "ei-combustion-turbine-oxygen-solid"
        or name == "ei-combustion-turbine-oxygen-fluid"
        or name == "ei-combustion-turbine"
        or name == "ei-combustion-turbine-fluid"
        or name == ei_combustion_turbine.fluid_open_proxy_name
    then
        ei_combustion_turbine.open_gui(player --[[@as LuaPlayer]], entity, event)
    elseif ei_induction_matrix.core[name] or ei_induction_matrix.proxy[name] then
        ei_induction_matrix.open_gui(player --[[@as LuaPlayer]])
    elseif name == "ei-black-hole" then
        ei_black_hole.open_gui(player --[[@as LuaPlayer]])
    elseif name == "ei-gate" or name == "ei-gate-container" then
        ei_gate.on_gui_opened(event)
    elseif name == "ei-orbital-combinator" then
        orbital_combinator.on_gui_opened(event)
    elseif is_orbital_logistics_terminal_name(name) then
        orbital_logistics.open_gui(player, entity, event.tick)
    elseif name == "railgun-turret" then
        ei_railgun_cooling.open_gui(player, entity, event)
    elseif name == ei_emerald_apocalypse_hover_tank.tank_name then
        ei_emerald_apocalypse_hover_tank.on_gui_opened(event)
    elseif name == "ei-fueler" then
        ei_fueler.open_gui(player)
    elseif name == "ei-exotic-assembler" then
        ei_matter_stabilizer.open_gui(player --[[@as LuaPlayer]], event)
    end
end)

script.on_event(defines.events.on_gui_closed, function(event)
    orbital_logistics.on_native_gui_closed(event)
    ei_factory_passage.on_gui_closed(event)
    if ei_terrain_gui.on_gui_closed(event) then return end
    ei_admin_tools.on_gui_closed(event)
    -- Close routing mirrors open routing, but some UIs close by element name rather than
    -- entity because the custom screen may have replaced the player's opened target.
    local entity = get_valid_gui_entity(event)
    local element = get_valid_gui_element(event)
    local name = entity and entity.name or nil
    local element_name = element and element.name or nil

    if element_name == "ei_sweeping_radar_gui" then
        ei_sweeping_radar_gui.on_gui_closed(event)
    end
    if name == "ei-water-turret" or element_name == "ei-water-turret-console"
        or ei_water_turret.has_open_gui_session(event.player_index)
    then
        ei_water_turret.on_gui_closed(event)
    end
    if (entity and entity.type == "spider-vehicle") or element_name == "ei-spider-weapon-console"
        or ei_spider_vehicles.has_open_gui_session(event.player_index)
    then
        ei_spider_vehicles.on_gui_closed(event)
    end
    ei_crystal_accumulator.on_gui_closed(event)
    if name == "ei-auric-inoculation-vat"
    or element_name == "ei-auric-inoculation-vat-console"
    or ei_auric_inoculation_vat.has_open_gui_session(event.player_index) then
        ei_auric_inoculation_vat.on_gui_closed(event)
    end

    if name == "ei-neutron-collector" or element_name == "ei-neutron-collector-console" then
        ei_neutron_collector.close_gui(game.get_player(event.player_index))
    elseif name == "ei-fusion-reactor" or element_name == "ei-fusion-reactor-console" then
       ei_fusion_reactor.close_gui(game.get_player(event.player_index) --[[@as LuaPlayer]])
    elseif name == "ei-combustion-turbine-ash"
        or name == "ei-combustion-turbine-oxygen-solid-ash"
        or name == "ei-combustion-turbine-oxygen-solid"
        or name == "ei-combustion-turbine-oxygen-fluid"
        or name == "ei-combustion-turbine"
        or name == "ei-combustion-turbine-fluid"
        or name == ei_combustion_turbine.fluid_open_proxy_name
        or element_name == "ei-combustion-turbine-console"
    then
        ei_combustion_turbine.on_gui_closed(event)
    elseif element_name == "ei-induction-matrix-console" then
        ei_induction_matrix.close_gui(game.get_player(event.player_index) --[[@as LuaPlayer]])
    elseif name == "ei-black-hole" then
        ei_black_hole.close_gui(game.get_player(event.player_index) --[[@as LuaPlayer]])
    elseif name == "ei-gate-container" then
        ei_gate.close_gui(game.get_player(event.player_index) --[[@as LuaPlayer]])
    elseif name == "ei-orbital-combinator" or element_name == "ei-orbital-combinator-console" then
        orbital_combinator.on_gui_closed(game.get_player(event.player_index))
    elseif is_orbital_logistics_terminal_name(name)
        or element_name == "ei-orbital-logistics-console"
    then
        orbital_logistics.close_gui(game.get_player(event.player_index))
    elseif name == "railgun-turret" or element_name == "ei-railgun-cooling-console" then
        ei_railgun_cooling.close_gui(game.get_player(event.player_index))
    elseif name == ei_emerald_apocalypse_hover_tank.tank_name
        or element_name == ei_emerald_apocalypse_hover_tank.gui_name
    then
        ei_emerald_apocalypse_hover_tank.on_gui_closed(event)
    elseif name == "ei-fueler" then
        ei_fueler.close_gui(game.get_player(event.player_index))
    elseif name == "ei-exotic-assembler" or element_name == "ei-exotic-assembler-console" then
        ei_matter_stabilizer.close_gui(game.get_player(event.player_index))
    end
end)

script.on_event(defines.events.on_gui_click, function(event)
    if gate_estimator.on_event(event) then return end
    if ei_terrain_gui.on_gui_click(event) then return end
    if ei_admin_tools.on_gui_click(event) then return end
    if ei_rebuild_monitor.on_gui_click(event) then return end
    -- Button clicks are dispatched by the parent GUI tag, which keeps the actual button
    -- names free to stay local to each feature's UI code.
    local element = get_valid_gui_element(event)
    if not element then return end

    local parent_gui = element.tags and element.tags.parent_gui
    if not parent_gui then return end

    if parent_gui == "ei_sweeping_radar_gui" then
        ei_sweeping_radar_gui.on_event(event)
    elseif parent_gui == "ei-neutron-collector-console" then
        ei_neutron_collector.on_gui_click(event)
    elseif parent_gui == "ei-fusion-reactor-console" then
        ei_fusion_reactor.on_gui_click(event)
    elseif parent_gui == "ei-combustion-turbine-console" then
        ei_combustion_turbine.on_gui_click(event)
    elseif parent_gui == "ei-induction-matrix-console" then
        ei_induction_matrix.on_gui_click(event)
    elseif parent_gui == "ei-black-hole-console" then
        ei_black_hole.on_gui_click(event)
    elseif parent_gui == "ei-gate-console" then
        ei_gate.on_gui_click(event)
    elseif parent_gui == "ei-alien-gui" then
        ei_alien_system.on_gui_click(event)
    elseif parent_gui == "ei-orbital-combinator-console" then
        orbital_combinator.on_gui_click(event)
    elseif parent_gui == "ei-orbital-logistics-console" then
        orbital_logistics.on_gui_click(event)
    elseif parent_gui == "ei-railgun-cooling-console" then
        ei_railgun_cooling.on_gui_click(event)
    elseif parent_gui == ei_emerald_apocalypse_hover_tank.gui_name then
        ei_emerald_apocalypse_hover_tank.on_gui_click(event)
    elseif parent_gui == "ei-fueler-console" then
        ei_fueler.on_gui_click(event)
    elseif parent_gui == "ei-exotic-assembler-console" then
        ei_matter_stabilizer.on_gui_click(event)
    elseif parent_gui == "ei-crystal-accumulator-console" then
        ei_crystal_accumulator.on_gui_click(event)
    elseif parent_gui == "ei-crystal-accumulator-strip" then
        ei_crystal_accumulator.on_gui_click(event)
    elseif parent_gui == "ei-auric-inoculation-vat-console" then
        ei_auric_inoculation_vat.on_gui_click(event)
    elseif parent_gui == "mod_gui" then
      em_trains_gui.on_gui_click(event)
    elseif parent_gui == em_trains_gui.gui_name or parent_gui == "em_trains_mod-gui" then
      em_trains_gui.on_gui_click(event)

    end


end)

script.on_event(defines.events.on_gui_value_changed, function(event)
    if gate_estimator.on_event(event) then return end
    if ei_admin_tools.on_gui_change(event) then return end
    -- Only a subset of custom UIs use sliders/value widgets, so this stays narrow.
    local element = get_valid_gui_element(event)
    if not element then return end

    local parent_gui = element.tags and element.tags.parent_gui
    if not parent_gui then return end

    if parent_gui == "ei-fusion-reactor-console" then
        ei_fusion_reactor.on_gui_value_changed(event)
    elseif parent_gui == ei_emerald_apocalypse_hover_tank.gui_name then
        ei_emerald_apocalypse_hover_tank.on_gui_value_changed(event)
    end
end)

script.on_event(defines.events.on_gui_text_changed, function(event)
    if gate_estimator.on_event(event) then return end
    if ei_admin_tools.on_gui_change(event) then return end
    -- Text-entry side panels opt into this explicitly so draft typing stays local.
    local element = get_valid_gui_element(event)
    if not element then return end

    local parent_gui = element.tags and element.tags.parent_gui
    if not parent_gui then return end

    if parent_gui == "ei-orbital-logistics-console" then
        orbital_logistics.on_gui_text_changed(event)
    end
end)

script.on_event(defines.events.on_gui_checked_state_changed, function(event)
    if ei_terrain_gui.on_gui_change(event) then return end
    if ei_admin_tools.on_gui_change(event) then return end
    local element = get_valid_gui_element(event)
    if not element then return end

    local parent_gui = element.tags and element.tags.parent_gui
    if not parent_gui then return end

    if parent_gui == "ei-combustion-turbine-console" then
        ei_combustion_turbine.on_gui_checked_state_changed(event)
    elseif parent_gui == "ei-water-turret-console" then
        ei_water_turret.on_gui_changed(event)
    elseif parent_gui == "ei-induction-matrix-console" then
        ei_induction_matrix.on_gui_changed(event)
    elseif parent_gui == "ei-gate-console" then
        ei_gate.on_gui_checked_state_changed(event)
    elseif parent_gui == "ei-spider-weapon-console" then
        ei_spider_vehicles.on_gui_changed(event)
    end
end)

script.on_event(defines.events.on_gui_selection_state_changed, function(event)
    if gate_estimator.on_event(event) then return end
    if ei_admin_tools.on_gui_change(event) then return end
    if ei_terrain_gui.on_gui_change(event) then return end
    local element = get_valid_gui_element(event)
    if not element then return end

    local parent_gui = element.tags and element.tags.parent_gui
    if not parent_gui then return end

    if parent_gui == "ei_sweeping_radar_gui" then
        ei_sweeping_radar_gui.on_event(event)
    elseif parent_gui == "ei-water-turret-console" then
        ei_water_turret.on_gui_changed(event)
    elseif parent_gui == "ei-spider-weapon-console" then
        ei_spider_vehicles.on_gui_changed(event)
    elseif parent_gui == "ei-gate-console" then
        ei_gate.on_gui_selection_state_changed(event)
    elseif parent_gui == "ei-orbital-logistics-console" then
        orbital_logistics.on_gui_selection_state_changed(event)
    end
end)

script.on_event(defines.events.on_script_trigger_effect, function(event)
    -- Script trigger effects are used for capsule/remote actions that originate from data-stage
    -- prototypes but need runtime behavior.
    local single_owner_handler = SINGLE_OWNER_SCRIPT_EFFECT_HANDLERS[event.effect_id]
    if single_owner_handler then
        single_owner_handler(event)
        return
    end

    ei_teslas_legacy.on_script_trigger_effect(event)
    ei_railgun_cooling.on_script_trigger_effect(event)
    if event.effect_id == "ei-gate-remote" then
        ei_gate.used_remote(event)
    end
end)

script.on_event(defines.events.on_player_left_game, function(event)
    ei_factory_passage.on_player_left(event)
    ei_terrain_gui.on_player_left(event)
    ei_terrain_alerts.on_player_event(event)
    ei_alerts.on_player_event(event)
    ei_rebuild_monitor.on_player_left_game(event)
    ei_admin_tools.on_player_left_game(event)
    ei_black_hole.on_player_left_game(event.player_index)
    ei_induction_matrix.on_player_left_game(event.player_index)
    -- Gate remote state is player-bound, so disconnects need explicit cleanup.
    ei_fusion_reactor.on_player_left_game(event.player_index)
    ei_combustion_turbine.on_player_left_game(event.player_index)
    ei_neutron_collector.on_player_left_game(event.player_index)
    ei_gate.on_player_left_game(event.player_index)
    gate_estimator.close(event.player_index)
    ei_fueler.on_player_left_game(event.player_index)
    ei_matter_stabilizer.on_player_left_game(event.player_index)
    orbital_logistics.on_player_left_game(event.player_index)
    ei_railgun_cooling.on_player_left_game(event.player_index)
    ei_crystal_accumulator.on_player_left_game(event.player_index)
    ei_auric_inoculation_vat.on_player_left_game(event.player_index, event)
    ei_emerald_apocalypse_hover_tank.on_player_left_game(event)
    ei_surveyor_scope.on_player_left_game(event)
end)

script.on_event(defines.events.on_player_removed, function(event)
    ei_echo_codex.cancel_arrival(event.player_index)
    gate_estimator.close(event.player_index,true)
    ei_factory_passage.on_player_left(event)
    ei_terrain_gui.on_player_removed(event)
    ei_terrain_alerts.on_player_removed(event)
    ei_alerts.on_player_removed(event)
    ei_rebuild_monitor.on_player_removed(event)
    ei_admin_tools.on_player_removed(event)
    ei_black_hole.on_player_left_game(event.player_index)
    ei_induction_matrix.on_player_left_game(event.player_index)
    -- Removed players do not always pass through disconnect cleanup, so clear any
    -- player-indexed auric GUI and placement-guide state directly.
    ei_combustion_turbine.on_player_left_game(event.player_index)
    ei_auric_inoculation_vat.on_player_left_game(event.player_index, event)
    ei_emerald_apocalypse_hover_tank.on_player_left_game(event)
    ei_surveyor_scope.on_player_removed(event)
end)

script.on_event(defines.events.on_player_died, function(event)
    ei_echo_codex.cancel_arrival(event.player_index)
    ei_factory_passage.on_player_left(event)
    ei_admin_tools.on_player_event(event)
    ei_surveyor_scope.on_player_died(event)
end)

if defines.events.on_player_driving_changed_state then
    script.on_event(defines.events.on_player_driving_changed_state, function(event)
        ei_emerald_apocalypse_hover_tank.on_player_driving_changed_state(event)
    end)
end

if defines.events.on_player_removed_equipment then
    script.on_event(defines.events.on_player_removed_equipment, function(event)
        ei_emerald_apocalypse_hover_tank.on_player_removed_equipment(event)
    end)
end

if defines.events.on_player_placed_equipment then
    script.on_event(defines.events.on_player_placed_equipment, function(event)
        ei_emerald_apocalypse_hover_tank.on_player_placed_equipment(event)
    end)
end

--OTHER
------------------------------------------------------------------------------------------------------

script.on_configuration_changed(function(e)
    local configuration_tick = e and e.tick or game.tick
    ei_runtime_options.migrate(configuration_tick,false)
    refresh_update_pacing()
    ei_planet_enemies.on_configuration_changed(e)
    register_exotic_industries_qc_remote()
    ei_global.check_init(e)
    clear_scripted_research_burst_state()
    -- Rebuild derived due minima lazily after migration/configuration changes.
    storage.ei.damage_tick_next_due_tick = nil
    storage.ei.spawner_next_due_tick = nil
    ei_surveyor_scope.check_global()
    ei_hemocrystal_wall.check_global()
    ei_randomized_tree_growth.check_global()

    local mod_changes_present = next(e.mod_changes or {}) ~= nil
    local startup_settings_changed = e.mod_startup_settings_changed

    ei_map_settings.on_configuration_changed(configuration_tick)
    ei_terrain_evolution.initialize(configuration_tick,"configuration")
    ei_terrain_alerts.initialize(configuration_tick)
    ei_alerts.initialize(configuration_tick)
    ei_terrain_gui.initialize(configuration_tick)
    ei_admin_tools.on_configuration_changed(configuration_tick)
    ei_rebuild_monitor.on_configuration_changed(configuration_tick)
    ei_echo_codex.repair_runtime_state("configuration-changed", configuration_tick)

    if mod_changes_present or startup_settings_changed then
        ei_flammable_rupture_scheduler.check_global()
        ei_vulcanus_fumaroles.check_global()
        ei_railgun_cooling.check_global()
        ei_sawblade_turret.check_global()
        ei_combustion_turbine.check_global()
        ei_emerald_apocalypse_hover_tank.check_global(configuration_tick)
        ei_fluid_safety.on_configuration_changed(e)
        ei_echo_codex.handle_global_settings(e)
        ei_nauvis_pressure_grace.on_configuration_changed(e)
    end

    -- Auric vats derive basin claims, destroy registrations, and hidden
    -- telemetry proxies from visible vats. Rebuild on every configuration pass,
    -- including migration-only loads, so helper state cannot fossilize.
    ei_auric_inoculation_vat.check_global()
    ei_auric_inoculation_vat.rebuild_runtime_state("configuration-changed", configuration_tick)
    ei_fusion_reactor.on_configuration_changed(e)
    ei_combustion_turbine.on_configuration_changed(e)

    -- Migration-only configuration changes can still strand Tesla helper entities or
    -- leave variant caches stale, so keep this repair pass outside the mod-change gate.
    ei_teslas_legacy.on_configuration_changed(e,configuration_tick)
    ei_flamethrower_fuels.rebuild(configuration_tick)
    ei_air_scrubber.rebuild()
    ei_beacon_module_policy.on_configuration_changed()
    -- ConfigurationChangedData has no event tick in 2.0.77. Take one current
    -- snapshot here; regular water-turret and radar paths pass event.tick through.
    local support_rebuild_tick = game.tick
    ei_water_turret.rebuild(support_rebuild_tick)
    ei_sweeping_radar.rebuild(support_rebuild_tick,
        e.mod_changes and e.mod_changes.quality and "quality-configuration-changed" or nil)
    ei_firefighting.cleanup_legacy()
    ei_spider_vehicles.on_configuration_changed()
    ei_singularity_lance.on_configuration_changed(e)
    ei_sawblade_turret.on_configuration_changed(e)
    ei_gaian_saucer_wake.on_configuration_changed(e)
    ei_anisetron.rebuild_visuals(configuration_tick)
    if e.mod_changes and e.mod_changes.quality then
        ei_emerald_apocalypse_hover_tank.repair_runtime_state("quality-configuration-changed", configuration_tick)
    else
        ei_emerald_apocalypse_hover_tank.on_configuration_changed(configuration_tick)
    end
    ei_surveyor_scope.on_configuration_changed(e)
    ei_hemocrystal_wall.on_configuration_changed(e)

    -- Beacon overload keeps its own runtime repair path so any configuration change can
    -- re-seed its state and queue a refresh when prototype or startup settings moved.
    ei_beacon_overload.check_global()
    ei_beacon_overload.on_configuration_changed(e,configuration_tick)

    if mod_changes_present then
        -- This is the mod's broad migration/repair pass. It re-validates globals,
        -- clears stale cursor/gui state, reapplies runtime buffs, and reruns subsystem
        -- init that depends on changed prototypes or settings.
        ei_compat.check_init(e)
        ei_gate.on_configuration_changed({tick=configuration_tick})
        gate_estimator.on_configuration_changed()

        em_trains.check_global() --no nil tables
        -- Keep the steam train runtime schema migrated before the rebuild pass below repopulates it.
        ei_steam_train.check_global()
        ei_fueler.check_global()
        ei_neutron_collector.check_global()
        ei_matter_stabilizer.check_global()
        ei_black_hole.check_init()

        -- Clean up stale gate remote selection state to avoid crashes on save reload
        if storage.ei and storage.ei.gate and storage.ei.gate.remote then
            for p_index, _ in pairs(storage.ei.gate.remote) do
                local p = game.get_player(p_index)
                if p and p.cursor_stack and p.cursor_stack.valid_for_read
                   and p.cursor_stack.name == "ei-gate-position-selector" then
                    p.cursor_stack.clear()
                end
            end
            storage.ei.gate.remote = {}
        end

        for _, player in pairs(game.players) do
            if player and player.valid and player.gui.relative["ei-gate-console"] then
                ei_gate.close_gui(player)
            end
        end

        em_trains.rebuild_runtime_state("configuration-changed")
        -- Configuration changes can invalidate helper entities or runtime layout assumptions, so
        -- the steam train system repairs itself from world state here.
        ei_steam_train.rebuild_runtime_state("configuration-changed")
        ei_fueler.rebuild_runtime_state("configuration-changed")
        ei_neutron_collector.rebuild_runtime_state("configuration-changed")
        ei_matter_stabilizer.rebuild_runtime_state("configuration-changed")
        ei_black_hole.rebuild_runtime_state("configuration-changed", e)
        --em_trains.update_rail_counts()
        ei_lib.crystal_echo("⟦✦ TRANSCENSION RECOGNIZED ✦⟧","default-bold")
        ei_lib.crystal_echo("⫷ Sub-layer Recalibration Initiated ⫸")
        ei_lib.crystal_echo("⫷ Core Heuristics Have Shifted ⫸")
        ei_lib.crystal_echo("『CONFIGURATION CHANGED – BY WHOM, WE DARE NOT NAME","default-bold")
        ei_victory.init()  -- Required for Better Victory Screen
        if e.mod_changes and e.mod_changes.quality then
            orbital_combinator.repair_runtime_state("quality-configuration-changed", configuration_tick)
        else
            orbital_combinator.check_init()
        end
        orbital_logistics.rebuild_runtime_state("configuration-changed", configuration_tick)
        -- blueprint-ref: .codex/esir/blueprints/railgun-cooling.md#lifecycle
        -- Retain populated coolant helpers, heat debt and recovery deadlines.
        ei_railgun_cooling.repair_runtime_state("configuration-changed", configuration_tick)
        ei_sawblade_turret.check_global()
        ei_emerald_apocalypse_hover_tank.check_global(configuration_tick)
        ei_gaia.ensure_surface()
        ei_crystal_accumulator.rebuild_runtime_state("configuration-changed", configuration_tick)
        ei_vulcanus_fumaroles.on_configuration_changed(e)
    end

    -- `mod_changes` does not cover startup-setting-only changes, and tech scaling depends on
    -- both startup settings and the loaded prototype set, so refresh it for every
    -- configuration-changed event.
    ei_factory_passage.rebuild_runtime_state("configuration-changed",configuration_tick)
    ei_tech_scaling.init()
    em_trains_gui.mark_dirty()
    ei_black_hole.rebuild_gui_viewers()
    ei_induction_matrix.rebuild_gui_viewers()
    refresh_converted_options(configuration_tick)
end)

script.on_load(function()
    gate_estimator.on_load()
    ei_terrain_evolution.on_load()
    ei_teslas_legacy.on_load()
end)

script.on_event(
  {
    defines.events.on_player_created,
    defines.events.on_player_joined_game,
    defines.events.on_cutscene_cancelled,
    defines.events.on_cutscene_finished,
    defines.events.on_player_respawned
  },
    function(event)
        if event.name == defines.events.on_player_joined_game then
            ei_compat.warn_combat_overlap(event.player_index)
        end
        -- Route all player-entry paths through the pending queue so init, save-load joins,
        -- reconnects, cutscene exits, and respawns can share one character-ready arrival ritual.
        -- `on_player_joined_game` is the MP-safe load/reconnect path; avoid deriving gameplay
        -- work from `on_load`, which also runs for peers connecting to a live session.
        ei_echo_codex.queue_arrival(event.player_index)
        ei_factory_passage.on_gui_opened(event)
        ei_rebuild_monitor.on_player_event(event)
        ei_terrain_alerts.on_player_event(event)
        ei_alerts.on_player_event(event)
        ei_terrain_gui.on_player_event(event)
        ei_fueler.on_player_ready(event.player_index)
        em_trains_gui.on_player_ready(event.player_index)
        ei_auric_inoculation_vat.on_player_ready(event.player_index, event)
        ei_surveyor_scope.on_player_ready(event.player_index)
        ei_admin_tools.on_player_event(event)
        ei_black_hole.reconcile_gui_player(event.player_index)
        ei_induction_matrix.reconcile_gui_player(event.player_index)
        ei_fusion_reactor.reconcile_gui_player(event.player_index)
    end
)

script.on_event(
  {
    defines.events.on_player_controller_changed,
    defines.events.on_player_armor_inventory_changed
  },
    function(event)
        -- Fuelwarden only needs a focused resync here: controller swaps can remove or restore
        -- the character entity, and armor changes can add or remove burner-backed equipment grids.
        ei_fueler.on_player_ready(event.player_index)
        ei_surveyor_scope.on_player_controller_changed(event)
        if event.name==defines.events.on_player_controller_changed then ei_factory_passage.on_gui_opened(event) end
        ei_admin_tools.on_player_event(event)
        ei_terrain_gui.on_player_event(event)
        ei_terrain_alerts.on_player_event(event)
        ei_alerts.on_player_event(event)
    end
)

script.on_event(defines.events.on_singleplayer_init, function(_event)
    ei_factory_passage.reconcile_gui_sessions(_event)
    -- Singleplayer save loads do not raise `on_player_joined_game`.
    -- Use the dedicated SP-init hook to replay the queued arrival ritual without
    -- deriving gameplay work from `on_load`.
    ei_echo_codex.queue_players(game.connected_players)
    ei_fueler.mark_players_dirty()
    for _, player in pairs(game.connected_players) do
        ei_compat.warn_combat_overlap(player.index)
        ei_rebuild_monitor.on_player_event{player_index=player.index,tick=_event.tick}
        ei_terrain_alerts.on_player_event{player_index=player.index,tick=_event.tick}
        ei_alerts.on_player_event{player_index=player.index,tick=_event.tick}
        ei_terrain_gui.on_player_event{player_index=player.index,tick=_event.tick}
        em_trains_gui.on_player_ready(player.index)
        ei_auric_inoculation_vat.on_player_ready(player.index, _event)
        ei_surveyor_scope.on_player_ready(player.index)
        ei_admin_tools.on_player_event{player_index=player.index,name=_event.name,tick=_event.tick}
        ei_black_hole.reconcile_gui_player(player.index)
        ei_induction_matrix.reconcile_gui_player(player.index)
        ei_fusion_reactor.reconcile_gui_player(player.index)
    end
end)

--====================================================================================================
--HANDLERS
--====================================================================================================

-- Each scheduled branch runs once per 16-tick cycle; entity budgets stay capped.
-- ei_update_step is computed from event.tick to ensure multiplayer determinism.
-- Keep ei_update_functions_length in sync with the explicit scheduler branches below.
-- The pacing refresh updates divisor without changing the sixteen-slot rotation.

-- blueprint-ref: .codex/esir/blueprints/runtime-orchestration.md#tick-flow
-- Slot rotation, budget divisors, and mandatory services form one dispatch contract.
function updater(event)
  -- updater() has two tiers:
  -- 1. a scheduled tier that spreads heavy per-entity work across a fixed cycle
  -- 2. a mandatory tier that still runs every tick for systems that depend on timers
  --    or fast global reactions
  --
  -- event.tick decides which scheduled branch runs this tick. Because all peers compute
  -- the same step from the same tick, this stays deterministic in multiplayer.
  ei_echo_codex.flush_pending_arrivals(event)
  local scripted_research_burst_state = get_pending_scripted_research_burst_state()
  if scripted_research_burst_state then
    local next_due_tick = tonumber(scripted_research_burst_state.next_due_tick) or 0
    if next_due_tick <= 0 or event.tick >= next_due_tick then
      flush_due_scripted_research_bursts(event.tick, scripted_research_burst_state)
    end
  end

  local updates_needed = 1
  local singularity_lance_serviced_this_tick = false
  local emerald_apocalypse_serviced_this_tick = false
  -- Compute update step from event.tick to keep the timing source explicit.
  local ei_update_step = (event.tick % ei_update_functions_length) + 1
   -- Hardcoded checks against ei_update_step are quick
   -- Whichever is less: max_updates_per_tick OR total of entities divided by the number of execution cycles
   if ei_update_step <= 8 then -- Split the 16 scheduled steps evenly to reduce branch checks.
       if ei_update_step == 1 then
           -- Step 1 is the lightest branch and acts as a once-per-cycle sanity pass.
           -- Storage repairs stay unconditional; timer-driven work below is due-guarded.
           ei_global.check_init(event)
           ei_vulcanus_fumaroles.check_global()
           if ei_nauvis_pressure_grace.has_tick_work(event) then
               ei_nauvis_pressure_grace.updater(event)
           end
           if ei_camp_fire.has_tick_work(event) then
               ei_camp_fire.updater(event)
           end
           if ei_gaia.has_reforge_tick_work(event) then
               ei_gaia.reforge_on_tick(event)
           end

        elseif ei_update_step == 2 then
            -- Step 2 services the invalid fluid pipe runtime.
            -- The current runtime strongly favors urgent wakeups, but still rotates
            -- single-slot budgets and reserves a little multi-slot work for dirty-segment
            -- repair plus background scans so they cannot starve under sustained churn.
            local fluid_work_count = ei_fluid_safety.get_fluid_work_count()
            if fluid_work_count > 0 then
                updates_needed = math.max(1, math.min(math.ceil(fluid_work_count / divisor), ei_maxEntityUpdates))
                ei_fluid_safety.service_fluid_runtime(updates_needed, event)
            end

       elseif ei_update_step == 3 then
           -- Step 3 spends neutron budget on two queues:
           -- dirty collectors that need a full retarget/recompute, and connected sources
           -- that still need low-lag active-state polling.
           local neutron_work_count = ei_neutron_collector.get_pending_work_count(event)
           if neutron_work_count > 0 then
               updates_needed = math.max(1, math.min(math.ceil(neutron_work_count / divisor), ei_maxEntityUpdates))
                ei_neutron_collector.update(updates_needed, event)
           end

       elseif ei_update_step == 4 then
           -- Step 4 services matter stabilizers and their nearby volatile machines.
           local matter_pending_work_count = ei_matter_stabilizer.get_pending_work_count(event)
           if matter_pending_work_count > 0 then
               updates_needed = math.max(1,math.min(math.ceil(matter_pending_work_count / divisor), ei_maxEntityUpdates))
               for i = 1, updates_needed do
                  local current_matter_pending_work_count = ei_matter_stabilizer.get_pending_work_count(event)
                  if current_matter_pending_work_count <= 0
                  or math.max(1,math.min(math.ceil(current_matter_pending_work_count / divisor), ei_maxEntityUpdates)) ~= updates_needed then
                      goto skip
                      end
                  if not ei_matter_stabilizer.update(event) then
                   goto skip
                  end
               end
           end
        elseif ei_update_step == 5 then
           -- Step 5 mirrors logistic/platform state into orbital scanners only.
           local pending_work_count = orbital_combinator.get_pending_work_count(event)
           if pending_work_count > 0 then
                updates_needed = math.max(1,math.min(math.ceil(pending_work_count / divisor), ei_maxEntityUpdates))
                for i = 1, updates_needed do
                    local current_pending_work_count = orbital_combinator.get_pending_work_count(event)
                    if current_pending_work_count == 0
                    or math.max(1,math.min(math.ceil(current_pending_work_count / divisor), ei_maxEntityUpdates)) ~= updates_needed then
                        goto skip
                    end
                    if not orbital_combinator.update(event) then
                        goto skip
                    end
                end
            end
       elseif ei_update_step == 6 then
           -- Step 6 advances the Fueler target scheduler against its ready-target workload.
           local fueler_pending_work_count = ei_fueler.get_pending_work_count(event)
           if fueler_pending_work_count > 0 then
               updates_needed = math.max(1,math.min(math.ceil(fueler_pending_work_count / divisor), ei_maxEntityUpdates))
              for i = 1, updates_needed do
                  if not ei_fueler.updater(event) then
                      goto skip
                  end
               end
           end
       elseif ei_update_step == 7 then
           -- Step 7 advances gate state, transport, and receiver logic.
           local gate_pending_work_count = ei_gate.get_pending_work_count(event)
           if gate_pending_work_count > 0 then
                updates_needed = math.max(1,math.min(math.ceil(gate_pending_work_count / divisor), ei_maxEntityUpdates))
              for i = 1, updates_needed do
                  local current_gate_pending_work_count = ei_gate.get_pending_work_count(event)
                  if current_gate_pending_work_count <= 0
                  or math.max(1,math.min(math.ceil(current_gate_pending_work_count / divisor), ei_maxEntityUpdates)) ~= updates_needed then
                      goto skip
                      end
                  if not ei_gate.update(event) then -- only try once if nil ie reach end of breakpoints or no entities to update
                      goto skip
                  end
               end
           end

       elseif ei_update_step == 8 then
           -- Step 8 services EM rolling stock separately from chargers so both can be
           -- budgeted independently.
           local train_pending_work_count = em_trains.get_train_pending_work_count(event)
           if train_pending_work_count > 0 then
               updates_needed = math.max(1,math.min(math.ceil(train_pending_work_count / divisor), ei_maxEntityUpdates))
               if not em_trains.train_updater(updates_needed, event.tick) then
                   goto skip
               end
           end
       end
   else -- Steps 9 through 16 form the second half of the cycle.
       if ei_update_step == 9 then
           -- Step 9 handles EM chargers after train updates have had a chance to run.
           local charger_pending_work_count = em_trains.get_charger_pending_work_count(event)
           if charger_pending_work_count > 0 then
               updates_needed = math.max(1,math.min(math.ceil(charger_pending_work_count / divisor), ei_maxEntityUpdates))
               if not em_trains.charger_updater(updates_needed, event.tick) then
                   goto skip
               end
           end
       elseif ei_update_step == 10 then
           -- Step 10 gives the orbital logistics cohort its own budget so scanner
           -- banks and cohort arbitration no longer spike on the same scheduled tick.
           local cohort_pending_work_count = orbital_logistics.get_pending_work_count(event)
           if cohort_pending_work_count > 0 then
               updates_needed = math.max(1, math.min(math.ceil(cohort_pending_work_count / divisor), ei_maxEntityUpdates))
               for i = 1, updates_needed do
                   local current_cohort_pending_work_count = orbital_logistics.get_pending_work_count(event)
                   if current_cohort_pending_work_count == 0
                   or math.max(1, math.min(math.ceil(current_cohort_pending_work_count / divisor), ei_maxEntityUpdates)) ~= updates_needed then
                       goto skip
                   end
                   if not orbital_logistics.update(event) then
                       goto skip
                   end
               end
           end
      elseif ei_update_step == 11 then
          -- Step 11 services overheated railguns only. Healthy railguns stay fully event-driven.
          local railgun_pending_work_count = ei_railgun_cooling.get_pending_work_count(event)
          if railgun_pending_work_count > 0 then
              updates_needed = math.max(1, math.min(math.ceil(railgun_pending_work_count / divisor), ei_maxEntityUpdates))
               for i = 1, updates_needed do
                   local current_railgun_pending_work_count = ei_railgun_cooling.get_pending_work_count(event)
                   if current_railgun_pending_work_count == 0
                   or math.max(1, math.min(math.ceil(current_railgun_pending_work_count / divisor), ei_maxEntityUpdates)) ~= updates_needed then
                       goto skip
                   end
                  if not ei_railgun_cooling.update(event) then
                      goto skip
                  end
              end
          end
      elseif ei_update_step == 12 then
          -- Step 12 services crystal accumulator resonance by surface.
          local crystal_has_surface_work = ei_crystal_accumulator.has_surface_tick_work(event)
          local crystal_pending_work_count = crystal_has_surface_work
              and ei_crystal_accumulator.get_pending_work_count(event)
              or 0
          if crystal_pending_work_count > 0 then
              updates_needed = math.max(1, math.min(math.ceil(crystal_pending_work_count / divisor), ei_maxEntityUpdates))
              local current_crystal_pending_work_count = crystal_pending_work_count
              for i = 1, updates_needed do
                  if current_crystal_pending_work_count == 0
                  or math.max(1, math.min(math.ceil(current_crystal_pending_work_count / divisor), ei_maxEntityUpdates)) ~= updates_needed then
                      goto skip
                  end
                  local processed_crystal_surfaces, remaining_crystal_pending_work_count = ei_crystal_accumulator.update(1, event)
                  if not processed_crystal_surfaces or processed_crystal_surfaces == 0 then
                      goto skip
                  end
                  current_crystal_pending_work_count = remaining_crystal_pending_work_count or 0
              end
          end
      elseif ei_update_step == 13 then
          -- All due paid collapses are serviced before optional lance decoration.
          local singularity_lance_has_work = ei_singularity_lance.has_tick_work(event)
          if singularity_lance_has_work then
              ei_singularity_lance.updater(event)
              singularity_lance_serviced_this_tick = true
          end
      elseif ei_update_step == 14 then
          -- Step 14 polls fusion circuit input and refreshes hidden reactor telemetry.
          local fusion_pending_work_count = ei_fusion_reactor.get_pending_work_count(event)
          if fusion_pending_work_count > 0 then
              updates_needed = math.max(1, math.min(math.ceil(fusion_pending_work_count / divisor), ei_maxEntityUpdates))
              ei_fusion_reactor.update(updates_needed, event)
          end
      elseif ei_update_step == 15 then
          -- Step 15 services Emerald Apocalypse charge completions, cold shard targeting, hover drift, and shield pulse cleanup.
          local emerald_has_work = ei_emerald_apocalypse_hover_tank.has_tick_work(event)
          if emerald_has_work then
              ei_emerald_apocalypse_hover_tank.update(event)
              emerald_apocalypse_serviced_this_tick = true
          end
      elseif ei_update_step == 16 then
          -- Step 16 services fuel checks and queued flamethrower replacements.
          if ei_flamethrower_fuels.has_tick_work(event) then
              ei_flamethrower_fuels.updater(event, ei_update_functions_length)
          end
      end
  end
    ::skip::
   -- Essential updates that run every tick regardless of the scheduled branch above.
   -- These are generally timer-driven or need quick reactions that would feel wrong if
   -- delayed to a once-per-cycle slot.
    if ei_combustion_turbine.has_tick_work() then ei_combustion_turbine.updater(event) end
    if ei_rebuild_monitor.has_tick_work(event.tick) then ei_rebuild_monitor.updater(event) end
    if ei_planet_enemies.has_tick_work(event.tick) then ei_planet_enemies.updater(event) end
    -- blueprint-ref: .codex/esir/blueprints/terrain-evolution.md#scheduling
    if ei_terrain_evolution.has_tick_work(event.tick) then ei_terrain_evolution.updater(event) end
    if ei_alerts.has_tick_work(event.tick) then ei_alerts.updater(event) end
    if ei_terrain_alerts.has_tick_work(event.tick) then ei_terrain_alerts.updater(event) end
    if ei_terrain_gui.has_tick_work(event.tick) then ei_terrain_gui.updater(event) end
    if ei_terrain_gui.launcher_has_tick_work(event.tick) then ei_terrain_gui.launcher_updater(event) end
    if ei_admin_tools.has_tick_work(event.tick) then ei_admin_tools.updater(event) end
    if ei_lib.camera_window.has_tick_work(event.tick) then ei_lib.camera_window.updater(event.tick) end
    if gate_estimator.has_tick_work() then gate_estimator.updater(event) end
    if ei_sweeping_radar.has_tick_work() then
        ei_sweeping_radar.updater(event)
    end
    if ei_sweeping_radar_gui.has_tick_work() then
        ei_sweeping_radar_gui.updater(event)
    end
    if ei_water_turret.has_tick_work(event) then
        ei_water_turret.updater(event)
    end
    if ei_factory_passage.has_work(event.tick) then ei_factory_passage.updater(ei_factory_passage.update_budget(),event) end
    if ei_spider_vehicles.has_tick_work(event) then
        ei_spider_vehicles.updater(event)
    end

    if not singularity_lance_serviced_this_tick
    and ei_singularity_lance.has_tick_work(event) then
        ei_singularity_lance.updater(event)
    end

    -- Cold Emerald work stays separate from the hot shard visual pass below:
    -- charge completions, hover drift, shield cleanup,
    -- and shard target scans should run when due even if Step 15 is not this tick.
    if not emerald_apocalypse_serviced_this_tick
    and ei_emerald_apocalypse_hover_tank.has_tick_work(event) then
        ei_emerald_apocalypse_hover_tank.update(event)
    end

    -- Hot Emerald presentation is event-gated: tank hover emitters only stay hot
    -- while occupied, while shard motion/rendering keeps its every-tick cadence.
    if ei_emerald_apocalypse_hover_tank.has_hot_tick_work(event) then
        ei_emerald_apocalypse_hover_tank.hot_update(event)
    end

    if ei_emerald_apocalypse_hover_tank_drones.has_tick_work(event) then
        ei_emerald_apocalypse_hover_tank_drones.updater(event)
    end

    if em_trains_gui.has_tick_work(event) then
        em_trains_gui.updater()
    end
    if ei_alien_spawner.has_tick_work(event) then
        ei_alien_spawner.update(event)
    end
    if ei_gaia.has_damage_tick_work(event) then
        ei_gaia.update(event)
    end
    if ei_induction_matrix.has_tick_work(event) then
        ei_induction_matrix.update(event)
    end
    if ei_crystal_accumulator.has_ui_tick_work(event) then
        ei_crystal_accumulator.update_ui(event)
    end
    if ei_auric_inoculation_vat.has_tick_work(event) then
        ei_auric_inoculation_vat.updater(ei_maxEntityUpdates, event)
    end
    if ei_black_hole.has_tick_work(event) then
        ei_black_hole.update(event)
    end
    if ei_steam_train.has_tick_work(event) then
        ei_steam_train.updater(event)
    end
    if ei_echo_codex.has_tick_work(event) then
        ei_echo_codex.arrival_waves(event)
    end
    if ei_teslas_legacy.has_tick_work(event) then
        ei_teslas_legacy.updater(event)
    end
    if ei_beacon_overload.has_tick_work(event) then
        ei_beacon_overload.updater(event)
    end
    if ei_gaian_saucer_wake.has_tick_work(event) then
        ei_gaian_saucer_wake.updater(event)
    end
    if ei_rocket_launch_pollution.has_tick_work(event) then
        ei_rocket_launch_pollution.updater(event)
    end
    if ei_flammable_rupture_scheduler.has_tick_work(event) then
        ei_flammable_rupture_scheduler.updater(event)
    end
    if ei_fulgora_day_length_variation.has_tick_work(event) then
        ei_fulgora_day_length_variation.updater(event)
    end
    if ei_vulcanus_fumaroles.has_tick_work(event) then
        ei_vulcanus_fumaroles.updater(event)
    end
    if ei_hemocrystal_wall.has_tick_work(event) then
        ei_hemocrystal_wall.updater(event)
    end
    -- blueprint-ref: .codex/esir/blueprints/anisetron.md#dispatch
    -- Preserve the former on_tick tail order, including every goto skip path.
    if ei_anisetron.has_tick_work(event) then
        ei_anisetron.updater(event)
    end
    --[[
    leave this disabled
    if event.tick % 600 == 0 then
        refresh_runtime_telemetry_snapshot(event.tick)
    end
    ]]
   --======================================================================
end

---@param event EventData.on_entity_cloned
---@param clone_event table Clone adapter passed to build receivers.
---@param destination LuaEntity|nil
local function set_clone_destination(event, clone_event, destination)
    event.destination = destination
    clone_event.destination = destination
    clone_event.entity = destination
    clone_event.created_entity = destination
end

---@param event EventData.on_entity_cloned
function on_cloned_entity(event)
    if not event or not ei_lib.entity_check(event.destination) then return end
    if ei_factory_passage.is_helper(event.destination) then
        ei_factory_passage.on_built(event.destination,event);return
    end
    -- Clone events expose the new entity as `destination`, not `entity`.
    -- Route only clone-safe registration/update hooks here; full build routing
    -- also contains constructor paths and surface swaps that are not clone-safe.
    local current_tick = event.tick
    local destination = ei_lib.get_valid_entity(event.destination)
    if not destination then return end
    if destination.name == ei_air_scrubber.base_name then
        destination = ei_lib.get_valid_entity(ei_air_scrubber.repair_quality_variant(destination))
        event.destination = destination
        if not destination then return end
    end
    if ei_induction_matrix.on_entity_cloned(event) then return end
    ei_terrain_evolution.on_entity_built(event)

    -- Helper clones must be removed even during spider replacement transactions.
    ei_sweeping_radar.on_built_entity(event)
    ei_flamethrower_fuels.on_built_entity(event)
    ei_water_turret.on_built_entity(event)
    ei_anisetron.on_built_entity(event)
    if not ei_lib.entity_check(event.destination) then return end
    if ei_spider_vehicles.is_internal_transaction() then return end
    ei_spider_vehicles.on_entity_cloned(event)
    -- Fuel adaptation may replace a ghost and update the event's destination.
    destination = ei_lib.get_valid_entity(event.destination)
    if not destination then return end

    local clone_event = {}
    for key, value in pairs(event) do
        clone_event[key] = value
    end
    clone_event.entity = destination
    clone_event.created_entity = destination
    clone_event.is_clone = true

    -- blueprint-ref: .codex/esir/blueprints/runtime-orchestration.md#build-lifetime
    -- Keep the clone-safe owner set separate. Every shell handoff updates all
    -- aliases before later receivers and the original settings-paste tail run.
    destination = ei_combustion_turbine.on_built_entity(clone_event)
    set_clone_destination(event, clone_event, destination)
    if not destination then return end
    destination = ei_induction_matrix.on_built_entity(clone_event)
    set_clone_destination(event, clone_event, destination)
    if not destination then return end
    destination = ei_crystal_accumulator.on_built_entity(clone_event)
    set_clone_destination(event, clone_event, destination)
    if not destination then return end
    destination = ei_teslas_legacy.on_built_entity(clone_event)
    set_clone_destination(event, clone_event, destination)
    if not destination then return end
    destination = ei_steam_train.on_built_entity(clone_event)
    set_clone_destination(event, clone_event, destination)
    if not destination then return end

    ei_factory_passage.on_built(destination,event)

    if ei_fluid_safety.counts_for_fluid_handling(destination) then
        ei_register.register_fluid_entity(destination)
    end

    ei_fusion_reactor.on_built_entity(destination, event)
    ei_beacon_overload.on_built_entity(destination)
    ei_neutron_collector.on_built_entity(destination)
    ei_matter_stabilizer.on_built_entity(destination)
    ei_black_hole.on_built_entity(clone_event)
    ei_gate.on_built_entity(clone_event)
    ei_auric_inoculation_vat.on_built_entity(clone_event)
    ei_loaders_lib.on_built_entity(destination)
    ei_fueler.on_built_entity(destination)
    em_trains.on_built_entity(destination, current_tick)
    orbital_combinator.add(destination, current_tick)
    orbital_logistics.on_built_entity(clone_event)
    ei_railgun_cooling.on_built_entity(clone_event)
    ei_camp_fire.on_built_entity(clone_event)
    ei_singularity_lance.on_built_entity(clone_event)
    ei_sawblade_turret.on_built_entity(clone_event)
    ei_gaian_saucer_wake.on_built_entity(clone_event)
    ei_emerald_apocalypse_hover_tank.on_cloned_entity(clone_event)

    ei_fusion_reactor.on_entity_settings_pasted(event)
    ei_combustion_turbine.on_entity_settings_pasted(event)
    ei_neutron_collector.on_entity_settings_pasted(event)
    orbital_combinator.on_entity_settings_pasted(event)
    orbital_logistics.on_entity_settings_pasted(event)
end

---@alias ESIRBuildEvent EventData.on_built_entity|EventData.on_robot_built_entity|EventData.on_space_platform_built_entity|EventData.script_raised_built|EventData.script_raised_revive

---@param event ESIRBuildEvent
function on_built_entity(event)
    if not event or not ei_lib.entity_check(event.entity) then return end
    if ei_factory_passage.is_helper(event.entity) then
        ei_factory_passage.on_built(event.entity,event);return
    end
    if ei_air_scrubber.is_notifying(event.entity) then return end
    event.entity = ei_lib.get_valid_entity(event.entity)
    if not event.entity then return end
    if event.entity.name == ei_air_scrubber.base_name then
        -- Other mods can destroy the replacement during its script-built notification.
        event.entity = ei_lib.get_valid_entity(ei_air_scrubber.repair_quality_variant(event.entity))
        if not event.entity then return end
    end

    -- Preserve original placement observation, including internal spider builds
    -- and placements which a later owner rejects or replaces.
    ei_terrain_evolution.on_entity_built(event)
    ei_admin_tools.on_built_entity(event)

    ei_sweeping_radar.on_built_entity(event)
    ei_flamethrower_fuels.on_built_entity(event)
    ei_water_turret.on_built_entity(event)
    ei_anisetron.on_built_entity(event)
    event.entity = ei_lib.get_valid_entity(event.entity)
    if not event.entity then return end
    if ei_spider_vehicles.is_internal_transaction() then return end

    -- blueprint-ref: .codex/esir/blueprints/runtime-orchestration.md#build-lifetime
    -- These owners can consume or replace the placement. Each returns its live
    -- result (nil means consumed); never fall back to a now-invalid old shell.
    event.entity = ei_combustion_turbine.on_built_entity(event)
    if not event.entity then return end
    event.entity = ei_induction_matrix.on_built_entity(event)
    if not event.entity then return end
    event.entity = ei_gaia.on_built_entity(event)
    if not event.entity then return end
    event.entity = ei_crystal_accumulator.on_built_entity(event)
    if not event.entity then return end
    event.entity = ei_steam_train.on_built_entity(event)
    if not event.entity then return end
    event.entity = ei_teslas_legacy.on_built_entity(event)
    if not event.entity then return end

    local entity = event.entity
    local current_tick = event.tick
    ei_spider_vehicles.on_built_entity(event)
    ei_factory_passage.on_built(entity,event)

    -- Entities registered here participate in shared fluid handling managed by register-util.
    if ei_fluid_safety.counts_for_fluid_handling(entity) then
        ei_register.register_fluid_entity(entity)
    -- Steam pumps receive a tiny priming amount so their startup state is less brittle.
    elseif entity.name == "rp-steam-pump" then
        local startsteam = {
            name="steam",
            amount=3,
            temperature=165
        }
        local multi = 1
        if entity.quality and entity.quality.level then
            multi = 0.33*entity.quality.level
        end
        startsteam["amount"] = math.min(100,math.max(3,startsteam["amount"]*multi))
        entity.set_fluid(2,startsteam)
    end

    -- General receivers see the final shell. Their independent API guards remain;
    -- this uninterrupted dispatcher scope reuses the handle without rechecking it.
    ei_fusion_reactor.on_built_entity(entity, event)
    ei_beacon_overload.on_built_entity(entity)
    ei_neutron_collector.on_built_entity(entity)
    ei_matter_stabilizer.on_built_entity(entity)
    ei_black_hole.on_built_entity(event)
    ei_gate.on_built_entity(event)
    ei_auric_inoculation_vat.on_built_entity(event)
    ei_loaders_lib.on_built_entity(entity)
    ei_fueler.on_built_entity(entity)
    em_trains.on_built_entity(entity, current_tick)
    orbital_combinator.add(entity, current_tick)
    orbital_logistics.on_built_entity(event)
    ei_railgun_cooling.on_built_entity(event)
    ei_camp_fire.on_built_entity(event)
    ei_singularity_lance.on_built_entity(event)
    ei_sawblade_turret.on_built_entity(event)
    ei_gaian_saucer_wake.on_built_entity(event)
    ei_emerald_apocalypse_hover_tank.on_built_entity(event)
end

function on_built_tile(e)
    ei_terrain_evolution.on_tiles_changed(e)
    -- Shared tile dispatch updates ecological ownership before notifying the
    -- induction matrix and Auric basin consumers.
    ei_induction_matrix.on_built_tile(e)
    ei_auric_inoculation_vat.on_built_tile(e)
end

---@param e ESIRCommittedEntityRemovalEvent
function on_destroyed_entity(e)
    -- Shared teardown only receives committed removals: death, script destruction, or
    -- a post-mined event. Cancellable pre-mine events must never mutate runtime state.
    if not e or not e["entity"] or not e["entity"].valid then
      return
    end

    ei_factory_passage.on_removed(e.entity,e)
    ei_terrain_evolution.on_entity_removed(e)
    ei_sweeping_radar.on_destroyed_entity(e)
    ei_flamethrower_fuels.on_destroyed_entity(e)
    ei_water_turret.on_destroyed_entity(e)

    if ei_fluid_safety.counts_for_fluid_handling(e["entity"]) then
        ei_register.deregister_fluid_entity(e["entity"])
    --[[
    elseif e["entity"].name == "ei-copper-beacon" or e["entity"].name == "ei-iron-beacon" then
        ei_register.teardown_master_slave("copper_beacon", e.entity, "slave_assembler")
        ]]
    end

    -- As with on_built_entity(), modules self-filter if the entity is irrelevant to them.
    ei_fusion_reactor.on_destroyed_entity(e["entity"])
    ei_combustion_turbine.on_destroyed_entity(e)
    ei_beacon_overload.on_destroyed_entity(e["entity"])
    ei_neutron_collector.on_destroyed_entity(e["entity"])
    ei_crystal_accumulator.on_destroyed_entity(e)
    ei_auric_inoculation_vat.on_destroyed_entity(e)
    ei_alien_spawner.on_destroyed_entity(e["entity"])
    ei_matter_stabilizer.on_destroyed_entity(e["entity"])
    ei_induction_matrix.on_destroyed_entity(e)
    ei_black_hole.on_destroyed_entity(e["entity"])
    ei_gate.on_destroyed_entity(e)
    ei_fueler.on_destroyed_entity(e["entity"])
    em_trains.on_destroyed_entity(e["entity"],e.tick)
    orbital_combinator.rem(e["entity"], e.tick)
    orbital_logistics.on_destroyed_entity(e)
    ei_railgun_cooling.on_destroyed_entity(e)
    ei_camp_fire.on_destroyed_entity(e)
    ei_singularity_lance.on_destroyed_entity(e)
    ei_sawblade_turret.on_destroyed_entity(e)
    ei_gaian_saucer_wake.on_destroyed_entity(e)
    ei_anisetron.on_destroyed_entity(e)
    ei_emerald_apocalypse_hover_tank.on_destroyed_entity(e)
    ei_hemocrystal_wall.on_destroyed_entity(e)
    ei_randomized_tree_growth.on_destroyed_entity(e)
    -- Steam locomotives own extra helper entities that should disappear immediately on teardown.
    ei_steam_train.on_destroyed_entity(e["entity"])
end

function on_destroyed_tile(e)
    ei_terrain_evolution.on_tiles_changed(e)
    ei_induction_matrix.on_destroyed_tile(e)
    ei_auric_inoculation_vat.on_destroyed_tile(e)
end
