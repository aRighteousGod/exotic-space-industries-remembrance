-- Exercise the production picker, cue service and startup-only transition.
local support=require("__esir-qc-native-tests__.support")
local assets=require("__exotic-space-industries-remembrance__/lib/arrival-effects-manifest")
local scheduler=require("__exotic-space-industries-remembrance__/lib/runtime-scheduler")
local model={}
local function pool(mask)
    local eligible={}
    for i,v in ipairs(assets.variants) do
        local enabled=bit32.btest(mask,2^(i-1))
        settings.global["ei-arrival-"..v.name.."-enabled"]={value=enabled}
        if enabled then eligible[#eligible+1]=i end
    end
    return eligible
end
function model.step(tick,arrival,echo,check,checks)
    local root=storage.ei.arrival_effects
    local q=storage.arrival_choices
    if not q then
        local surface=game.create_surface("arrival-choice-test",{width=96,height=96})
        surface.request_to_generate_chunks({0,0},1);surface.force_generate_chunk_requests()
        surface.set_tiles{{name="refined-concrete",position={4,4}},{name="refined-concrete",position={6,4}}}
        local position={x=4,y=4}
        local character=surface.create_entity{name="character",position=position,force="player"}
        local actor={index=1001,valid=true,character=character,position=position,surface=surface}
        storage.arrival_qc_actors={[1001]=actor}
        local observer=surface.create_entity{name="steel-chest",position={6,4},force="enemy"}
        q={tick=tick,observer=observer,health=observer.health,engineer_health=character.health}
        storage.arrival_choices=q
        -- The ordinary bootstrap player is suppressed by the private adapter.
        local expected=game.create_random_generator()
        for mask=0,7 do
            local eligible=pool(mask)
            for n=1,5 do
                local index=eligible[1] or 0
                if #eligible>1 then index=eligible[expected(1,#eligible)] end
                local admitted,color=arrival.start(actor,tick)
                root=storage.ei.arrival_effects
                check("pool-"..mask.."-"..n,admitted and color and root.active[1001].variant==index)
                check("duplicate-"..mask.."-"..n,not arrival.start(actor,tick))
                arrival.cancel(1001)
            end
        end
        pool(1);arrival.start(actor,tick)
        pool(0);arrival.repair(tick)
        check("change-keeps-custom",root.active[1001].variant==1 and not arrival.start(actor,tick))
        arrival.cancel(1001)
        arrival.start(actor,tick)
        local other_position={x=4,y=7}
        surface.set_tiles{{name="refined-concrete",position=other_position}}
        local other=surface.create_entity{name="character",position=other_position,force="player"}
        local second={index=1002,valid=true,character=other,position=other_position,surface=surface}
        storage.arrival_qc_actors[1002]=second
        pool(1)
        check("start-second-custom",arrival.start(second,tick) and root.active[1002].variant==1)
        pool(2)
        check("classic-ring-zero",root.active[1001].next_ring==1)
        return {complete=false}
    end
    local elapsed=tick-q.tick
    local actor=storage.arrival_qc_actors[1001]
    if not settings.startup["ei-arrival-effects-enabled"].value then
        check("startup-cleans-active",not root.active[1001] and scheduler.deadline_count(root.due)==0)
        check("startup-cleans-custom",not root.active[1002] and not arrival.start(storage.arrival_qc_actors[1002],tick))
        check("startup-retains-map-pool",settings.global["ei-arrival-palimpsest-enabled"].value)
        check("loaded-entry-does-not-replay",not arrival.start(actor,tick))
        arrival.cancel(1001)
        local admitted,color=arrival.start(actor,tick)
        check("muted-distinct-reminder-only",admitted and not color and not arrival.start(actor,tick))
        check("muted-idle",not root.active[1001] and not arrival.has_due(tick+1000))
        return {complete=true,checks=checks}
    end
    local record=root.active[1001]
    if elapsed==5 and support.config.checkpoint then
        check("checkpoint-between-rings",record.next_ring==1)
        return {complete=true,checks=checks}
    elseif elapsed==11 or elapsed==21 then
        local ring=elapsed==11 and 2 or 3
        check("ring-"..ring,record and record.variant==0 and record.next_ring==ring)
        check("running-custom-keeps-original-"..ring,root.active[1002].variant==1)
        local count=#record.classic_objects
        arrival.repair(tick)
        check("repair-keeps-ring-"..ring,#record.classic_objects==count and record.next_ring==ring)
        if ring==3 then
            local id=record.caption.id
            arrival.repair(tick)
            check("one-classic-warning",record.caption.valid and record.caption.id==id and record.caption_shadow.valid)
        end
    elseif elapsed==142 then
        check("warning-expired",record and not record.caption.valid and not record.caption_shadow.valid)
        check("classic-harmless",q.observer.health==q.health and actor.character.health==q.engineer_health)
        arrival.cancel(1002)
    elseif elapsed>=301 then
        check("classic-cleanup",not root.active[1001] and not arrival.has_due(tick+1000))
        arrival.start(actor,tick)
        check("next-entry-uses-edited-pool",root.active[1001].variant==2)
        arrival.cancel(1001)
        return {complete=true,checks=checks}
    end
    return {complete=false}
end
return model
