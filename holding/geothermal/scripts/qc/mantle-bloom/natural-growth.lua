-- Real scheduler/contact/consumption timing. No injected colony stock, contact
-- timestamps, growth calls or artificial stage changes in these two scenarios.
local bloom=require("scripts/control/mantle-bloom")
local config=require("lib/geothermal-config")
local model={}
local function land(surface,position)
    surface.request_to_generate_chunks(position,2);surface.force_generate_chunk_requests()
    local area={{position.x-24,position.y-24},{position.x+80,position.y+24}}
    for _,entity in ipairs(surface.find_entities_filtered{area=area,type={"tree","simple-entity","resource","cliff"}}) do entity.destroy() end
    local tiles={};for x=position.x-24,position.x+80 do for y=position.y-24,position.y+24 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
end
local function root(colony) return bloom.state().members[next(colony.roots)].entity end
function model.begin(surface,tick,check)
    -- Stay on supported Nauvis ground, near its clear starting area. Clear only
    -- ambient enemy combat from this private fixture's pad before the breach.
    local f={start=tick,surface=surface}
    land(surface,{x=-64,y=-64});land(surface,{x=-64,y=64})
    local area={{-160,-160},{96,160}}
    for _,entity in ipairs(surface.find_entities_filtered{area=area,force="enemy"}) do entity.destroy() end
    check("natural-fixture-no-ambient-enemies",surface.count_entities_filtered{area=area,force="enemy"}==0)
    f.colony=assert(bloom.release(surface,{x=-64,y=-64},game.forces.player,tick,0))
    local origin=root(f.colony).position
    f.targets={}
    for index,name in ipairs{"assembling-machine-2","storage-tank"} do
        local position={x=origin.x+(index==1 and -4 or 4),y=origin.y}
        check("natural-stage-two-placement-"..name,surface.can_place_entity{name=name,position=position,force="player"})
        local entity=assert(surface.create_entity{name=name,position=position,force="player",snap_to_grid=false})
        local dx,dy=entity.position.x-origin.x,entity.position.y-origin.y
        check("natural-stage-two-exact-contact-"..name,dx*dx+dy*dy<=16 and bloom.can_encase(entity),
            {root=origin,target=entity.position,can_encase=bloom.can_encase(entity)})
        f.targets[index]={entity=entity,id=entity.unit_number,value=bloom.material_value(entity)}
    end
    f.tank=f.targets[2].entity
    f.initial_fluid=f.tank.set_fluid(1,{name="ei-geothermal-hot-brine",amount=1000,temperature=300})
    check("natural-stage-two-real-heat-supply",f.initial_fluid==1000 and f.colony.heat==0)
    f.interrupted=assert(bloom.release(surface,{x=-64,y=64},game.forces.player,tick,24e6))
    local contact_origin=root(f.interrupted).position
    f.machine=assert(surface.create_entity{name="assembling-machine-2",position={contact_origin.x+4,contact_origin.y},force="player"})
    f.position=table.deepcopy(f.machine.position)
    return f
end
function model.step(f,tick,check,conservation)
    local s=bloom.state()
    if not f.first_feed_checked and tick-f.start>=120 then
        check("natural-root-feeds-before-starvation",f.colony.heat>0 and f.tank.get_fluid_count("ei-geothermal-hot-brine")<f.initial_fluid,
            {heat=f.colony.heat,fluid=f.tank.get_fluid(1),roots=table_size(f.colony.roots)})
        f.first_feed_checked=true
    end
    if not f.contact_complete then
        local record=s.encasements[f.machine.unit_number]
        if record and not f.original_start then f.original_start=record.started end
        if f.original_start and not f.left and tick>=f.original_start+1620 then
            check("contact-interruption-before-cocoon",not record.cocoon)
            check("contact-interruption-teleport-away",f.machine.teleport({f.position.x+64,f.position.y}))
            f.left=tick
        elseif f.left and not f.returned and tick>=f.left+90 then
            check("contact-interruption-clears-before-old-grace",not record)
            check("contact-interruption-teleport-back",f.machine.teleport(f.position));f.returned=tick
        elseif f.returned and record and not f.renewed then
            f.renewed=record.started
            check("renewed-contact-has-fresh-clock",f.renewed>=f.returned and f.renewed>f.original_start)
        end
        if f.original_start and not f.old_deadline_checked and tick>=f.original_start+config.contact_ticks then
            check("interrupted-contact-no-cocoon-at-old-deadline",not record or not record.cocoon)
            f.old_deadline_checked=true
        end
        if record and record.cocoon then
            check("renewed-contact-full-uninterrupted-interval",f.renewed and tick-f.renewed>=config.contact_ticks
                and record.deadline>=f.renewed+config.contact_ticks+config.rescue_ticks)
            record.cocoon.die(game.forces.player);f.machine.teleport({f.position.x+64,f.position.y})
            f.contact_complete=true
        end
    end
    if not f.growth_complete then
        for _,target in ipairs(f.targets) do
            local record=s.encasements[target.id]
            if record and record.cocoon and not target.deadline then
                target.deadline=record.deadline
                check("natural-contact-and-cocoon-"..target.id,record.started>=f.start
                    and record.deadline-record.started>=config.contact_ticks+config.rescue_ticks)
            end
            if target.deadline and tick<target.deadline and tick>=target.deadline-60 and not target.window_checked then
                check("natural-target-survives-rescue-window-"..target.id,target.entity.valid);target.window_checked=true
            end
            if not target.entity.valid and not target.consumed then
                check("natural-target-consumed-after-deadline-"..target.id,target.deadline and tick>=target.deadline,
                    {tick=tick,deadline=target.deadline,death=bloom.qc.deaths[target.id]})
                target.consumed=true
            end
        end
        if f.tank.valid and f.tank.get_fluid_count("ei-geothermal-hot-brine")<f.initial_fluid then f.heat_withdrawn=true end
        if f.colony.stage>=2 and f.targets[1].consumed and f.targets[2].consumed then
            check("natural-emergence-reaches-stage-two",f.colony.biomass>=128 and f.heat_withdrawn)
            check("natural-consumption-bounded-material-ledger",f.colony.consumed_biomass==f.targets[1].value+f.targets[2].value)
            conservation(f.colony,"natural-stage-two");f.growth_complete=true
        end
    end
    if not f.final_checked and tick-f.start>=12720 then
        check("natural-contact-regression-completed",f.contact_complete)
        check("natural-growth-regression-completed",f.growth_complete,{biomass=f.colony.biomass,stage=f.colony.stage,stock=f.colony.stock})
        f.final_checked=true
    end
end
return model
