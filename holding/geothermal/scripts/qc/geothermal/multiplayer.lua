-- Private two-client fixture. The host appends this module to the staged main mod.
-- Normal production dispatch remains active. Reports are written independently
-- by the server and both connected clients from the same deterministic snapshot.
local geothermal = require("scripts/control/geothermal")
local gui = require("scripts/control/geothermal-gui")
local config = require("lib/geothermal-config")
local operations=require("scripts/control/geothermal-operations")
local scheduler=require("lib/runtime-scheduler")
local visual=require("scripts/control/geothermal-visualization")
local options=require("scripts/control/runtime-options")
local fixture_config = require("__esir-qc-native-tests__.fixture-config")
local geology, wells, bloom = geothermal.geology, geothermal.wells, geothermal.bloom
local prefix = "ei-geothermal-"
local first_step = true
local viewer_profiler,viewer_samples
local original_tick=geothermal.tick
geothermal.tick=function(event)
    if not viewer_profiler then original_tick(event);return end
    local sample=helpers.create_profiler()
    original_tick(event)
    sample.stop();viewer_profiler.add(sample);viewer_samples=viewer_samples+1
end
local operations_tick=operations.tick
operations.tick=function(tick)
    local fixture=storage.ei and storage.ei.geothermal_multiplayer_qc
    if not fixture or not fixture.freeze_operations then operations_tick(tick) end
end

