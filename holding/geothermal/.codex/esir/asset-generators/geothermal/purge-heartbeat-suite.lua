-- Private headless native witness; no production cadence/controller is added.
local model={}
local ei_lib=require("__exotic-space-industries-remembrance__/lib/lib")
local handles=require("__esir-qc-native-tests__.fixture-config").parameters.stream_handles
local scenes,events,trace={},{},{}
local start_tick
local streams={}

---@param event EventData.on_script_trigger_effect
script.on_event(defines.events.on_script_trigger_effect,function(event)
    local variant,kind=event.effect_id:match("^purge%-heartbeat%-(%d)%-(%a+)$")
    if not variant then return end
    variant=tonumber(variant)
    local source=ei_lib.get_valid_entity(event.source_entity)
    local target=ei_lib.get_valid_entity(event.target_entity)
    local cause=ei_lib.get_valid_entity(event.cause_entity)
    if kind=="created" then
        local stream=target and target.type=="stream" and target or source and source.type=="stream" and source
        if stream then streams[#streams+1]={entity=stream,born=event.tick,variant=variant} end
    end
    events[#events+1]={tick=event.tick,variant=variant,kind=kind,
        source=source and source.name,source_unit=source and source.unit_number,
        target=target and target.name,target_unit=target and target.unit_number,
        cause=cause and cause.name,cause_unit=cause and cause.unit_number,
        entity_position=target and target.position,
        source_position=event.source_position,target_position=event.target_position}
end)

function model.init()
    local surface=game.create_surface("purge-heartbeat",{width=160,height=320,autoplace_settings={
        entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
    surface.request_to_generate_chunks({0,64},6);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
    local tiles={}
    for x=-24,40 do for y=-24,144 do tiles[#tiles+1]={name="grass-1",position={x,y}} end end
    surface.set_tiles(tiles)
    for variant=1,handles and 1 or 4 do
        local body=assert(surface.create_entity{name="esir-qc-purge-heartbeat-"..variant,
            position={0,(variant-1)*40},direction=4,force="player"})
        local p=body.position
        local target=assert(surface.create_entity{name="ei-mantle-bloom-root",position={p.x+9,p.y},
            force="enemy",snap_to_grid=false})
        scenes[variant]={body=body,target=target,home={p.x+9,p.y},last_fluid=0}
    end
end

---@param tick MapTick
function model.poll(tick)
    start_tick=start_tick or tick
    local age=tick-start_tick
    for variant,scene in ipairs(scenes) do
        local body,target=scene.body,scene.target
        assert(ei_lib.entity_check(body) and ei_lib.entity_check(target))
        target.health=target.max_health
        if age==120 then body.disabled_by_script=true end
        if age==180 then body.disabled_by_script=false end
        if age==300 then body.clear_fluids() end
        if age==480 then assert(target.teleport({scene.home[1]+30,scene.home[2]})) end
        if age==540 then assert(target.teleport(scene.home)) end
        if age==660 then body.disabled_by_script=true end
        local current=body.get_fluid_count("ei-geothermal-sterilant")
        local aiming=ei_lib.get_valid_entity(body.shooting_target)
        trace[#trace+1]={tick=tick,age=age,variant=variant,debit=current<scene.last_fluid and age~=300,
            fluid=current,active=body.active,status=body.status,target=aiming and aiming.unit_number,
            orientation=body.orientation,damage=body.damage_dealt}
        if handles then
            local row=trace[#trace];row.streams={}
            for _,stream in ipairs(streams) do
                local entity=ei_lib.get_valid_entity(stream.entity)
                row.streams[#row.streams+1]={born=stream.born,valid=entity~=nil,
                    position=entity and entity.position,active=entity and entity.active}
            end
        end
        if not(age>=300 and age<360) then body.insert_fluid{name="ei-geothermal-sterilant",amount=100} end
        scene.last_fluid=body.get_fluid_count("ei-geothermal-sterilant")
    end
    if age<720 then return end
    local counts={}
    for variant=1,#scenes do counts[variant]={damage=0,pulse=0,start=0,created=0} end
    for _,event in ipairs(events) do counts[event.variant][event.kind]=counts[event.variant][event.kind]+1 end
    helpers.write_file("purge-heartbeat-trace.json",helpers.table_to_json{
        start_tick=start_tick,events=events,trace=trace,counts=counts,
        scope="Native companion-stream feasibility: baseline, delivery array, action array, reversed action array; native active/starvation/range stop and restart"},false)
    return {complete=true,checks={{name="native-baseline-fired",passed=counts[1].damage>20},
        {name="all-variants-observed",passed=#trace==721*#scenes}},metrics={counts=counts}}
end
return model
