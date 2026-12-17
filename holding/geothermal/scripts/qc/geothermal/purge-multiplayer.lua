-- Private two-client native cannon fixture. Production dispatch owns hits and
-- sterile ground. This observer retains only actual impact witnesses and checks
-- their ledger through late join, server save/reload and overlapping renewal.
local bloom=require("scripts/control/mantle-bloom")
local balance=require("lib/geothermal-config")
local config=require("__esir-qc-native-tests__.fixture-config")
local first_step=true

---@param name string
---@param passed boolean
---@param detail any
local function check(name,passed,detail)
    local f=storage.ei.geothermal_multiplayer_qc
    f.checks[#f.checks+1]={name=name,passed=not not passed,detail=detail}
    if not passed then
        local failure={passed=false,run_id=config.run_id,input_hash=config.input_hash,
            phase=f.phase,name=name,detail=detail,checks=f.checks}
        helpers.write_file("geothermal-multiplayer/failure.json",helpers.table_to_json(failure),false)
        log("ESIR_PURGE_MP_FAILURE "..helpers.table_to_json(failure))
    end
    assert(passed,"Purge multiplayer fixture failed: "..name)
end

---@param event EventData.on_script_trigger_effect
local function observe(event)
    local f=storage.ei and storage.ei.geothermal_multiplayer_qc
    if not f then return end
    if event.effect_id=="foam-library-start" and event.source_entity and event.source_entity.valid then
        for index,body in ipairs(f.turrets) do
            if body==event.source_entity then f.muzzles[index]=event.source_position;return end
        end
    end
    if event.effect_id=="esir-qc-purge-mp-visual" then
        local entity=event.source_entity
        if not entity or not entity.valid or entity.surface~=f.surface then return end
        local best,distance,second
        for index,turret in ipairs(f.turrets) do
            local p,b=entity.position,f.muzzles[index]
            if b then
                local d=(p.x-b.x)^2+(p.y-b.y)^2
                if not distance or d<distance then second=distance;best,distance=index,d
                elseif not second or d<second then second=d end
            end
        end
        assert(best and distance<4 and (not second or second-distance>1),"Visual creation has no unique native muzzle")
        f.visual[best]=f.visual[best]+1;f.last_visual[best]=event.tick
        return
    end
    if event.effect_id~=balance.ground_impact_effect then return end
    local p=event.target_position
    if not p or event.surface_index~=f.surface.index or math.abs(p.x)>16 or math.abs(p.y)>16 then return end
    f.impacts[#f.impacts+1]={tick=event.tick,position={x=p.x,y=p.y},surface=event.surface_index}
    f.last_impact=event.tick
    if f.phase=="renewal" then f.renewal_first_impact=f.renewal_first_impact or event.tick end
    -- Independent circle/rectangle intersection over this bounded clear fixture.
    for x=math.floor(p.x-balance.purge_radius),math.floor(p.x+balance.purge_radius) do
        for y=math.floor(p.y-balance.purge_radius),math.floor(p.y+balance.purge_radius) do
            local nearest_x=math.max(x,math.min(p.x,x+1))
            local nearest_y=math.max(y,math.min(p.y,y+1))
            if (nearest_x-p.x)^2+(nearest_y-p.y)^2<balance.purge_radius^2 then
                local key=event.surface_index..":"..x..":"..y
                f.expected[key]=math.max(f.expected[key] or 0,event.tick+balance.sterile_ticks)
            end
        end
    end
end

---@param label string
local function capture(label)
    local f=storage.ei.geothermal_multiplayer_qc
    for _,player in pairs(game.connected_players) do
        game.take_screenshot{player=player,by_player=player,surface=f.surface,position={-3,1},resolution={800,600},zoom=1,
            path="geothermal-multiplayer/"..label.."-peer-"..player.index..".png",
            show_gui=false,daytime=0,force_render=true,hide_clouds=true,hide_fog=true}
    end
end

local function fluids(f)
    local result={}
    for index,turret in ipairs(f.turrets) do result[index]=turret.get_fluid_count("ei-geothermal-sterilant") end
    return result
end

---@param f table
---@return table
local function snapshot(f)
    local s=bloom.state()
    local controller={}
    local foam=storage.ei.geothermal_purge_foam
    for index,body in ipairs(f.turrets) do
        local entry=foam and foam.entries[body.unit_number]
        local slot=foam and foam.due.indices[body.unit_number]
        controller[index]={unit=body.unit_number,body_valid=body.valid,stream_valid=entry and entry.stream.valid or false,
            profile=entry and entry.profile,surface=entry and entry.surface,force=entry and entry.force,
            target=entry and entry.target and entry.target.valid and entry.target.unit_number,
            due=slot and foam.due.nodes[slot].due,queue_index=slot}
    end
    return {expected=table.deepcopy(f.expected),sterilized=table.deepcopy(s.sterilized),
        queue=table.deepcopy(s.sterile_queue),pending=table.deepcopy(s.pending_ground),
        fluid=fluids(f),supplied=table.deepcopy(f.supplied),damage=f.damage,impacts=table.deepcopy(f.impacts),
        visual=table.deepcopy(f.visual),controller=controller,controller_restored=f.controller_restored==true}
end

local function verify_controller(f,label,saved)
    local state=storage.ei.geothermal_purge_foam
    check(label.."-controller-admitted",state and table_size(state.entries)==2 and #state.due.nodes==2)
    local custody={}
    for index,body in ipairs(f.turrets) do
        local entry=state.entries[body.unit_number]
        local slot=state.due.indices[body.unit_number]
        check(label.."-live-custody-"..index,entry and entry.body==body and entry.stream.valid
            and slot and state.due.nodes[slot].key==body.unit_number
            and entry.surface==body.surface.index and entry.force==body.force.index)
        if saved then
            local old=saved[index]
            check(label.."-same-native-stream-"..index,entry.stream==old.stream and entry.body==old.body
                and entry.profile==old.profile and entry.surface==old.surface and entry.force==old.force)
        end
        custody[index]={body=entry.body,stream=entry.stream,profile=entry.profile,surface=entry.surface,force=entry.force}
    end
    return custody
end

local function begin_window(f,tick)
    f.window_tick=tick;f.window_visual=table.deepcopy(f.visual)
end

local function verify_window(f,tick,label)
    assert(tick-f.window_tick==40,"Controller witness must cover exactly40ticks")
    for index,count in ipairs(f.visual) do
        check(label.."-ten-batches-"..index,count-f.window_visual[index]==10,
            {before=f.window_visual[index],after=count,ticks=40})
    end
    verify_controller(f,label)
end

---@param label string
---@param tick MapTick
local function report(label,tick)
    local f=storage.ei.geothermal_multiplayer_qc
    local value={passed=true,run_id=config.run_id,input_hash=config.input_hash,engine=script.active_mods.base,
        label=label,tick=tick,connected=#game.connected_players,checks=f.checks,
        catalogue_sha256=config.catalogue_sha256,snapshot=snapshot(f)}
    local path="geothermal-multiplayer/"..label..".json"
    local text=helpers.table_to_json(value)
    helpers.write_file(path,text,false,0)
    for _,player in pairs(game.connected_players) do
        helpers.write_file(path,text,false,player.index)
    end
    capture(label)
end

---@param f table
---@param label string
local function verify_ground(f,label)
    local s=bloom.state()
    check(label.."-actual-native-impacts",#f.impacts>0,#f.impacts)
    check(label.."-empty-ground-covered",table_size(f.expected)>=30,table_size(f.expected))
    check(label.."-no-extra-treated-cells",table_size(s.sterilized)==table_size(f.expected))
    for key,expiry in pairs(f.expected) do
        check(label.."-expiry-"..key,s.sterilized[key]==expiry,{expected=expiry,actual=s.sterilized[key]})
        local index=s.sterile_queue.indices[key]
        check(label.."-queued-"..key,index and s.sterile_queue.nodes[index].key==key
            and s.sterile_queue.nodes[index].due<=expiry)
    end
    local seen={}
    for _,node in ipairs(s.sterile_queue.nodes) do
        check(label.."-unique-"..node.key,not seen[node.key] and f.expected[node.key]~=nil)
        seen[node.key]=true
    end
    check(label.."-pending-resolved",next(s.pending_ground)==nil)
end

---@param f table
---@param tick MapTick
local function supply(f,tick)
    f.burst_started=tick;f.last_impact=tick;f.burst_damage=f.damage
    f.burst_available={}
    for index,turret in ipairs(f.turrets) do
        local before=turret.get_fluid_count("ei-geothermal-sterilant")
        local accepted=turret.insert_fluid{name="ei-geothermal-sterilant",amount=40}
        check("burst-"..f.phase.."-finite-supply-"..index,accepted==40,accepted)
        f.supplied[index]=(f.supplied[index] or 0)+accepted
        f.burst_available[index]=before+accepted
    end
end

---@param tick MapTick
local function prepare(tick)
    local surface=game.planets.nauvis.surface
    surface.request_to_generate_chunks({0,0},3);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{area={{-48,-48},{48,48}}}) do
        if entity.type~="character" then entity.destroy() end
    end
    local tiles={}
    for x=-32,32 do for y=-32,32 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
    local f={phase="first-burst",surface=surface,checks={},impacts={},expected={},supplied={},damage=0,players={},
        visual={0,0},last_visual={},muzzles={}}
    storage.ei.geothermal_multiplayer_qc=f
    f.target=assert(surface.create_entity{name="ei-mantle-bloom-root",position={0,0},force="enemy"})
    f.turrets={}
    -- East-facing ports run north/south. Four-tile spacing joins the supplies,
    -- invalidating independent per-cannon debit snapshots during insertion.
    -- Keep overlapping impacts on one target, with physically isolated supplies.
    for _,p in ipairs{{-9,0},{-9,8}} do
        f.turrets[#f.turrets+1]=assert(surface.create_entity{name="ei-geothermal-purge-turret",position=p,
            direction=defines.direction.east,force="player"})
    end
    for index,turret in ipairs(f.turrets) do
        for port,connection in ipairs(turret.get_fluid_box_pipe_connections(1)) do
            check("isolated-supply-"..index.."-"..port,connection.target==nil,
                {position=connection.position,target_position=connection.target_position})
        end
    end
    supply(f,tick)
    return f
end

---@param tick MapTick
local function step(tick)
    if #game.connected_players==0 then return end
    local f=storage.ei.geothermal_multiplayer_qc or prepare(tick)
    if first_step then
        first_step=false
        -- A late peer loads the already-restored server state. Its fresh Lua
        -- locals must not append a second set of checks to synchronized storage.
        if f.phase=="saved" and not f.controller_restored then
            f.reloaded=true
            verify_controller(f,"reload-entry",f.saved_controller)
            f.controller_restored=true
        end
    end
    for _,player in pairs(game.connected_players) do
        if not f.players[player.index] then
            player.set_controller{type=defines.controllers.god};player.teleport({-3,1},f.surface)
            player.force.chart(f.surface,{{-32,-32},{32,32}})
            f.players[player.index]=true
        end
    end
    if f.phase=="complete" then return end
    f.damage=f.damage+f.target.max_health-f.target.health
    f.target.health=f.target.max_health
    if f.phase=="active-warmup" or f.phase=="waiting-peer" or f.phase=="active-joined"
        or f.phase=="saved" or f.phase=="active-rejoined" then
        for index,turret in ipairs(f.turrets) do
            f.supplied[index]=f.supplied[index]+turret.insert_fluid{name="ei-geothermal-sterilant",amount=100}
        end
    end
    if f.renewal_first_impact and tick==f.renewal_first_impact+16 then
        capture("renewal-firing")
        f.firing_capture_tick=tick
    end
    if f.phase=="saved" and f.reloaded and #game.connected_players==2 then
        check("reload-impact-history-preserved",#f.impacts>=f.saved_impact_count)
        verify_controller(f,"both-rejoined",f.saved_controller)
        f.phase="active-rejoined";begin_window(f,tick)
    elseif f.phase=="active-rejoined" and tick-f.window_tick==40 then
        verify_window(f,tick,"reload-active");report("rejoined",tick)
        f.phase="active-drain"
    elseif f.phase=="active-drain" and fluids(f)[1]<.392 and fluids(f)[2]<.392 and tick-f.last_impact>=180 then
        verify_ground(f,"active-drained")
        f.before_renewal=table.deepcopy(f.expected)
        f.phase="renewal-warmup";f.renewal_after=tick+180
    elseif f.phase=="renewal-warmup" and tick>=f.renewal_after then
        f.phase="renewal";supply(f,tick)
    elseif f.phase=="waiting-peer" and #game.connected_players==2 then
        verify_controller(f,"late-join");f.phase="active-joined";begin_window(f,tick)
    elseif f.phase=="active-joined" and tick-f.window_tick==40 then
        verify_window(f,tick,"late-join-active")
        f.phase="saved";f.saved_controller=verify_controller(f,"checkpoint-active")
        f.saved_impact_count=#f.impacts
        report("checkpoint",tick)
        game.server_save("geothermal-mp-checkpoint")
    elseif f.phase=="active-warmup" then
        if not f.window_tick and f.last_visual[1] and f.last_visual[2]
            and tick-f.last_visual[1]<=4 and tick-f.last_visual[2]<=4 then begin_window(f,tick) end
        if f.window_tick and tick-f.window_tick==40 then
            verify_window(f,tick,"first-client-active")
            f.phase="waiting-peer";report("first-client",tick)
        end
    elseif f.phase=="first-burst" or f.phase=="renewal" then
        assert(tick-f.burst_started<1800,"Finite purge burst did not settle")
        local amounts=fluids(f)
        if amounts[1]<.392 and amounts[2]<.392 and tick-f.last_impact>=180 then
            verify_ground(f,f.phase)
            local burst_damage=f.damage-f.burst_damage
            check(f.phase.."-native-damage",burst_damage>0,burst_damage)
            for index,remaining in ipairs(amounts) do
                local consumed=f.burst_available[index]-remaining
                local unit=balance.purge_reference_fluid_consumption*(balance.purge_radius/balance.purge_reference_radius)^2
                check(f.phase.."-area-priced-debit-"..index,consumed>0
                    and math.abs(consumed/unit-math.floor(consumed/unit+.5))<.001,{consumed=consumed,unit=unit})
            end
            if f.phase=="first-burst" then
                f.finite_first_snapshot=snapshot(f)
                f.phase="active-warmup";f.window_tick=nil
            else
                local renewed=0
                for key,expiry in pairs(f.before_renewal) do
                    if f.expected[key] and f.expected[key]>expiry then renewed=renewed+1 end
                end
                check("overlapping-impacts-renew-deadlines",renewed>=30,renewed)
                check("both-peers-active-foam-captured",f.firing_capture_tick~=nil and #game.connected_players==2)
                f.phase="complete";report("complete",tick)
            end
        end
    end
end
remote.add_interface("esir-geothermal-multiplayer",{step=step,observe=observe})
