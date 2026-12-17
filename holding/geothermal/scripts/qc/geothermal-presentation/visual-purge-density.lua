-- Private matched-age appearance comparison. The shared runner owns dispatch.
-- All supplied turrets start together; every comparison is captured on the
-- same tick. This is bounded fixture state, never production scheduling/storage.
local config=require("__esir-qc-native-tests__.fixture-config")
local packet=config.parameters.foam_packet_probe
local landing=config.parameters.foam_landing_probe
local opacities=landing and {1,0,1,.18,.09} or packet and {1,.25,0} or {.2,.35}
local recurring={.35,.35,0,.06,.03}
local variant_count=#opacities
local scenes,frames,checks,pairs={},{},{},{}
local start_tick,first_capture,settle_tick,done
local sample=0
local creations={}
---@param event EventData.on_script_trigger_effect
local function observe(event)
    local variant,role=string.match(event.effect_id,"^esir%-qc%-purge%-landing%-(%d+)%-(%a+)$")
    if not variant then return end
    variant=tonumber(variant)
    local row=creations[variant] or {initial=0,recurring=0,launch=0}
    assert(row[role]~=nil,"Unexpected landing observation")
    row[role]=row[role]+1
    creations[variant]=row
end
local contexts=packet and {
    {tile="grass-1",range=6,facing=0}, {tile="grass-1",range=12,facing=4},
    {tile="snow-flat",range=6,facing=6}, {tile="snow-flat",range=12,facing=12}} or {
    {tile="grass-1",range=6,facing=0}, {tile="grass-1",range=12,facing=2},
    {tile="snow-flat",range=6,facing=2}, {tile="snow-flat",range=12,facing=0}}

