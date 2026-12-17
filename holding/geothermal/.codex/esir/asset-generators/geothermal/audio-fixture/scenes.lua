-- Private audible presentation; invoked only by control.lua's dispatcher.
-- Reuses shipped scene strings. Functions stay local and are rebuilt after load;
-- only native objects, counters and the scene's serializable storage persist.
-- Contract: README.md#entity-presentation.
---@class GeothermalAudioScene
---@field row table
---@field surface LuaSurface
---@field body LuaEntity
---@field target LuaEntity?
---@field target_spec table?
---@field scene_storage table
---@field running boolean
---@field metrics table
---@field helpers LuaEntity[] Exact helpers created by this private scene, not production installations.
local M={}
local compiled

---@param scene GeothermalAudioScene
local function retire_helpers(scene)
    for _,entity in ipairs(scene.helpers) do
        if entity.valid then entity.destroy{raise_destroy=false} end
    end
    scene.helpers={}
    scene.running=false
end

---@param scene GeothermalAudioScene
---@return function?
local function update_function(scene)
    if not compiled or compiled.scene~=scene then
        local facade=setmetatable({surfaces={[1]=scene.surface},simulation={}},{__index=function(_,key) return game[key] end})
        local env=setmetatable({game=facade,storage=scene.scene_storage},{__index=_G})
        compiled={scene=scene,update=scene.row.simulation.update and
            assert(load(scene.row.simulation.update,"=geothermal-audio-update:"..scene.row.name,"t",env))}
    end
    return compiled.update
end

