-- Private native audio fixture; sole dispatcher. Contract: README.md#contract.
-- Storage owns the surface, bounded turret set, case sequence and receipts.
-- on_tick supplies power and observes ammunition; it never plays sound itself.
local config = require("audio-config")
local cases = config.cases
local testing = script.test_arg ~= nil
local reloading = script.test_arg == "audio-review-reload"
local root_name = "audio_review_panel"

---@class AudioReviewRow
---@field entity LuaEntity
---@field target LuaEntity|nil
---@field previous integer
---@field x number
---@field enable_tick uint|nil

---@param turret LuaEntity
---@return integer
local function rounds(turret)
    local inventory = turret.get_inventory(defines.inventory.turret_ammo)
    local total = 0
    if inventory then
        for i=1,#inventory do
            local stack = inventory[i]
            if stack.valid_for_read then total=total+(stack.count-1)*stack.prototype.magazine_size+stack.ammo end
        end
    end
    return total
end

local function update_labels()
    local s=storage.audio_review
    for _,player in pairs(game.players) do
        local gui=player.gui.left[root_name]
        if gui then gui.status.caption=cases.variants[s.choice].label.." | "..s.count.." turret(s) | "..
            (s.phase_label or (s.firing and "Firing" or "Stopped")).." | "..(s.far and "Far" or "Near") end
    end
end

---@param player LuaPlayer
local function panel(player)
    local old=player.gui.left[root_name]
    if old then old.destroy() end
    local gui=player.gui.left.add{type="frame",name=root_name,direction="vertical",caption="Turret audio comparison"}
    gui.style.top_margin=180
    local choices=gui.add{type="flow",direction="vertical"}
    for i,spec in ipairs(cases.variants) do
        choices.add{type="button",caption=spec.label,tags={audio_review=true,choice=i}}
    end
    for _,row in ipairs({{{"Fire / Stop","fire"},{"Cycle all","cycle"}},
                         {{"1 / 4 / 8 turrets","count"},{"Near / Far","distance"}},
                         {{"Transition sequence","transitions"},{"Save checkpoint","save"}}}) do
        local flow=gui.add{type="flow"}
        for _,button in ipairs(row) do
            flow.add{type="button",caption=button[1],tags={audio_review=true,action=button[2]}}
        end
    end
    gui.add{type="label",name="status",caption="Ready"}
    gui.add{type="label",caption="Cycle: 6 s firing, 2 s quiet. Transitions end stopped."}
end

---@param row AudioReviewRow
---@param y number
local function target_at(row,y)
    if row.target and row.target.valid then row.target.destroy() end
    row.target=assert(storage.audio_review.surface.create_entity{
        name="audio-review-target",position={row.x,y},force="enemy"})
    row.target.destructible=false
    if row.entity.valid and y>-32 then row.entity.shooting_target=row.target end
end

