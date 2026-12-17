-- Private native assertions. Synthetic actors own real native characters and render handles.
local support=require("__esir-qc-native-tests__.support")
local scheduler=require("__exotic-space-industries-remembrance__/lib/runtime-scheduler")
local assets=require("__exotic-space-industries-remembrance__/lib/arrival-effects-manifest")
local choices=require("__esir-qc-native-tests__.arrival-choices")
local model={}
local longest=assets.frames
for _,variant in ipairs(assets.variants) do longest=math.max(longest,variant.frames or assets.frames) end
local checks={}
local phase=support.phase()
local function check(name,condition,detail)
    checks[#checks+1]={name=name,passed=not not condition,detail=detail and tostring(detail)}
    assert(condition,name)
end
local function count(t) local n=0;for _ in pairs(t) do n=n+1 end;return n end
local function root() return storage.ei.arrival_effects end

-- Invoke the registered production callbacks with the native test player. This
-- qualifies dispatch/admission wiring; network reconnect and real cutscene events
-- remain separate from callback invocation.
local function entry_hooks(tick,arrival,echo,surface)
    storage.arrival_qc_entry_hooks=true
    local player=assert(game.players[1])
    player.teleport({0,0},surface)
    echo.cancel_arrival(player.index)
    local character=assert(player.character)
    player.set_controller{type=defines.controllers.spectator}
    echo.queue_arrival(player.index);echo.flush_pending_arrivals{tick=tick}
    check("characterless-waits",storage.ei.pending_arrivals[player.index] and root().active[player.index]==nil)
    player.set_controller{type=defines.controllers.character,character=character}
    echo.flush_pending_arrivals{tick=tick}
    check("character-ready-admits",root().active[player.index]~=nil)
    local initial=root().active[player.index]
    for _,name in ipairs{"on_player_created","on_player_joined_game","on_player_respawned","on_cutscene_finished","on_cutscene_cancelled","on_singleplayer_init"} do
        local handler=assert(script.get_event_handler(defines.events[name]),name)
        handler{player_index=player.index,name=defines.events[name],tick=tick}
        echo.flush_pending_arrivals{tick=tick}
        check(name.."-active-deduplicates",root().active[player.index]==initial)
        echo.cancel_arrival(player.index)
        handler{player_index=player.index,name=defines.events[name],tick=tick}
        echo.flush_pending_arrivals{tick=tick}
        initial=root().active[player.index]
        check(name.."-new-full-arrival",initial and initial.started==tick)
    end
    local newer=surface.create_entity{name="character",position={1,0},force=player.force}
    player.set_controller{type=defines.controllers.character,character=newer}
    script.get_event_handler(defines.events.on_player_respawned){player_index=player.index,name=defines.events.on_player_respawned,tick=tick}
    echo.flush_pending_arrivals{tick=tick}
    check("respawn-callback-replaces-character",root().active[player.index].character==newer)
    for _,name in ipairs{"on_player_died","on_player_removed","on_player_changed_surface"} do
        echo.queue_arrival(player.index)
        script.get_event_handler(defines.events[name]){player_index=player.index,name=defines.events[name],tick=tick}
        check(name.."-cleans-owned-state",root().active[player.index]==nil and not storage.ei.pending_arrivals[player.index])
        echo.queue_arrival(player.index);echo.flush_pending_arrivals{tick=tick}
    end
    echo.cancel_arrival(player.index)
    echo.queue_arrival(65535);echo.flush_pending_arrivals{tick=tick}
    check("missing-player-pruned",not storage.ei.pending_arrivals[65535])
    storage.arrival_qc_entry_hooks=false
end

---@param tick MapTick
---@param arrival ArrivalEffectsModule
---@param echo table Production entrypoint module, adapted only for fixture bootstrap isolation.
---@return table Completion, assertions and native metrics for the private harness.
function model.step(tick,arrival,echo)
    if support.config.parameters.choices then return choices.step(tick,arrival,echo,check,checks) end
    local q=storage.arrival_qc
    if not q then
        check("candidate-initialization",phase=="candidate")
        local surface=game.create_surface("arrival-native-fixture",{width=96,height=96,autoplace_controls={}})
        surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
        local tiles={};for x=-32,32 do for y=-32,32 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        surface.set_tiles(tiles)
        storage.arrival_qc_actors={}
        if storage.ei.arrival_effects then
            for index in pairs(storage.ei.arrival_effects.active) do arrival.cancel(index) end
        end
        storage.ei.arrival_effects=nil
        storage.ei.arrival_waves={{tick=tick+99}}
        storage.ei.arrival_waves_next_due_tick=tick+99
        q={started=tick,expected=game.create_random_generator(),rolls=0,variants={},repeats=0,surface=surface}
        storage.arrival_qc=q
        for i=1,16 do
            local pos={x=(i-1)%4*12-18,y=math.floor((i-1)/4)*12-18}
            local character=surface.create_entity{name="character",position=pos,force="player"}
            assert(character)
            local actor={index=1000+i,valid=true,character=character,surface=surface,position=pos}
            storage.arrival_qc_actors[actor.index]=actor
            check("admit-"..i,arrival.start(actor,tick))
            local record=root().active[actor.index]
            local expected=q.expected(1,3);q.rolls=q.rolls+1
            check("dedicated-map-seeded-roll-"..i,record.variant==expected)
            q.variants[record.variant]=true
            if q.last==record.variant then q.repeats=q.repeats+1 end;q.last=record.variant
            check("duplicate-does-not-reroll-"..i,not arrival.start(actor,tick+1) and root().active[actor.index]==record)
        end
        check("sixteen-active-records",count(root().active)==16)
        check("first-admission-retires-legacy-queue",storage.ei.arrival_waves==nil and storage.ei.arrival_waves_next_due_tick==nil)
        check("sixteen-indexed-deadlines",scheduler.deadline_count(root().due)==16)
        return {complete=false}
    end
    local elapsed=tick-q.started
    if phase~="candidate" and not q.reload_checked then
        check("saved-active-selection",q.saved_variant==root().active[1001].variant)
        check("saved-original-start",q.saved_started==root().active[1001].started)
        local selected=root().active[1001].variant
        arrival.repair(tick)
        check("repair-preserves-choice",root().active[1001].variant==selected)
        q.reload_checked=true
    end
    if elapsed==30 then
        local actor=storage.arrival_qc_actors[1001]
        local origin=root().active[1001].position
        actor.character.teleport({actor.position.x+3,actor.position.y})
        actor.position=actor.character.position
        check("walking-keeps-effect-origin",root().active[1001].position.x==origin.x and origin.x~=actor.position.x)
        local repair_actor
        for _,candidate in pairs(root().active) do
            if count(candidate.handles)>=2 then repair_actor=candidate;break end
        end
        local key,lost=next(repair_actor.handles)
        local old_id=lost.id;lost.destroy()
        local other_key,old_layer_handle=next(repair_actor.handles,key)
        old_layer_handle.render_layer="floor"
        storage.ei.arrival_waves={{tick=tick+99}}
        arrival.repair(tick)
        local record=repair_actor;local restored=record.handles[key]
        check("repair-recreates-lost-native-handle",restored.valid and restored.id~=old_id)
        for _,layer in ipairs(assets.variants[record.variant].layers) do
            if layer.name==other_key then
                check("repair-relayers-existing-handle",record.handles[other_key].id==old_layer_handle.id and old_layer_handle.render_layer==layer.render_layer)
            end
            if layer.name==key then
                check("repair-restores-original-frame-clock",restored.animation_offset==(-record.started-layer.offset-1)%layer.frames)
            end
        end
        check("legacy-queue-retired",storage.ei.arrival_waves==nil and storage.ei.arrival_waves_next_due_tick==nil)
        check("repair-keeps-one-deadline-per-actor",scheduler.deadline_count(root().due)==16)
    elseif elapsed==42 and longest>assets.frames then
        for _,record in pairs(root().active) do
            if record.duration==longest then
                local before=record.light
                local started,variant=record.started,record.variant
                record.duration=nil -- Save created under the earlier shared clock.
                arrival.repair(tick)
                check("old-duration-handles-replaced",not before.valid and record.light.valid)
                check("old-duration-preserves-choice-and-start",record.duration==longest and record.variant==variant and record.started==started)
                break
            end
        end
    elseif elapsed==60 then
        local actor=storage.arrival_qc_actors[1001]
        local record=root().active[1001]
        local selected,started=record.variant,record.started
        local stale=q.surface.create_entity{name="character",position={30,30},force="player"}
        stale.destroy();record.character=stale
        check("stale-reference-same-native-unit-deduplicates",not arrival.start(actor,tick))
        check("stale-reference-rebinds-current-character",record.character==actor.character)
        check("stale-reference-preserves-choice-and-clock",record.variant==selected and record.started==started)
        arrival.repair(tick)
        check("stale-reference-repair-keeps-cohort",count(root().active)==16 and scheduler.deadline_count(root().due)==16)
    elseif elapsed==90 then
        local handles=0
        local foreground={ground="163",rear="164",front="165",luminous="166"}
        for _,r in pairs(root().active) do
            for name,h in pairs(r.handles) do
                check("native-animation-speed-"..h.id,h.valid and h.animation_speed==1)
                if support.config.parameters.diagnostic_timing_atlas then
                    check("global-clock-cancelled-"..h.id,h.animation_offset>=0 and (tick+1+h.animation_offset)%144==elapsed%144)
                else
                    check("foreground-layer-"..name,h.render_layer==foreground[name:match("^%a+")],h.render_layer)
                end
                handles=handles+1
            end
            if r.light and r.light.valid then handles=handles+1 end
        end
        local expected_handles=16 -- One light per character plus each active animation segment.
        for _,record in pairs(root().active) do
            for _,layer in ipairs(assets.variants[record.variant].layers) do
                if elapsed>=layer.offset and elapsed<layer.offset+layer.frames then expected_handles=expected_handles+1 end
            end
        end
        check("bounded-render-handles",handles==expected_handles,handles)
        q.maximum_handles=handles
    elseif elapsed==120 and phase=="candidate" then
        q.saved_variant=root().active[1001].variant;q.saved_started=root().active[1001].started
        check("full-duration-not-legacy-sixty",root().active[1001]~=nil)
        if support.config.checkpoint then
            return {complete=true,checks=checks,metrics={active=16,handles=q.maximum_handles,elapsed=elapsed}}
        end
    elseif elapsed==144 and support.config.parameters.diagnostic_timing_atlas then
        for _,record in pairs(root().active) do
            check("segment-boundary-handle-count-"..record.player_index,count(record.handles)==4)
            for name,handle in pairs(record.handles) do
                check("segment-boundary-timing-"..handle.id,name:sub(-2)=="-1" and (tick+1+handle.animation_offset)%144==0)
            end
        end
    elseif elapsed==assets.frames and longest>assets.frames then
        arrival.update(tick)
        local survivors=0
        for _,record in pairs(root().active) do
            check("long-arrival-past-shared-clock-"..record.player_index,record.duration>assets.frames)
            check("long-arrival-still-deduplicates-"..record.player_index,not arrival.start(storage.arrival_qc_actors[record.player_index],tick))
            survivors=survivors+1
        end
        check("mixed-durations-leave-only-long-arrivals",survivors>0 and survivors<16)
    elseif elapsed>=longest and not q.finished then
        arrival.update(tick)
        check("all-authored-clocks-complete",next(root().active)==nil)
        check("deadline-queue-empty",scheduler.deadline_count(root().due)==0)
        check("idle-gate-false",not arrival.has_due(tick+100000))
        local actor=storage.arrival_qc_actors[1001]
        for i=1,96 do
            check("independent-new-arrival-"..i,arrival.start(actor,tick))
            local selected=root().active[1001].variant
            check("no-rng-consumption-during-repair-"..i,selected==q.expected(1,3))
            q.variants[selected]=true;if q.last==selected then q.repeats=q.repeats+1 end;q.last=selected
            arrival.cancel(actor.index)
        end
        check("all-three-branches",count(q.variants)==3)
        check("consecutive-repeats-permitted",q.repeats>0,q.repeats)
        arrival.start(actor,tick)
        local obsolete=actor.character;actor.character=q.surface.create_entity{name="character",position=actor.position,force="player"}
        check("new-character-replaces-active",arrival.start(actor,tick+1) and root().active[1001].character==actor.character)
        obsolete.destroy()
        actor.character.destroy();arrival.repair(tick+2)
        check("invalid-character-cleans",root().active[1001]==nil)
        actor.character=q.surface.create_entity{name="character",position=actor.position,force="player"}
        arrival.start(actor,tick+3);actor.surface=game.surfaces[1];arrival.repair(tick+4)
        check("changed-surface-cleans",root().active[1001]==nil)
        check("no-accumulating-state",next(root().active)==nil and scheduler.deadline_count(root().due)==0)
        entry_hooks(tick,arrival,echo,q.surface)
        check("entry-hook-cleanup",next(root().active)==nil and scheduler.deadline_count(root().due)==0)
        q.finished=true
        return {complete=true,checks=checks,metrics={synthetic_simultaneous_arrivals=16,maximum_handles=q.maximum_handles,
            timeline_ticks=longest,repeats=q.repeats,network_clients_tested=0}}
    end
    return {complete=false}
end
return model
