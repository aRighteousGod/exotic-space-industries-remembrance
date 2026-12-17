local scenes,checks,start={},{},nil
local function check(name,value,detail) checks[#checks+1]={name=name,passed=not not value,detail=detail} end
local function poll_scenes(tick)
    if not start then
        start=tick
        local data=prototypes.mod_data["esir-qc-geothermal-presentation"].data
        for _,row in ipairs(data.checks) do checks[#checks+1]=row end
        for index,row in ipairs(data.scenes) do
            local surface=game.create_surface("geothermal-presentation-"..index,{width=64,height=64})
            surface.request_to_generate_chunks({0,0},1);surface.force_generate_chunk_requests()
            for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
            local camera={}
            local facade=setmetatable({surfaces={[1]=surface},simulation=camera},{__index=function(_,key) return game[key] end})
            local env=setmetatable({game=facade,storage={}},{__index=_G})
            local init=assert(load(row.simulation.init,"=geothermal-scene:"..row.name,"t",env));init()
            local bodies=surface.find_entities_filtered{name=row.name}
            check(row.name.."-exact-native-body",#bodies==1)
            check(row.name.."-authored-scene-floor",surface.get_tile(0,0).name==row.expected_tile)
            local update=row.simulation.update and assert(load(row.simulation.update,"=geothermal-update:"..row.name,"t",env))
            -- Track the created target; authored placement can change or snap.
            ---@type LuaEntity?
            local target=env.storage.ei_geothermal_scene_target
            if row.kind=="fluid-turret" then
                local targets=surface.find_entities_filtered{name="ei-mantle-bloom-root"}
                check(row.name.."-exact-native-target",#targets==1)
                target=targets[1]
            end
            scenes[#scenes+1]={row=row,surface=surface,body=bodies[1],camera=camera,update=update,
                attack_damage=0,rescue_stages={},target=target}
        end
    end
    for _,scene in ipairs(scenes) do
        -- Observe native damage before the demonstration replenishes its target.
        local target
        if scene.row.kind=="unit" or scene.row.kind=="fluid-turret" then target=scene.target end
        if target and target.valid then
            scene.attack_damage=scene.attack_damage+math.max(0,target.max_health-target.health)
        end
        if scene.update then scene.update() end
        if scene.row.name=="ei-mantle-bloom-cocoon" and scene.body and scene.body.valid then
            scene.rescue_stages[scene.body.graphics_variation]=true
        end
    end
    if tick-start==600 then
        for _,scene in ipairs(scenes) do
            local row,body=scene.row,scene.body
            check(row.name.."-scene-body-survives",body and body.valid)
            check(row.name.."-scene-camera",scene.camera.camera_zoom and scene.camera.camera_zoom>0)
            if body and body.valid then
                if row.rig then
                    local worker=scene.surface.find_entity(row.name.."-worker",{0,0})
                    check(row.name.."-native-drilling-worker-active",worker and (worker.crafting_progress>0 or worker.products_finished>0))
                elseif row.kind=="generator" then check(row.name.."-native-generation-under-load",body.energy_generated_last_tick>0,body.energy_generated_last_tick)
                elseif row.kind=="heat-pipe" then
                    local pipe=scene.surface.find_entity("heat-pipe",{body.position.x,body.position.y+2})
                    check(row.name.."-native-heat-transfer",pipe and pipe.temperature>25,
                        {body=body.position,temperature=body.temperature,neighbours=#body.heat_neighbours,pipe=pipe and pipe.position,pipe_temperature=pipe and pipe.temperature})
                elseif row.kind=="unit" then
                    check(row.name.."-native-mobile-movement",math.abs(body.position.x)+math.abs(body.position.y)>0.1)
                    local target=scene.target
                    check(row.name.."-native-attack-target-survives",target and target.valid)
                    local command=body.commandable.command
                    check(row.name.."-native-mobile-attack",scene.attack_damage>0,
                        {damage=scene.attack_damage,position=body.position,active=body.active,force=body.force.name,
                        command=command and command.type,target_valid=target and target.valid,
                        target_position=target and target.position,target_health=target and target.health,
                        target_destructible=target and target.destructible,target_force=target and target.force.name,
                        friend=target and body.force.get_friend(target.force),cease_fire=target and body.force.get_cease_fire(target.force)})
                elseif row.kind=="fluid-turret" then
                    local target=scene.target
                    check(row.name.."-native-purge-target-survives",target and target.valid,
                        target and target.valid and {unit_number=target.unit_number,position=target.position} or nil)
                    check(row.name.."-native-purge-attack",scene.attack_damage>0,scene.attack_damage)
                elseif row.name=="ei-mantle-bloom-cocoon" then
                    for stage=1,4 do check(row.name.."-native-stage-"..stage,scene.rescue_stages[stage+8]) end
                    local machine=scene.surface.find_entity("assembling-machine-2",{0,0})
                    check(row.name.."-preserves-machine-in-exhibit",machine and machine.valid)
                elseif row.name=="ei-geothermal-exchanger" or row.name=="ei-geothermal-anomalous-separator" or row.name=="ei-geothermal-cultivation-vessel" or row.name=="ei-geothermal-survey-station" then
                    check(row.name.."-native-process-active",body.crafting_progress>0 or body.products_finished>0,
                        {status=body.status,energy=body.energy,recipe=body.get_recipe() and body.get_recipe().name,disabled=body.disabled_by_script,progress=body.crafting_progress})
                end
            end
        end
        return {complete=true,checks=checks}
    end
    return {complete=false}
end
local purge=require("purge-runtime")
local scene_result
return {inspect_scenes=function() return scenes end,poll=function(tick)
    -- Graphical capture continues polling after assertions finish. Keep scene
    -- supplies/targets alive throughout its subsequent day/night photographs.
    local scenes_state=poll_scenes(tick)
    if scenes_state.complete then scene_result=scenes_state end
    local result=purge.poll(tick)
    if not scene_result or not result.complete then return {complete=false} end
    for _,row in ipairs(result.checks) do checks[#checks+1]=row end
    return {complete=true,checks=checks}
end}