---@param tick uint
local function select_variant(tick)
    local s=storage.audio_review
    for _,row in ipairs(s.rows) do
        if row.entity.valid then row.entity.destroy() end
        if row.target and row.target.valid then row.target.destroy() end
    end
    s.rows={};s.started=tick;s.shots=0;s.refill=true;s.power=true
    for i=1,s.count do
        local x=(i-(s.count+1)/2)*4
        local turret=assert(s.surface.create_entity{name=cases.variants[s.choice].name,position={x,0},force="audio-review"})
        turret.orientation=0
        turret.insert{name="firearm-magazine",count=200}
        turret.energy=666000
        turret.disabled_by_script=not s.firing
        local row={entity=turret,previous=rounds(turret),x=x}
        target_at(row,-14)
        s.rows[#s.rows+1]=row
    end
    update_labels()
end

---@param mode string
---@param tick uint
local function set_mode(mode,tick)
    local s=storage.audio_review
    s.firing=mode~="stop" and mode~="remove"
    s.refill=mode~="no-ammo";s.power=mode~="no-power"
    for i,row in ipairs(s.rows) do
        if row.entity.valid then
            row.enable_tick=mode=="stagger" and tick+(i-1)*15 or nil
            row.entity.disabled_by_script=not s.firing or row.enable_tick~=nil
            if mode=="no-target" then
                if row.target and row.target.valid then row.target.destroy() end
            elseif mode=="out-of-range" then target_at(row,-45)
            elseif mode=="retarget" then target_at(row,-18)
            elseif mode=="restore" then target_at(row,-14) end
            if mode=="no-ammo" then row.entity.get_inventory(defines.inventory.turret_ammo).clear() end
            if mode=="no-power" then row.entity.energy=0 end
            row.previous=rounds(row.entity)
            if mode=="remove" then row.entity.destroy() end
        end
    end
end

---@param player LuaPlayer
local function position_player(player)
    local s=storage.audio_review
    -- Keep the listener on the audition surface. The freeplay intro can replace
    -- the controller after on_player_created, so repair once next second.
    if player.controller_type==defines.controllers.cutscene then player.exit_cutscene() end
    if not player.character then
        player.set_controller{type=defines.controllers.god}
        assert(player.create_character(),"Audio review character creation failed")
    end
    player.set_controller{type=defines.controllers.character,character=player.character}
    assert(player.teleport({0,s.far and 32 or 8},s.surface),"Audio review listener teleport failed")
    player.character.destructible=false
    player.zoom=1
    panel(player);update_labels()
end

---@param tick uint
local function enter_phase(tick)
    local s=storage.audio_review
    local phase=s.sequence[s.phase]
    s.phase_started=tick;s.phase_shots=0;s.phase_steady=0;s.phase_label=phase.name
    set_mode(phase.mode,tick)
    update_labels()
    helpers.write_file("audio-review-phase.json",helpers.table_to_json{
        run_id=config.run_id,tick=tick,choice=s.choice,count=s.count,phase=phase.name},false)
end

---@param tick uint
local function enter_case(tick)
    local s=storage.audio_review
    local case=s.queue[s.case_index]
    s.choice=case.choice;s.count=case.count;s.firing=true
    select_variant(tick)
    s.sequence=case.transitions and cases.transitions or {
        {name="Steady fire",mode="fire",ticks=cases.fire_ticks,expect="firing"},
        {name="Quiet",mode="stop",ticks=cases.quiet_ticks,expect="silent"}}
    s.phase=1;enter_phase(tick)
end

---@param tick uint
---@param transitions boolean
local function start_review(tick,transitions)
    local s=storage.audio_review
    s.queue={};s.results={};s.case_index=1
    if transitions then s.queue[1]={choice=s.choice,count=s.count,transitions=true}
    else
        for i=1,#cases.variants do s.queue[#s.queue+1]={choice=i,count=s.count} end
    end
    enter_case(tick)
end

local function init()
    local surface=game.create_surface("audio-review",{width=128,height=128,autoplace_controls={}})
    surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
    for _,entity in pairs(surface.find_entities()) do if entity.valid then entity.destroy() end end
    local tiles={}
    for x=-48,48 do for y=-48,48 do tiles[#tiles+1]={name="lab-dark-1",position={x,y}} end end
    surface.set_tiles(tiles);surface.always_day=true
    local force=game.create_force("audio-review")
    force.set_cease_fire("player",true);game.forces.player.set_cease_fire(force,true)
    storage.audio_review={surface=surface,choice=cases.default_choice,count=1,far=false,firing=false,rows={},results={}}
    if testing then
        storage.audio_review.queue=config.native_cases;storage.audio_review.case_index=1
        enter_case(game.tick)
    else select_variant(game.tick) end
    for _,player in pairs(game.players) do position_player(player) end
    helpers.write_file("audio-review-prototypes.json",helpers.table_to_json(prototypes.mod_data["audio-review-audit"].data),false)
    if remote.interfaces.freeplay then remote.call("freeplay","set_skip_intro",true);remote.call("freeplay","set_disable_crashsite",true) end
end

script.on_init(init)
script.on_event(defines.events.on_player_created,function(event)
    position_player(game.get_player(event.player_index))
    if not testing then
        storage.audio_review.listener_due=event.tick+60
        storage.audio_review.capture_due=event.tick+120
    end
end)
script.on_event(defines.events.on_gui_click,function(event)
    local element=event.element
    if not element.valid or not element.tags.audio_review then return end
    local s=storage.audio_review;local tags=element.tags
    if tags.action=="distance" then
        s.far=not s.far
        for _,player in pairs(game.players) do position_player(player) end
    elseif tags.action=="save" then game.auto_save("audio-review-manual-checkpoint")
    elseif tags.action=="cycle" then start_review(event.tick,false)
    elseif tags.action=="transitions" then start_review(event.tick,true)
    else
        s.queue=nil;s.sequence=nil;s.phase_label=nil
        if tags.choice then s.choice=tags.choice;select_variant(event.tick)
        elseif tags.action=="count" then
            for i,count in ipairs(cases.counts) do
                if count==s.count then s.count=cases.counts[i%#cases.counts+1];break end
            end
            select_variant(event.tick)
        elseif tags.action=="fire" then
            local firing=not s.firing
            if #s.rows==0 or not s.rows[1].entity.valid or not s.rows[1].target or not s.rows[1].target.valid then select_variant(event.tick) end
            set_mode(firing and "restore" or "stop",event.tick)
        end
    end
    update_labels()
end)

---@param tick uint
local function finish_review(tick)
    local s=storage.audio_review
    local passed=true
    for _,row in ipairs(s.results) do passed=passed and row.passed end
    local report={run_id=config.run_id,input_hash=config.input_hash,engine_version=script.active_mods.base,
        complete=true,passed=passed,results=s.results,tick=tick,audio_playback_verified=false}
    helpers.write_file(testing and "audio-review-native.json" or "audio-review-transitions.json",helpers.table_to_json(report),false)
    s.queue=nil;s.sequence=nil;s.phase_label=nil;s.firing=false
    set_mode("stop",tick);update_labels()
    if testing then script.finish_test(passed) end
end

script.on_event(defines.events.on_tick,function(event)
    local s=storage.audio_review
    if s.listener_due and event.tick>=s.listener_due then
        for _,player in pairs(game.connected_players) do position_player(player) end
        s.listener_due=nil
    end
    -- --test-scenario suppresses saving. A private loopback-only server produces
    -- the firing checkpoint from the same stopped seed and unchanged helper bytes.
    if game.is_multiplayer() and not testing and not s.checkpoint_due then
        s.choice=cases.default_choice
        s.count=1;s.firing=true;select_variant(event.tick)
        s.checkpoint_due=event.tick+360
    end
    if s.checkpoint_due and event.tick==s.checkpoint_due then
        s.reload_checkpoint=true
        helpers.write_file("audio-review-checkpoint.json",helpers.table_to_json{
            run_id=config.run_id,input_hash=config.input_hash,complete=true,passed=s.shots>0,
            shots=s.shots,tick=event.tick,choice=s.choice},false)
        game.server_save("audio-review-checkpoint")
    end
    if s.capture_due and event.tick>=s.capture_due and game.connected_players[1] then
        local player=game.connected_players[1]
        game.take_screenshot{player=player,path="audio-review-ready.png",resolution={1440,900},show_gui=true}
        helpers.write_file("audio-review-ready.json",helpers.table_to_json{run_id=config.run_id,input_hash=config.input_hash,
            tick=event.tick,player=player.index,surface=player.surface.name,position=player.position,
            controller=player.controller_type,has_character=player.character~=nil,
            firing=s.firing,choice=s.choice,choices=#cases.variants},false)
        s.capture_due=nil
    end
    if reloading and not s.reload_started then
        assert(s.reload_checkpoint and s.choice==cases.default_choice,"Missing selected-sound checkpoint")
        s.reload_started=event.tick;s.reload_shots=0;s.queue=nil;s.sequence=nil
        -- Preserve checkpoint entities and their attack state; no rebuild or repair.
    end
    for _,row in ipairs(s.rows) do
        if row.entity.valid then
            if row.enable_tick and event.tick>=row.enable_tick then row.entity.disabled_by_script=false;row.enable_tick=nil end
            local remaining=rounds(row.entity)
            local consumed=math.max(0,row.previous-remaining)
            s.shots=s.shots+consumed
            if reloading then s.reload_shots=s.reload_shots+consumed end
            if s.sequence then
                s.phase_shots=s.phase_shots+consumed
                local phase=s.sequence[s.phase]
                if event.tick-s.phase_started>phase.ticks/2 then s.phase_steady=s.phase_steady+consumed end
            end
            if s.refill and remaining<500 then row.entity.insert{name="firearm-magazine",count=150} end
            row.previous=rounds(row.entity)
            if s.power then row.entity.energy=666000 end
        end
    end
    if reloading and event.tick-s.reload_started>=180 then
        local passed=s.reload_shots>0
        helpers.write_file("audio-review-reload.json",helpers.table_to_json{run_id=config.run_id,input_hash=config.input_hash,
            engine_version=script.active_mods.base,complete=true,passed=passed,shots=s.reload_shots,tick=event.tick,
            audio_playback_verified=false},false)
        script.finish_test(passed);return
    end
    if not s.sequence then return end
    local phase=s.sequence[s.phase]
    if event.tick-s.phase_started<phase.ticks then return end
    local passed=phase.expect=="observe" or (phase.expect=="firing" and s.phase_steady>0)
        or (phase.expect=="silent" and s.phase_steady==0)
    local case=s.queue[s.case_index]
    local first=s.rows[1].entity
    s.results[#s.results+1]={variant=cases.variants[s.choice].name,count=s.count,phase=phase.name,
        transitions=case.transitions or false,shots=s.phase_shots,steady_shots=s.phase_steady,
        window_ticks=phase.ticks/2,expect=phase.expect,passed=passed,
        first_turret=first.valid and {status=first.status,energy=first.energy,rounds=rounds(first),
            target=first.shooting_target and first.shooting_target.name or "none"} or {removed=true}}
    s.phase=s.phase+1
    if s.phase<=#s.sequence then enter_phase(event.tick)
    else
        s.case_index=s.case_index+1
        if s.case_index<=#s.queue then enter_case(event.tick) else finish_review(event.tick) end
    end
end)