---@param tick uint64
local function step(tick)
    local player=game.players[1]
    if not player or done then return end
    if not start_tick then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        local surface=game.create_surface("purge-density",{width=384,height=384,autoplace_settings={
            entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},7);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        for context,settings in ipairs(contexts) do for variant=1,variant_count do
            local position={(context-2.5)*72,(variant-(variant_count+1)/2)*64}
            local tiles={}
            for x=position[1]-24,position[1]+24 do for y=position[2]-24,position[2]+24 do
                tiles[#tiles+1]={name=settings.tile,position={x,y}}
            end end
            surface.set_tiles(tiles)
            local body=assert(surface.create_entity{name="esir-qc-purge-density-"..variant,
                position=position,direction=settings.facing,force="player",create_build_effect_smoke=false})
            local angle=settings.facing*math.pi/8
            local p=body.position
            local target=assert(surface.create_entity{name="ei-mantle-bloom-root",force="enemy",
                position={p.x+math.sin(angle)*settings.range,p.y-math.cos(angle)*settings.range},snap_to_grid=false})
            scenes[#scenes+1]={body=body,target=target,context=context,variant=variant,
                settings=settings,damage=0,debited=0,last_fluid=0}
        end end
        player.force.chart(surface,{{-192,-192},{192,192}})
        start_tick=tick;return
    end
    local latest_impact
    for _,scene in ipairs(scenes) do
        if not (ei_lib.entity_check(scene.body) and ei_lib.entity_check(scene.target)) then
            error("Density fixture lost a native entity")
        end
        local damage=scene.target.max_health-scene.target.health
        if damage>0 then
            scene.first_impact=scene.first_impact or tick
            scene.last_impact=tick
        end
        scene.damage=scene.damage+damage
        scene.target.health=scene.target.max_health
        local current=scene.body.get_fluid_count("ei-geothermal-sterilant")
        local debit=scene.last_fluid-current
        if debit>0 then
            scene.first_debit=scene.first_debit or tick
            scene.last_debit=tick
        end
        scene.debited=scene.debited+debit
        if sample<33 then
            scene.body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
        else
            -- Fluid turrets also own an internal ammunition buffer. Drain every
            -- local storage so the settling interval actually stops new shots.
            for storage_index=1,scene.body.fluids_count do
                scene.body.remove_fluid(storage_index,current)
            end
        end
        scene.last_fluid=scene.body.get_fluid_count("ei-geothermal-sterilant")
        if scene.first_impact then latest_impact=math.max(latest_impact or 0,scene.first_impact) end
    end
    if not first_capture then
        for _,scene in ipairs(scenes) do if not scene.first_impact then
            assert(tick-start_tick<600,"Density fixture did not reach every target");return
        end end
        first_capture=latest_impact+90
    end
    if tick<first_capture then return end
    if sample<33 then
        for _,scene in ipairs(scenes) do
            local body,target=scene.body,scene.target
            local p,t=body.position,target.position
            local path=string.format("geothermal-visual/density-%d-%d-%02d.png",scene.context,scene.variant,sample)
            game.take_screenshot{player=player,surface=body.surface,position={(p.x+t.x)/2,(p.y+t.y)/2},
                resolution={800,640},zoom=.85,path=path,show_gui=false,show_entity_info=false,
                daytime=0,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
            frames[#frames+1]={path=path,kind="density-playback",context=scene.context,variant=scene.variant,
                opacity=opacities[scene.variant],recurring_opacity=landing and recurring[scene.variant],
                opacity_layer=landing and "landing" or packet and "particle" or "spine",sample=sample,tick=tick,
                cosmetic_counts=landing and table.deepcopy(creations[scene.variant]),
                first_impact_tick=scene.first_impact,impact_age=tick-scene.first_impact,
                first_debit_tick=scene.first_debit,discharge_age=scene.first_debit and tick-scene.first_debit,
                terrain=scene.settings.tile,distance=scene.settings.range,facing=scene.settings.facing,
                damage=scene.damage,debited=scene.debited}
            checks[#checks+1]={name=path.."-firing",passed=body.shooting_target==target and scene.damage>0}
        end
        for i=1,#scenes,variant_count do for variant=2,variant_count do
            local a,b=scenes[i],scenes[i+variant-1]
            pairs[#pairs+1]={context=a.context,variant=variant,sample=sample,tick=tick,
                matched_discharge_age=a.first_debit~=nil and a.first_debit==b.first_debit,
                equal_damage=a.damage==b.damage,equal_debit=math.abs(a.debited-b.debited)<1e-8,
                damage_delta=a.damage-b.damage,debit_delta=a.debited-b.debited}
        end end
        sample=sample+1;return
    end
    -- Stop the supply and let in-flight particles finish before comparing total
    -- damage. Native speed deviation can shift intermediate impact timing.
    settle_tick=settle_tick or tick+180
    if tick<settle_tick then return end
    for _,scene in ipairs(scenes) do
        checks[#checks+1]={name="context-"..scene.context.."-variant-"..scene.variant.."-settled",
            passed=scene.last_fluid==0 and tick-scene.last_impact>=60 and tick-scene.last_debit>=60,
            remaining_fluid=scene.last_fluid,last_impact_tick=scene.last_impact,
            last_debit_tick=scene.last_debit,settled_tick=tick}
    end
    for i=1,#scenes,variant_count do for variant=2,variant_count do
        local a,b=scenes[i],scenes[i+variant-1]
        local label="context-"..a.context.."-variant-"..variant
        checks[#checks+1]={name=label.."-matched-age",
            passed=a.first_debit~=nil and a.first_debit==b.first_debit,
            first_debit={a.first_debit,b.first_debit},first_impact={a.first_impact,b.first_impact}}
        checks[#checks+1]={name=label.."-same-damage-debit",
            passed=a.damage==b.damage and math.abs(a.debited-b.debited)<1e-8,
            damage={a.damage,b.damage},debit={a.debited,b.debited}}
    end end
    local passed=#frames==33*#contexts*variant_count
    if landing then
        for variant=1,variant_count do
            local count=creations[variant] or {launch=0,initial=0,recurring=0}
            -- Source actions observe shots. Native stream coalescing can reuse
            -- a stream, so retain this ratio without assuming one stream/shot.
            checks[#checks+1]={name="landing-"..variant.."-initial-control",
                passed=count.launch>0 and (opacities[variant]==0 and count.initial==0
                    or opacities[variant]>0 and count.initial>0 and count.initial<=count.launch),counts=count}
            checks[#checks+1]={name="landing-"..variant.."-recurring-control",
                passed=recurring[variant]==0 and count.recurring==0 or recurring[variant]>0 and count.recurring>0,counts=count}
        end
    end
    for _,check in ipairs(checks) do passed=passed and check.passed end
    helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
        input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,pairs=pairs,
        cosmetic_counts=creations,
        scope=landing and "Initial/recurring cosmetic isolation and paired opacity comparison; exact native creation counts and settled damage/debit parity"
            or packet and "Private1/.25/0 travelling detail at current spine opacity; matched discharge age, full32-frame cycle plus wrap"
            or "Private .20/.35 spine alpha only; matched discharge age, full32-frame cycle plus wrap. Native speed deviation can vary intermediate particles; compare recorded per-sample deltas before pairing images"},false)
    done=true
end
remote.add_interface("esir-geothermal-visual",{step=step,observe=observe})