---@param row table Resolved canonical presentation record.
---@param tick uint
---@return GeothermalAudioScene
function M.create(row,tick)
    local surface=game.get_surface("geothermal-audio-entity") or
        game.create_surface("geothermal-audio-entity",{width=96,height=96,autoplace_controls={}})
    surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
    -- The caller moves every listener to the ambient surface before replacing.
    for _,entity in pairs(surface.find_entities()) do assert(entity.type~="character");entity.destroy() end
    surface.always_day=true;surface.peaceful_mode=true
    local scene_storage={}
    local facade=setmetatable({surfaces={[1]=surface},simulation={}},{__index=function(_,key) return game[key] end})
    local env=setmetatable({game=facade,storage=scene_storage},{__index=_G})
    assert(load(row.simulation.init,"=geothermal-audio-init:"..row.name,"t",env))()
    local bodies=surface.find_entities_filtered{name=row.name}
    assert(#bodies==1,"Expected one canonical audio body")
    local target=scene_storage.ei_geothermal_scene_target
    if row.kind=="fluid-turret" then
        local targets=surface.find_entities_filtered{name="ei-mantle-bloom-root"}
        assert(#targets==1,"Expected one purge target");target=targets[1]
    end
    -- Encyclopedia rigs create their workers without a production installation.
    -- Retain exact ownership now: after death the body no longer has a position,
    -- and a later name/radius search could remove an unrelated entity.
    local owned={}
    local worker_name=row.name.."-worker"
    if prototypes.entity[worker_name] then
        owned[1]=assert(surface.find_entity(worker_name,bodies[1].position),"Missing scene worker")
    end
    local scene={row=row,surface=surface,body=bodies[1],scene_storage=scene_storage,running=true,target=target,helpers=owned,
        metrics={damage=0,products=0,generation_peak=0,movement=0,deaths=0,starts=1,stops=0,repair_events=0,mined_events=0,water_hits=0,
            damage_after_restart=0,craft_advances_after_restart=0,generation_after_restart=0,
            idle_samples=0,idle_product_changes=0,idle_generation_peak=0,idle_shooting_samples=0},
        origin=bodies[1].position,phase_started=tick}
    if target then scene.target_spec={name=target.name,position=target.position,force=target.force.name} end
    compiled=nil
    return scene
end

---@param scene GeothermalAudioScene?
---@param running boolean
---@param tick uint
function M.set_running(scene,running,tick)
    if not scene or not scene.body.valid or scene.running==running then return end
    scene.running=running
    scene.phase_started=tick
    scene.idle_products=nil
    local body=scene.body
    if running then
        scene.metrics.starts=scene.metrics.starts+1
        if scene.target_spec then
            scene.target=assert(scene.surface.create_entity(scene.target_spec))
            if scene.row.kind=="unit" then
                scene.scene_storage.ei_geothermal_scene_target=scene.target
                body.commandable.set_command{type=defines.command.attack,target=scene.target,distraction=defines.distraction.none}
            end
        end
    else
        scene.metrics.stops=scene.metrics.stops+1
        if scene.target and scene.target.valid then scene.target.destroy() end
        if scene.row.kind=="unit" then body.commandable.set_command{type=defines.command.stop}
        elseif scene.row.kind=="assembling-machine" then body.disabled_by_script=true
        elseif scene.row.kind=="generator" or scene.row.kind=="fluid-turret" then
            for index=1,body.fluids_count do body.clear_fluid(index) end
        end
        -- Rigs' public shells are idle; their hidden workers must also stop.
        local worker_name=scene.row.name.."-worker"
        local worker=prototypes.entity[worker_name] and scene.surface.find_entity(worker_name,body.position)
        if worker and worker.valid then worker.disabled_by_script=true end
    end
end

---@param scene GeothermalAudioScene?
function M.kill(scene)
    if scene and scene.body.valid then
        assert(scene.body.die("player"),"Native audition death failed")
        scene.metrics.deaths=scene.metrics.deaths+1
        retire_helpers(scene)
    end
end

---@param scene GeothermalAudioScene?
---@param tick uint
function M.tick(scene,tick)
    if not scene then return end
    -- Also cover player/combat death and silent scripted destruction. This uses
    -- the existing review tick, with idempotent cleanup of scene-owned helpers.
    if not scene.body.valid then retire_helpers(scene);return end
    local body,metrics=scene.body,scene.metrics
    -- Observe before the shipped scene heals its target.
    if scene.target and scene.target.valid then
        local damage=math.max(0,scene.target.max_health-scene.target.health)
        metrics.damage=metrics.damage+damage
        if metrics.starts>1 then metrics.damage_after_restart=metrics.damage_after_restart+damage end
    end
    if scene.running then
        local update=update_function(scene)
        if update then update() end
    end
    if scene.row.kind=="assembling-machine" then
        if scene.running and metrics.starts>1 and scene.last_progress and
            (body.crafting_progress>scene.last_progress or body.products_finished>metrics.products) then
            metrics.craft_advances_after_restart=metrics.craft_advances_after_restart+1
        end
        metrics.products=body.products_finished
        scene.last_progress=body.crafting_progress
    elseif scene.row.kind=="generator" then
        metrics.generation_peak=math.max(metrics.generation_peak,body.energy_generated_last_tick)
        if scene.running and metrics.starts>1 then
            metrics.generation_after_restart=math.max(metrics.generation_after_restart,body.energy_generated_last_tick)
        end
    elseif scene.row.kind=="unit" then
        local dx,dy=body.position.x-scene.origin.x,body.position.y-scene.origin.y
        metrics.movement=math.max(metrics.movement,math.sqrt(dx*dx+dy*dy))
    end
    -- Native inactivity after a one-second settling interval. This does not
    -- measure audible tails: listening retains its own explicit verdict.
    if not scene.running and tick-scene.phase_started>=60 then
        metrics.idle_samples=metrics.idle_samples+1
        if scene.row.kind=="assembling-machine" then
            if scene.idle_products and body.products_finished~=scene.idle_products then
                metrics.idle_product_changes=metrics.idle_product_changes+1
            end
            scene.idle_products=body.products_finished
        elseif scene.row.kind=="generator" then
            metrics.idle_generation_peak=math.max(metrics.idle_generation_peak,body.energy_generated_last_tick)
        elseif scene.row.kind=="fluid-turret" and body.shooting_target then
            metrics.idle_shooting_samples=metrics.idle_shooting_samples+1
        end
    end
end

return M
