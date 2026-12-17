-- Save-backed owner fixture with a real connected player and open native window.
local geothermal=require("scripts/control/geothermal")
local config=require("lib/geothermal-config")
local geology=geothermal.geology
local wells=geothermal.wells
local scheduler=require("lib/runtime-scheduler")
local balance=require("scripts/control/geothermal-balance")
local gui=require("scripts/control/geothermal-gui")
local model={}
local prefix="ei-geothermal-"
local resumed
local function find(root,action)
    if root.tags.action==action then return root end
    for _,child in ipairs(root.children) do local result=find(child,action);if result then return result end end
end
local function native(player,record,tick)
    gui.open(player,record,tick,true)
    gui.on_action{element=assert(find(player.gui.screen["ei-geothermal-console"],"native")),player_index=player.index,tick=tick}
end

function model.checkpoint(tick,check)
    local player=game.connected_players[1];if not player then return false end
    local f=storage.esir_native_geothermal
    if not f then
        local s=geology.state();local surface=game.planets.nauvis.surface
        surface.request_to_generate_chunks({768,0},2);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{730,-32},{820,32}},type={"tree","simple-entity","resource"}}) do entity.destroy() end
        local tiles={};for x=730,820 do for y=-32,32 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end;surface.set_tiles(tiles)
        f={start=tick};storage.esir_native_geothermal=f
        local field=assert(geology.candidate(surface,1,0,true));field.id="qc-persistent";field.position={x=768,y=0};field.last_tick=tick
        s.fields[field.id]=field;f.field=field
        local function create(kind,position,quality)
            local entity=assert(surface.create_entity{name=prefix..kind,position=position,force="player",quality=quality or "normal",raise_built=true})
            local record=assert(s.installations[entity.unit_number]);local bore=s.bores[record.bore_id]
            if s.fields[record.field_id] then s.fields[record.field_id].wells[record.id]=nil end
            record.field_id=field.id;bore.field_id=field.id;field.wells[record.id]=true
            return record,bore
        end
        f.rig,f.bore=create("boring-rig",{752,0},prototypes.quality.rare and "rare" or "normal")
        f.bore.depth=100;f.bore.target=200;f.bore.casing=1;f.bore.casing_sections[1]=1;f.bore.bypass=true
        local input=f.rig.entity.get_inventory(defines.inventory.crafter_input)
        input.insert{name=prefix.."basic-casing",count=2};input.insert{name=prefix.."cutting-head",count=2}
        f.rig.entity.set_fluid(1,{name="ei-drill-fluid",amount=1000})
        f.well,f.well_bore=create("production-wellhead",{768,0})
        f.well.enabled=false;f.well.route="brine";f.well_bore.depth=2500;f.well_bore.casing=2;f.well.condition=63
        f.well.treatment_debt=9.5;f.well.service_debt=0.125
        f.well.entity.set_fluid(f.well.output_index,{name=prefix.."hot-brine",amount=33.5,temperature=200})
        f.legacy=create("production-wellhead",{800,-16});f.legacy.enabled=false
        local cap=f.legacy.entity.get_fluid_capacity(f.legacy.output_index)
        f.legacy.entity.set_fluid(f.legacy.output_index,{name=prefix.."hot-brine",amount=cap-0.5,temperature=200})
        f.legacy.entity.set_fluid(2,{name=prefix.."hot-brine",amount=3,temperature=300});f.legacy.fluid_port_version=nil
        check("checkpoint-partial-migration",not wells.prepare_fluid_ports(f.legacy) and f.legacy.entity.get_fluid(2).amount==2.5)
        scheduler.deadline_remove(s.queue,f.legacy.id)
        f.mined,f.mined_bore=create("production-wellhead",{784,-16});f.mined.enabled=false
        scheduler.deadline_remove(s.queue,f.mined.id)
        f.receiver=create("reinjection-wellhead",{816,0});f.receiver.enabled=false
        check("checkpoint-native-pair",wells.find_pair(f.well)==f.receiver)
        f.head,f.head_bore=create("heat-export-head",{784,24});f.head.enabled=false;f.head_bore.depth=12000
        f.head_bore.casing=3;f.head_bore.deep_completion=true;f.head.entity.temperature=333.25
        for _,record in ipairs{f.well,f.receiver,f.head} do scheduler.deadline_remove(s.queue,record.id) end
        geology.knowledge(game.forces.player.index).fields[field.id]={surveyed=tick,confirmed=true}
        return false
    end
    if tick-f.start<120 then return false end
    local s=geology.state()
    f.rig.enabled=false;wells.step(f.rig,tick);scheduler.deadline_remove(s.queue,f.rig.id)
    check("checkpoint-native-drill-partially-complete",f.rig.operation and f.rig.worker.crafting_progress>0 and f.rig.worker.crafting_progress<1 and f.bore.depth==100)
    f.field.reserve=123456789;f.field.fluid=2345;f.field.minerals={iron=17,copper=23,sulfur=31,gold=5};f.field.damage=2
    f.field.balance=balance.current();balance.recalculate(f.field)
    f.field.last_tick=tick;f.field.stress_tick=tick
    f.field.accounting_window={closed=false,ratio=1,policy=f.field.balance,sustainable=f.field.sustainable,seconds=1}
    -- Explicit prepared charges exercise save custody; the candidate suite
    -- separately captures prices from actual admitted production.
    f.well.pending_service={energy=60e6,seconds=1,multiplier=1,maintenance=1,window=f.field.accounting_window}
    f.mined.pending_service={energy=30e6,seconds=1,multiplier=1,maintenance=1,window=f.field.accounting_window}
    f.mined_position=f.mined.entity.position;f.mined.entity.destroy{raise_destroy=true}
    check("checkpoint-mined-bore-keeps-unpriced-charge",f.mined_bore.pending_service.window==f.field.accounting_window)
    f.well.pump.energy=123456
    f.receiver.pump.destroy{raise_destroy=false}
    f.receiver.pump=assert(f.receiver.entity.surface.create_entity{name=config.legacy_pump_helper,
        position=f.receiver.entity.position,force=f.receiver.entity.force,quality=f.receiver.entity.quality})
    f.receiver.pump.energy=654321
    f.saved_power={owner_id=f.well.pump.unit_number,legacy=f.receiver.pump}
    f.snapshot={tick=tick,version=s.version,field_id=f.field.id,reserve=f.field.reserve,fluid=f.field.fluid,
        bore_id=f.bore.id,rig_id=f.rig.id,worker_id=f.rig.worker.unit_number,progress=f.rig.worker.crafting_progress,
        worker_energy=f.rig.worker.energy,quality=f.rig.entity.quality.name,body_fluid=f.rig.entity.get_fluid(1),worker_fluid=f.rig.worker.get_fluid(1),
        well_fluid=f.well.entity.get_fluid(f.well.output_index),heat=f.head.entity.temperature,queue_count=scheduler.deadline_count(s.queue),
        old_rate=f.field.sustainable,old_capacity=f.field.reserve_capacity,old_policy=table.deepcopy(f.field.balance)}
    for name,value in pairs{["yield-multiplier"]=2,["reserve-multiplier"]=0.25,["stress-multiplier"]=4,["maintenance-multiplier"]=10} do
        settings.global[prefix..name]={value=value}
    end
    check("checkpoint-settings-do-not-reprice-owner",f.field.balance.yield==1 and f.well.pending_service.maintenance==1)
    check("checkpoint-shared-accounting-reference",f.well.pending_service.window==f.field.accounting_window)
    check("checkpoint-no-unearned-completion",f.bore.depth==100 and f.rig.operation.depth==200)
    gui.dashboard(player,tick)
    if s.ui[player.index].launcher~=false then
        gui.on_action{element=find(player.gui.screen["ei-geothermal-dashboard"],"toggle-launcher"),player_index=player.index,tick=tick}
    end
    check("checkpoint-personal-launcher-hidden",s.ui[player.index].launcher==false)
    player.teleport(f.head.entity.position,f.head.entity.surface)
    native(player,f.head,tick);f.gui_player=player.index
    check("checkpoint-native-window-open",player.opened==f.head.entity and s.viewers[player.index].mode=="native"
        and player.gui.relative["ei-geothermal-console"]~=nil)
    return true
