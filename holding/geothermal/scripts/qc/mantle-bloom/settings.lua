-- Controlled contact prepares cocoons; their subsequent deadlines elapse in the
-- native scheduler. Colony growth is isolated from this rescue-timing fixture.
local bloom=require("scripts/control/mantle-bloom")
local scheduler=require("lib/runtime-scheduler")
local config=require("lib/geothermal-config")
local model={}
-- Retain original IDs so an unrelated native death cannot masquerade as a
-- rescue deadline or stage failure.
local function diagnostics(entry,tick)
    local s=bloom.state();local record=entry.record
    local index=s.encasement_queue.indices[entry.id]
    local node=index and s.encasement_queue.nodes[index]
    local valid=record.cocoon and record.cocoon.valid
    local enemies={}
    for _,entity in ipairs(entry.surface.find_entities_filtered{position=entry.position,radius=64,force="enemy",limit=12}) do
        enemies[#enemies+1]={name=entity.name,position=entity.position}
    end
    return {tick=tick,deadline=record.deadline,encased_at=record.encased_at,duration=record.rescue_duration,
        seed=entry.surface.map_gen_settings.seed,chest_valid=entry.entity.valid,cocoon_valid=valid,
        variation=valid and record.cocoon.graphics_variation,can_encase=bloom.can_encase(entry.entity),
        live_identity=s.encasements[entry.id]==record,queue_index=index,queue_node=node,
        cocoon_death=bloom.qc.deaths[entry.cocoon_id],chest_death=bloom.qc.deaths[entry.id],
        enemies=enemies,chest_position=entry.entity.valid and entry.entity.position or entry.position,
        cocoon_position=valid and record.cocoon.position}
end
function model.begin(surface,tick,check)
    local origin={x=1500,y=0}
    surface.request_to_generate_chunks(origin,2);surface.force_generate_chunk_requests()
    -- This fixture measures native rescue timing, not ambient enemy combat.
    -- A retained diagnostic caught an explosive worm outside the small paving
    -- pad destroying cocoons and chests before their captured deadlines.
    for _,entity in ipairs(surface.find_entities_filtered{position=origin,radius=256,force="enemy"}) do entity.destroy() end
    check("rescue-fixture-no-ambient-enemies",surface.count_entities_filtered{position=origin,radius=256,force="enemy"}==0)
    for _,e in ipairs(surface.find_entities_filtered{area={{1470,-20},{1550,20}}}) do if e.type~="character" then e.destroy{raise_destroy=true} end end
    local tiles={};for x=1470,1550 do for y=-20,20 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end;surface.set_tiles(tiles)
    local original_growth=settings.global["ei-geothermal-bloom-growth-multiplier"].value
    local original_duration=settings.global["ei-geothermal-rescue-seconds"].value
    local budget=settings.global["ei-geothermal-work-budget"].value
    settings.global["ei-geothermal-bloom-growth-multiplier"]={value=1}
    local colony=assert(bloom.release(surface,origin,game.forces.player,tick,0))
    scheduler.deadline_remove(bloom.state().queue,colony.id)
    colony.next_starve=tick+100000;colony.growth_multiplier=nil
    settings.global["ei-geothermal-bloom-growth-multiplier"]={value=4}
    bloom.qc.step(colony,tick+60)
    check("growth-legacy-interval-old-rate",math.abs(colony.tokens-0.2)<1e-9 and colony.growth_multiplier==4)
    settings.global["ei-geothermal-work-budget"]={value="lean"}
    bloom.qc.step(colony,tick+120)
    check("growth-future-rate-independent-of-budget",math.abs(colony.tokens-1)<1e-9)
    settings.global["ei-geothermal-bloom-growth-multiplier"]={value=0.25}
    bloom.qc.step(colony,tick+180)
    check("growth-change-preserves-earned-tokens",math.abs(colony.tokens-1.8)<1e-9 and colony.growth_multiplier==0.25)
    bloom.qc.step(colony,tick+240)
    check("growth-minimum-future-accrual",math.abs(colony.tokens-1.85)<1e-9)
    settings.global["ei-geothermal-work-budget"]={value="responsive"}
    bloom.qc.step(colony,tick+300)
    check("growth-responsive-same-biological-rate",math.abs(colony.tokens-1.9)<1e-9)
    settings.global["ei-geothermal-work-budget"]={value=budget}
    settings.global["ei-geothermal-bloom-growth-multiplier"]={value=original_growth}
    colony.last_tick=tick;colony.heat=1e6
    local f={start=tick,colony=colony,entries={}}
    for index,duration in ipairs{30,180,600,180} do
        settings.global["ei-geothermal-rescue-seconds"]={value=duration}
        local entity=assert(surface.create_entity{name="steel-chest",position={1508+index*6,0},force="player"})
        entity.insert{name="iron-plate",count=10}
        bloom.contact(entity,colony,tick-config.contact_ticks);bloom.contact(entity,colony,tick)
        local record=assert(bloom.state().encasements[entity.unit_number]);assert(record.cocoon)
        check("rescue-captures-duration-"..index,record.encased_at==tick and record.rescue_duration==duration*60 and record.deadline==tick+duration*60)
        if index==4 then record.encased_at=nil;record.rescue_duration=nil end
        f.entries[index]={entity=entity,id=entity.unit_number,record=record,duration=duration*60,deadline=record.deadline,
            cocoon_id=record.cocoon.unit_number,surface=surface,position=entity.position}
    end
    settings.global["ei-geothermal-rescue-seconds"]={value=original_duration}
    for index,entry in ipairs(f.entries) do check("rescue-change-keeps-existing-deadline-"..index,entry.record.deadline==entry.deadline) end
    return f
end
function model.step(f,tick,check)
    local elapsed=tick-f.start
    for index,entry in ipairs(f.entries) do
        for quarter=0,3 do if elapsed==entry.duration*quarter/4 then
            check("rescue-native-quarter-"..index.."-"..quarter,entry.entity.valid and bloom.rescue_stage(entry.record,tick)==quarter+1,diagnostics(entry,tick))
        end end
        for quarter=0,3 do if elapsed==entry.duration*quarter/4+60 then
            check("rescue-native-shell-quarter-"..index.."-"..quarter,entry.record.cocoon.valid and entry.record.cocoon.graphics_variation==quarter+1,diagnostics(entry,tick))
        end end
        if tick==entry.deadline-1 then check("rescue-native-before-deadline-"..index,entry.entity.valid,diagnostics(entry,tick)) end
        if tick==entry.deadline+60 then
            check("rescue-native-after-captured-deadline-"..index,not entry.entity.valid and not bloom.state().encasements[entry.id],diagnostics(entry,tick))
        end
    end
    return elapsed>=36060
end
return model