---@param name string
---@param passed boolean
---@param detail table|string|number|nil
local function check(name, passed, detail)
    local fixture = storage.ei.geothermal_multiplayer_qc
    fixture.checks[#fixture.checks + 1] = {name=name, passed=not not passed, detail=detail}
    if not passed then log("ESIR_GEOTHERMAL_MP_FAILURE "..helpers.table_to_json(fixture.checks[#fixture.checks])) end
    assert(passed, "Geothermal multiplayer fixture failed: " .. name)
end

---@param label string
---@param tick MapTick
local function report(label, tick)
    local fixture = storage.ei.geothermal_multiplayer_qc
    local state = geology.state()
    local bore = state.bores[fixture.rig.bore_id]
    local encasement = bloom.state().encasements[fixture.machine.unit_number]
    local value = {
        passed=true, run_id=fixture_config.run_id, input_hash=fixture_config.input_hash,
        engine=script.active_mods.base, label=label, tick=tick,
        connected=#game.connected_players, checks=fixture.checks,
        snapshot={depth=bore.depth, progress=fixture.rig.worker.crafting_progress,
            reserve=fixture.field.reserve, fluid=fixture.field.fluid,
            machine=fixture.machine.unit_number, quality=fixture.machine.quality.name,
            rescue_deadline=encasement and encasement.deadline,rescue_duration=encasement and encasement.rescue_duration,
            balance=fixture.field.balance,capacity=fixture.field.reserve_capacity,
            window_ratio=fixture.field.accounting_window and fixture.field.accounting_window.ratio,
            pending_price=fixture.producer.pending_service and fixture.producer.pending_service.maintenance,
            treatment_debt=fixture.producer.treatment_debt,service_debt=fixture.producer.service_debt,
            settings=fixture.settings_changes,rescue_render=fixture.rescue_render},
    }
    value.snapshot.group=fixture.group and operations.group(game.forces.player.index,fixture.group)
    value.snapshot.batch=fixture.batch and operations.state().batches[fixture.batch]
    value.snapshot.personal_hazards={}
    for _,index in ipairs(fixture.players or {}) do
        local view=state.visualization and state.visualization.players[index]
        value.snapshot.personal_hazards[#value.snapshot.personal_hazards+1]={player=index,
            enabled=view and view.layers.hazards or false,markers=view and view.threat_count or 0,objects=view and #view.objects or 0}
    end
    local text = helpers.table_to_json(value)
    local path = "geothermal-multiplayer/" .. label .. ".json"
    helpers.write_file(path, text, false, 0)
    for _,player in pairs(game.connected_players) do
        helpers.write_file(path, text, false, player.index)
    end
end

---@param root LuaGuiElement
---@param action string
---@return LuaGuiElement?
local function action_element(root, action)
    if root.tags.action == action then return root end
    for _,child in pairs(root.children) do
        local found = action_element(child, action)
        if found then return found end
    end
end

---@param tick MapTick
local function prepare(tick)
    local surface = game.planets.nauvis.surface
    surface.request_to_generate_chunks({544, 48}, 4)
    surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{
        area={{476, -32}, {620, 132}}, type={"tree", "simple-entity", "resource", "cliff"},
    }) do entity.destroy() end
    local tiles = {}
    for x=476,620 do
        for y=-32,132 do tiles[#tiles + 1] = {name="refined-concrete", position={x,y}} end
    end
    surface.set_tiles(tiles)
    local force = game.forces.player
    for _,row in ipairs(config.technologies) do
        force.technologies[prefix .. row.id].researched = true
    end
    local state = geology.state()
    local field = assert(geology.candidate(surface, 1, 0, true))
    field.id = "qc-multiplayer-field"
    field.position = {x=544, y=40}
    field.radius = 128
    field.last_tick, field.stress_tick = tick, tick
    field.wells = {}
    field.accessible, field.sustainable = 2, 24e6
    field.reserve_capacity, field.reserve = 24e6*1800, 24e6*1800
    field.fluid_capacity, field.fluid = 60000, 60000
    field.geological_limit, field.biological_seal, field.absolute_limit = 12500, 20800, 24000
    field.layers[2].depth = 2500
    state.fields[field.id] = field
    geology.knowledge(force.index).fields[field.id] = {surveyed=tick, confirmed=true}

    local function create_head(kind, position, depth, owner)
        local entity = assert(surface.create_entity{
            name=prefix .. kind, position=position, force=owner or force, raise_built=true,
        })
        local installation = assert(state.installations[entity.unit_number])
        local bore = assert(state.bores[installation.bore_id])
        local previous = state.fields[installation.field_id]
        if previous then previous.wells[installation.id] = nil end
        installation.field_id, bore.field_id = field.id, field.id
        bore.depth, bore.target, bore.casing = depth, depth, 1
        installation.commissioned = config.commissioning_ticks
        field.wells[installation.id] = true
        return installation
    end
    local rig = create_head("boring-rig", {512,0}, 100)
    rig.enabled = false
    rig.entity.get_inventory(defines.inventory.crafter_input).insert{name=prefix.."basic-casing",count=2}
    rig.entity.get_inventory(defines.inventory.crafter_input).insert{name=prefix.."cutting-head",count=2}
    rig.entity.set_fluid(1, {name="ei-drill-fluid", amount=1000})
    local producer = create_head("production-wellhead", {512,40}, 2500)
    local receiver = create_head("reinjection-wellhead", {576,40}, 2500)
    producer.route = "brine"
    -- A completed pair needs an actual return history. Commission naturally
    -- instead of seeding a completed producer with no possible initial return.
    producer.commissioned=0
    local other = game.create_force("geothermal-qc-secondary")
    local foreign = create_head("reinjection-wellhead", {600,40}, 2500, other)
    foreign.enabled = false
    local secondary_field = assert(geology.candidate(surface, 3, 0, true))
    state.fields[secondary_field.id] = secondary_field
    geology.knowledge(other.index).fields[secondary_field.id] = {surveyed=tick, confirmed=true}
    local machine = assert(surface.create_entity{
        name="assembling-machine-2", position={516,100}, force=force, quality="rare",
    })
    machine.set_recipe("iron-gear-wheel")
    machine.get_inventory(defines.inventory.crafter_input).insert{name="iron-plate",count=20}
    storage.ei.geothermal_multiplayer_qc = {
        phase="first-client", checks={}, surface=surface, field=field, rig=rig,
        producer=producer, receiver=receiver, foreign=foreign, machine=machine,
        foreign_index=other.index, secondary_field=secondary_field.id,
        original_disabled=machine.disabled_by_script, original_minable=machine.minable_flag,
        start=tick,
    }
    for name,enabled in pairs(fixture_config.expected_mods) do
        check("effective-mod-"..name, (script.active_mods[name]~=nil)==enabled)
    end
    local player = game.connected_players[1]
    player.teleport({522,8}, surface)
    gui.dashboard(player, tick)
    check("first-client-dashboard", state.viewers[player.index]~=nil)
    report("first-client", tick)
end

---@param fixture table
---@param tick MapTick
local function supply(fixture, tick)
    if tick % 60 ~= 0 then return end
    local hot = fixture.producer.entity.get_fluid(fixture.producer.output_index)
    if hot then
        local accepted = wells.write_fluid(fixture.receiver.entity, 1, prefix.."brine", hot.amount, 25)
        wells.take_fluid(fixture.producer.entity,fixture.producer.output_index, accepted)
    end
    for _,installation in ipairs{fixture.producer, fixture.receiver} do
        installation.pump.energy = installation.pump.electric_buffer_size
    end
end

---@param fixture table
---@param tick MapTick
local function both_clients(fixture, tick)
    local players = {game.connected_players[1], game.connected_players[2]}
    fixture.players = {players[1].index, players[2].index}
    for _,player in ipairs(players) do
        player.teleport({522,8}, fixture.surface)
        gui.open(player, fixture.rig, tick, true)
    end
    local state = geology.state()
    check("two-native-client-sessions", state.viewers[players[1].index]~=nil and state.viewers[players[2].index]~=nil)
    local first_root = players[1].gui.screen["ei-geothermal-console"]
    local second_root = players[2].gui.screen["ei-geothermal-console"]
    gui.on_action{element=action_element(second_root,"review"),player_index=players[2].index,tick=tick}
    local old_authorization = action_element(second_root, "arm")
    local target = action_element(first_root, "target")
    target.text = "200"
    gui.on_action{element=target, player_index=players[1].index, tick=tick}
    gui.on_action{element=action_element(first_root,"apply-target"),player_index=players[1].index,tick=tick}
    gui.on_action{element=old_authorization, player_index=players[2].index, tick=tick}
    local bore = state.bores[fixture.rig.bore_id]
    check("simultaneous-stale-client-cannot-arm-new-target", bore.target==200 and not bore.bypass)
    gui.close(players[1])
    check("closing-one-client-keeps-other-viewer", not state.viewers[players[1].index] and state.viewers[players[2].index]~=nil)
    gui.close(players[2])
    check("foreign-well-remains-unpaired", fixture.producer.pair~=fixture.foreign.id)
    local group=assert(operations.edit_group(players[1].force.index,nil,"Shared circulation",{[fixture.producer.id]=true,[fixture.receiver.id]=true}))
    fixture.group=group.id
    check("second-client-sees-shared-group",operations.group(players[2].force.index,group.id).members[fixture.producer.id])
    for _,player in ipairs(players) do gui.dashboard(player,tick);visual.open(player,tick) end
    local personal=state.visualization.players
    personal[players[1].index].layers.faults=false
    check("two-client-overlay-preferences-independent",personal[players[2].index].layers.faults==true)
    for _,player in ipairs(players) do
        player.gui.screen["ei-geothermal-overlay-options"].destroy();gui.close(player);player.opened=nil
    end
    players[2].force = game.forces[fixture.foreign_index]
    fixture.foreign_group=assert(operations.edit_group(players[2].force.index,nil,"Merged return",{[fixture.foreign.id]=true})).id
    game.merge_forces(players[2].force, players[1].force)
    fixture.phase = "force-merge"
end

---@param tick MapTick
local function step(tick)
    local fixture = storage.ei and storage.ei.geothermal_multiplayer_qc
    if first_step then
        first_step = false
        if fixture and fixture.phase=="saved" then fixture.phase="await-rejoin" end
    end
    if not fixture then
        if #game.connected_players==1 then prepare(tick) end
        return
    end
    supply(fixture, tick)
    if fixture.phase=="first-client" and #game.connected_players==2 then
        both_clients(fixture, tick)
    elseif fixture.phase=="force-merge" and not game.forces[fixture.foreign_index] then
        check("native-force-merge-knowledge", geology.knowledge(game.forces.player.index).fields[fixture.secondary_field]~=nil)
        check("native-force-merge-removes-source-surveys", not geology.state().surveys[fixture.foreign_index])
        check("both-clients-share-merged-force", game.get_player(fixture.players[1]).force==game.get_player(fixture.players[2]).force)
        check("force-merge-preserves-named-group",operations.group(game.forces.player.index,fixture.foreign_group).members[fixture.foreign.id])
        fixture.rig.enabled = true
        fixture.colony = assert(bloom.release(fixture.surface, {x=512,y=100}, game.forces.player, tick, 24e6))
        local root=bloom.state().members[next(fixture.colony.roots)].entity
        local dx,dy=root.position.x-fixture.machine.position.x,root.position.y-fixture.machine.position.y
        check("native-multiplayer-physical-contact",dx*dx+dy*dy<=16)
        bloom.contact(fixture.machine, fixture.colony, tick)
        fixture.contact_tick = tick
        for _,index in ipairs(fixture.players) do gui.dashboard(game.get_player(index),tick) end
        viewer_profiler=helpers.create_profiler(true);viewer_samples=0
        fixture.phase = "contact"
    elseif fixture.phase=="contact" then
        if viewer_profiler and viewer_samples==600 then
            local state=geology.state()
            for _,index in ipairs(fixture.players) do
                check("concurrent-dashboard-viewer-"..index,game.get_player(index).connected and state.viewers[index]~=nil)
            end
            local operations_state=operations.state()
            local first,second=fixture.players[1],fixture.players[2]
            local key=operations_state.viewer_summary[first]
            local summary=key and operations_state.summaries[key]
            check("concurrent-dashboard-shares-completed-sample",key==operations_state.viewer_summary[second]
                and summary and summary.value and summary.value.count>0 and summary.watchers[first] and summary.watchers[second])
            log({"","ESIR_GEOTHERMAL_PROFILE two-client-dashboards ticks=",viewer_samples," total=",viewer_profiler})
            viewer_profiler.divide(viewer_samples)
            log({"","ESIR_GEOTHERMAL_PROFILE two-client-dashboards mean=",viewer_profiler})
            viewer_profiler=nil
            gui.close(game.get_player(fixture.players[1]))
            check("concurrent-dashboard-close-keeps-other-session",state.viewers[fixture.players[2]]~=nil)
            check("concurrent-dashboard-keeps-other-sample-lease",operations_state.summaries[key]
                and not summary.watchers[first] and summary.watchers[second])
            gui.close(game.get_player(fixture.players[2]))
            check("concurrent-dashboard-last-close-retires-sample",not operations_state.summaries[key]
                and not operations_state.viewer_summary[first] and not operations_state.viewer_summary[second])
            fixture.viewer_samples=viewer_samples
            local pending=fixture.producer.pending_service
            check("multiplayer-setting-during-admitted-production",pending and pending.energy>0 and pending.maintenance==1)
            fixture.settings_changes={
                [prefix.."yield-multiplier"]=2,[prefix.."reserve-multiplier"]=0.5,
                [prefix.."stress-multiplier"]=0.25,[prefix.."maintenance-multiplier"]=2,
                [prefix.."bloom-growth-multiplier"]=0.25,[prefix.."rescue-seconds"]=600}
            local before=fixture.field.reserve
            local window=fixture.field.accounting_window
            local admitted=fixture.field.window_energy
            fixture.old_charge=pending;fixture.old_charge_debt=fixture.producer.treatment_debt
            assert(options.apply(options.snapshot().values,fixture.settings_changes,tick))
            check("multiplayer-setting-preserves-current-custody",fixture.field.reserve==before and pending.maintenance==1
                and fixture.producer.pending_service==pending and fixture.field.accounting_window==window and fixture.field.window_energy==admitted)
            fixture.policy_change_tick=tick
        end
        if fixture.old_charge and fixture.producer.pending_service~=fixture.old_charge then
            local pending=fixture.old_charge
            local intensity=config.upkeep(pending.window.ratio)*pending.multiplier*config.planets[fixture.field.planet].treatment*pending.maintenance
            local expected=fixture.old_charge_debt+pending.energy/60e6*intensity
            check("multiplayer-old-charge-settled-once-at-old-price",pending.window.closed and math.abs(fixture.producer.treatment_debt-expected)<0.000001,
                {expected=expected,actual=fixture.producer.treatment_debt})
            fixture.old_charge=nil
        end
        if fixture.policy_change_tick and not fixture.policy_checked and tick>=fixture.policy_change_tick+120 then
            check("multiplayer-next-owner-adopts-settings",fixture.field.balance.yield==2 and fixture.field.balance.reserve==0.5
                and fixture.field.balance.stress==0.25 and fixture.field.balance.maintenance==2)
            check("multiplayer-new-charge-captures-new-price",fixture.producer.pending_service and fixture.producer.pending_service.maintenance==2)
            fixture.policy_checked=true
        end
        local encasement = bloom.state().encasements[fixture.machine.unit_number]
        if encasement and encasement.cocoon and encasement.cocoon.valid then
            check("native-thirty-second-contact", tick-fixture.contact_tick>=1800)
            check("two-client-dashboard-profile-complete",fixture.viewer_samples==600)
            check("encased-machine-preserves-native-state", fixture.machine.quality.name=="rare"
                and fixture.machine.get_recipe().name=="iron-gear-wheel"
                and fixture.machine.get_inventory(defines.inventory.crafter_input).get_item_count("iron-plate")==20)
            fixture.rig.enabled = false
            fixture.rig.worker.disabled_by_script = true
            fixture.saved_progress = fixture.rig.worker.crafting_progress
            fixture.saved_deadline = encasement.deadline
            check("multiplayer-new-cocoon-captures-setting",fixture.policy_checked and encasement.rescue_duration==36000)
            fixture.saved_balance=table.deepcopy(fixture.field.balance)
            fixture.saved_depth = geology.state().bores[fixture.rig.bore_id].depth
            check("checkpoint-has-in-flight-drilling", fixture.saved_progress>0 and fixture.saved_depth==100)
            local player=game.get_player(fixture.players[1])
            local queue=operations.state().queue
            check("checkpoint-queue-starts-empty",scheduler.queue_length(queue)==0)
            check("checkpoint-command-order",fixture.producer.id<fixture.receiver.id
                and fixture.producer.enabled and fixture.receiver.enabled)
            fixture.freeze_operations=true
            -- Fill 31 FIFO slots with legitimate extraction intents. One normal
            -- bounded tick then completes only the first target of the stop.
            for _=1,31 do
                assert(operations.submit(player,{fixture.producer.id},"request",fixture.producer.request,tick))
            end
            local batch=assert(operations.submit(player,{fixture.producer.id,fixture.receiver.id},"stop",nil,tick))
            fixture.batch=batch.id
            operations_tick(tick)
            check("checkpoint-partially-completed-stop",batch.total==2 and batch.completed==1 and batch.applied==1
                and batch.results.applied==1 and scheduler.queue_length(queue)==1
                and not fixture.producer.enabled and fixture.receiver.enabled)
            -- Restart the completed target without changing its running revision:
            -- replay after load must be observable, rather than an idempotent stop.
            check("checkpoint-replay-witness",operations.command(fixture.producer,"start")=="applied")
            fixture.phase = "saved"
            report("checkpoint", tick)
            game.server_save("geothermal-mp-checkpoint")
        end
    elseif fixture.phase=="await-rejoin" and #game.connected_players==2 then
        local encasement = bloom.state().encasements[fixture.machine.unit_number]
        check("reload-retains-native-worker-progress", fixture.rig.worker.crafting_progress==fixture.saved_progress)
        check("reload-retains-rescue-deadline", encasement and encasement.deadline==fixture.saved_deadline and encasement.rescue_duration==36000)
        for id,value in pairs(fixture.settings_changes) do check("late-join-native-setting-"..id,settings.global[id].value==value) end
        for key,value in pairs(fixture.saved_balance) do check("late-join-applied-policy-"..key,fixture.field.balance[key]==value) end
        check("reload-retains-mining-lock", not fixture.machine.minable_flag)
        local batch=operations.state().batches[fixture.batch]
        check("reload-retains-group-and-command-snapshot",operations.group(game.forces.player.index,fixture.group).members[fixture.receiver.id]
            and batch.total==2 and batch.completed==1 and batch.applied==1 and batch.results.applied==1
            and scheduler.queue_length(operations.state().queue)==1 and fixture.producer.enabled and fixture.receiver.enabled)
        for ordinal,index in ipairs(fixture.players) do
            local player=game.get_player(index)
            gui.close(player);player.opened=nil;player.selected=nil
            player.teleport({fixture.machine.position.x+(ordinal==1 and -8 or 8),fixture.machine.position.y+6},fixture.surface)
            visual.on_context{player_index=index,tick=tick}
            local view=geology.state().visualization.players[index]
            view.pinned=nil;view.held=nil;view.layers.hazards=ordinal==1
            visual.on_context{player_index=index,tick=tick}
        end
        fixture.phase="rescue-views";fixture.view_tick=tick
    elseif fixture.phase=="rescue-views" and tick>=fixture.view_tick+61 then
        local first=geology.state().visualization.players[fixture.players[1]]
        local second=geology.state().visualization.players[fixture.players[2]]
        check("two-client-personal-hazards-visible",first.layers.hazards and first.threat_count>0 and #first.objects>0 and #first.objects<=512)
        check("two-client-personal-hazards-off-independent",not second.layers.hazards and #second.objects==0)
        local encasement=assert(bloom.state().encasements[fixture.machine.unit_number])
        local player=game.get_player(fixture.players[1])
        local private,rescue=true,false
        local readings={}
        local remaining=math.ceil((encasement.deadline-tick)/60)
        for _,object in ipairs(first.objects) do
            local allowed=object.valid and object.players
            private=private and allowed and #allowed==1
                and (allowed[1]==player or allowed[1]==player.index or allowed[1]==player.name)
            if object.valid and object.type=="text" then
                local target,text=object.target,object.text
                local position=target.position
                readings[#readings+1]={target_type=target.type,position=position,text=text,
                    seconds_type=type(text)=="table" and type(text[2]),stage_type=type(text)=="table" and type(text[3])}
                if position and type(text)=="table" and text[1]=="ei-geothermal-ui.hazard-short-rescue"
                    and math.abs(position.x-fixture.machine.position.x)<0.01
                    and math.abs(position.y-(fixture.machine.position.y-2))<0.01 then
                    -- LocalisedString arguments can read back as strings. Keep
                    -- the exact native target/key and verify their numeric value.
                    local seconds,stage=tonumber(text[2]),tonumber(text[3])
                    rescue=seconds and math.abs(seconds-remaining)<=1 and stage==bloom.rescue_stage(encasement,tick)
                end
            end
        end
        fixture.rescue_render={expected_seconds=remaining,expected_stage=bloom.rescue_stage(encasement,tick),
            machine_position=fixture.machine.position,readings=readings}
        check("two-client-native-rendering-is-private",private)
        check("two-client-saved-machine-countdown-visible",rescue,fixture.rescue_render)
        fixture.freeze_operations=false
        for id in pairs(fixture.colony.roots) do
            local member = bloom.state().members[id]
            if member and member.entity.valid then member.entity.die(game.forces.player) end
        end
        encasement.cocoon.die(game.forces.player)
        check("two-client-rescue-restores-owned-flags", fixture.machine.valid
            and fixture.machine.disabled_by_script==fixture.original_disabled
            and fixture.machine.minable_flag==fixture.original_minable)
        fixture.rig.enabled = true
        fixture.phase = "resumed"
        report("rejoined", tick)
    elseif fixture.phase=="resumed" and geology.state().bores[fixture.rig.bore_id].depth==200 then
        local inventory = fixture.rig.entity.get_inventory(defines.inventory.crafter_input)
        check("reload-completes-original-drilling-once", inventory.get_item_count(prefix.."basic-casing")==1
            and inventory.get_item_count(prefix.."cutting-head")==1)
        check("shared-reservoir-ledgers-remain-bounded", fixture.field.reserve>=0
            and fixture.field.reserve<=fixture.field.reserve_capacity and fixture.field.fluid>=0)
        check("ordinary-production-stays-inside-envelope", fixture.field.stress<40)
        local view=geology.state().visualization.players[fixture.players[1]]
        check("two-client-rescue-clears-owned-presentation",view.threat_count==0 and #view.objects==0)
        local batch=operations.state().batches[fixture.batch]
        check("reloaded-group-command-applied-once",batch.total==2 and batch.completed==2 and batch.applied==2
            and batch.results.applied==2 and fixture.producer.enabled and not fixture.receiver.enabled)
        fixture.phase = "complete"
        report("complete", tick)
    end
end

remote.add_interface("esir-geothermal-multiplayer", {step=step})