end

function model.restore(tick,check)
    local f=assert(storage.esir_native_geothermal,"Missing geothermal checkpoint");local s=geology.state();local saved=f.snapshot
    if not resumed then
        resumed=tick
        local player=assert(game.get_player(f.gui_player),"Saved native-window player missing")
        local top=player.gui.top;local frame=top.mod_gui_top_frame
        local buttons=top.mod_gui_button_flow or (frame and frame.mod_gui_inner_frame)
        check("saved-personal-launcher-remains-hidden",s.ui[player.index].launcher==false
            and (not buttons or not buttons["ei-geothermal-button"]))
        check("saved-native-window-real-player",player.connected)
        local survived=player.opened==f.head.entity
        check("saved-native-window-before-reconciliation",player.connected,{native_retained=survived,
            viewer_mode=s.viewers[player.index] and s.viewers[player.index].mode or "closed",
            return_strip=player.gui.relative["ei-geothermal-console"]~=nil})
        gui.tick(tick+60)
        if survived then
            check("saved-native-window-return-usable",player.gui.relative["ei-geothermal-console"]~=nil and s.viewers[player.index].mode=="native")
            gui.on_action{element=find(player.gui.relative["ei-geothermal-console"],"return-console"),player_index=player.index,tick=tick}
            check("saved-native-window-back",player.opened==player.gui.screen["ei-geothermal-console"])
        else
            check("saved-native-window-cleanly-closed",not s.viewers[player.index] and not player.gui.relative["ei-geothermal-console"]
                and not player.gui.relative["ei-geothermal-console-recipe"] and not player.gui.screen["ei-geothermal-console"])
        end
        native(player,f.head,tick);gui.on_toggle{player_index=player.index,tick=tick}
        check("saved-native-window-shortcut",s.viewers[player.index] and s.viewers[player.index].installation==f.head.id and s.viewers[player.index].mode~="native")
        native(player,f.head,tick);player.opened=nil
        player.opened=f.head.entity
        check("saved-native-window-reopens",s.viewers[player.index] and s.viewers[player.index].installation==f.head.id and s.viewers[player.index].mode~="native")
        gui.close(player);player.opened=nil
        check("saved-schema-version-retained",s.version==saved.version)
        check("saved-field-identity",s.fields[saved.field_id]==f.field)
        check("saved-field-no-refill",f.field.reserve==saved.reserve and f.field.fluid==saved.fluid and f.field.damage==2)
        check("saved-finite-mineral-ledger",f.field.minerals.iron==17 and f.field.minerals.copper==23 and f.field.minerals.sulfur==31 and f.field.minerals.gold==5)
        check("saved-bore-identity-and-casing",s.bores[saved.bore_id]==f.bore and f.bore.depth==100 and f.bore.casing_sections[1]==1)
        check("saved-native-rig-worker-identity",f.rig.entity.unit_number==saved.rig_id and f.rig.worker.unit_number==saved.worker_id)
        check("saved-same-bore-authorization",f.bore.bypass and f.bore.target==200)
        check("saved-quality",f.rig.entity.quality.name==saved.quality)
        check("saved-native-craft-progress",f.rig.worker.crafting_progress==saved.progress and f.rig.worker.energy==saved.worker_energy)
        local function same_fluid(actual,expected)
            return not actual and not expected or actual and expected and actual.name==expected.name and math.abs(actual.amount-expected.amount)<0.00001 and math.abs(actual.temperature-expected.temperature)<0.00001
        end
        check("saved-local-drill-fluid",same_fluid(f.rig.entity.get_fluid(1),saved.body_fluid) and same_fluid(f.rig.worker.get_fluid(1),saved.worker_fluid))
        check("saved-local-hot-fluid",same_fluid(f.well.entity.get_fluid(f.well.output_index),saved.well_fluid))
        check("saved-partial-migration-keeps-stock",f.legacy.entity.get_fluid(2).amount==2.5 and not wells.prepare_fluid_ports(f.legacy))
        f.legacy.entity.clear_fluid(f.legacy.output_index)
        check("saved-partial-migration-resumes-once",wells.prepare_fluid_ports(f.legacy) and not f.legacy.entity.get_fluid(2)
            and f.legacy.entity.get_fluid(f.legacy.output_index).amount==2.5 and wells.prepare_fluid_ports(f.legacy))
        check("saved-native-heat-buffer",math.abs(f.head.entity.temperature-saved.heat)<0.00001)
        check("saved-pump-buffer",f.well.pump.energy==123456)
        check("saved-owner-helper-not-recreated",f.well.pump.unit_number==f.saved_power.owner_id)
        check("saved-legacy-helper-custody",f.receiver.pump==f.saved_power.legacy and f.receiver.pump.energy==654321)
        local enabled=settings.global["ei-geothermal-enabled"].value
        settings.global["ei-geothermal-enabled"]={value=false}
        wells.step(f.well,tick)
        settings.global["ei-geothermal-enabled"]={value=enabled}
        check("saved-paired-power-migration",not f.saved_power.legacy.valid
            and f.receiver.pump.name==config.pump_helpers["reinjection-wellhead"] and f.receiver.pump.energy==654321
            and f.well.pump.unit_number==f.saved_power.owner_id and f.well.pump.energy==123456)
        check("saved-well-pair",f.well.pair==f.receiver.id and f.receiver.pair==f.well.id)
        check("saved-service-and-condition",f.well.condition==63 and f.well.treatment_debt==9.5 and f.well.service_debt==0.125)
        check("saved-shared-service-window",f.well.pending_service.window==f.field.accounting_window and f.well.pending_service.energy==60e6 and not f.field.accounting_window.closed)
        check("saved-captured-policy-and-price",f.field.accounting_window.policy==f.field.balance and f.field.balance.yield==1
            and f.well.pending_service.maintenance==1 and settings.global[prefix.."maintenance-multiplier"].value==10)
        check("saved-mined-charge-window-and-price",f.mined_bore.pending_service.window==f.field.accounting_window and f.mined_bore.pending_service.maintenance==1)
        local body=assert(f.well.entity.surface.create_entity{name=prefix.."production-wellhead",position=f.mined_position,force="player",raise_built=true})
        f.rebuilt=assert(s.installations[body.unit_number]);f.rebuilt.enabled=false;scheduler.deadline_remove(s.queue,f.rebuilt.id)
        check("saved-rebuilt-bore-inherits-charge",f.rebuilt.bore_id==f.mined_bore.id and f.rebuilt.pending_service.window==f.field.accounting_window)
        check("saved-confirmed-knowledge",geology.knowledge(game.forces.player.index).fields[f.field.id].confirmed)
        check("saved-deep-completion",f.head_bore.deep_completion and f.head_bore.depth==12000 and f.head_bore.casing==3)
        f.rig.enabled=true;wells.step(f.rig,tick)
    elseif (tick-resumed)%60==0 then
        if not f.policy_checked then
            local expected=math.min(saved.old_capacity,saved.reserve+saved.old_rate*(tick-saved.tick)/60)
            wells.step(f.well,tick);wells.step(f.rebuilt,tick)
            expected=math.min(expected,f.field.reserve_capacity)
            check("saved-old-recovery-before-new-capacity",math.abs(f.field.reserve-expected)<1 and f.field.balance.yield==2
                and f.field.balance.reserve==0.25 and f.field.balance.stress==4 and f.field.balance.maintenance==10)
            check("saved-charge-uses-earned-price",math.abs(f.well.treatment_debt-10.5)<0.00001 and not f.well.pending_service)
            check("saved-mined-charge-settles-once",math.abs(f.rebuilt.treatment_debt-0.5)<0.00001 and not f.rebuilt.pending_service)
            local debt=f.well.treatment_debt;local rebuilt_debt=f.rebuilt.treatment_debt
            wells.step(f.well,tick);wells.step(f.rebuilt,tick)
            check("saved-repeat-visit-no-double-charge",f.well.treatment_debt==debt and f.rebuilt.treatment_debt==rebuilt_debt)
            f.policy_checked=true
        end
        wells.step(f.rig,tick)
        if f.bore.depth==200 then
            local input=f.rig.entity.get_inventory(defines.inventory.crafter_input)
            check("saved-native-operation-resumes-once",not f.rig.operation and f.rig.state=="target-reached")
            check("saved-operation-no-second-material-charge",input.get_item_count(prefix.."basic-casing")==1 and input.get_item_count(prefix.."cutting-head")==1)
            check("saved-target-completion-clears-authorization",not f.bore.bypass)
            return true
        end
    end
    return false
end
return model
