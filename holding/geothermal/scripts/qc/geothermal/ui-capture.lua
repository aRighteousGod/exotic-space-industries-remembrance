-- Private graphical fixture: real shipping GUI, authored explanatory states.
-- No screenshot is treated as physical input or live power/conservation evidence.
local spec=require("__esir-qc-native-tests__.fixture-config")
local geothermal=require("scripts/control/geothermal")
local gui=require("scripts/control/geothermal-gui")
local config=require("lib/geothermal-config")
local scheduler=require("lib/runtime-scheduler")
local mod_gui=require("__core__/lualib/mod-gui")
local rebuild_monitor=require("scripts/control/rebuild-monitor")
local operations=not spec.parameters.baseline and require("scripts/control/geothermal-operations")
local visual=not spec.parameters.baseline and require("scripts/control/geothermal-visualization")
local abc=(spec.parameters.abc or spec.parameters.hazard_overview) and require("scripts/control/qc-geothermal-ui-hazards")
local world=spec.parameters.world and require("scripts/control/qc-geothermal-ui-world")
local prefix="ei-geothermal-"
local function custody(entity)
    local fluids={};for index=1,entity.fluids_count do fluids[index]=entity.get_fluid(index) or false end
    return helpers.table_to_json{input=entity.get_inventory(defines.inventory.crafter_input).get_contents(),
        output=entity.get_inventory(defines.inventory.crafter_output).get_contents(),fluids=fluids,
        recipe=entity.get_recipe().name,quality=entity.quality.name,disabled=entity.disabled_by_script,
        operable=entity.operable,minable=entity.minable_flag,progress=entity.crafting_progress}
end
local previous_translation=script.get_event_handler(defines.events.on_string_translated)
script.on_event(defines.events.on_string_translated,function(event)
    if previous_translation then previous_translation(event) end
    local f=storage.ei and storage.ei.geothermal_ui_capture
    if f and f.pending and f.pending[event.id] then
        local label=f.pending[event.id]
        -- These three brief labels contain no questions. A resolved locale key
        -- can still contain text lost to an earlier encoding conversion.
        local literal_ok=not label:find("literal-label:",1,true) or (event.translated and not event.result:find("?",1,true))
        f.checks[#f.checks+1]={name="translation-"..label,passed=event.translated and not event.result:find("Unknown key",1,true)
            and not event.result:find("__%d+__") and literal_ok,result=event.result}
        f.pending[event.id]=nil
    end
end)
local function translations(player,element,f)
    if not element.visible then return end
    local function localised(value) return type(value)=="table" and #value>0 and not (#value==1 and value[1]=="") end
    if element.type=="label" or element.type=="button" or element.type=="checkbox" or element.type=="frame" then
        local caption=element.caption
        if localised(caption) then f.pending[player.request_translation(caption)]=f.scenes[f.index].."-caption" end
    end
    local tooltip=element.tooltip
    if localised(tooltip) then f.pending[player.request_translation(tooltip)]=f.scenes[f.index].."-tooltip" end
    if element.type=="drop-down" then for _,item in ipairs(element.items) do
        if localised(item) then f.pending[player.request_translation(item)]=f.scenes[f.index].."-choice-"..helpers.table_to_json(item) end
    end end
    for _,child in ipairs(element.children) do translations(player,child,f) end
end
local function find(root,action)
    if root.tags.action==action then return root end
    for _,child in ipairs(root.children) do local found=find(child,action);if found then return found end end
end
local function click(player,action,tick)
    local root=player.gui.screen["ei-geothermal-console"] or player.gui.screen["ei-geothermal-dashboard"] or player.gui.relative["ei-geothermal-console"]
    gui.on_action{element=assert(find(root,action),action),player_index=player.index,tick=tick}
end
local function prepare(player,tick)
    -- Visit and close the dependency's welcome through its public interface.
    -- This records a visited page without modifying another mod's settings.
    remote.call("informatron","informatron_open_to_page",{player_index=player.index,interface="informatron",page_name="informatron"})
    local welcome=player.opened;player.opened=nil
    if welcome and welcome.valid then welcome.destroy() end
    local surface=game.planets.nauvis.surface;local state=geothermal.geology.state()
    surface.request_to_generate_chunks({576,96},4);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{area={{400,-64},{752,256}}}) do if entity.type~="character" then entity.destroy{raise_destroy=true} end end
    local tiles={};for x=448,704 do for y=-32,224 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end;surface.set_tiles(tiles)
    surface.freeze_daytime=true;surface.daytime=0
    player.set_controller{type=defines.controllers.god};player.teleport({576,96},surface);player.force.chart(surface,{{400,-64},{752,256}})
    local f={tick=tick,index=1,phase="open",frames={},checks={},records={},next_tick=tick+60}
    local field=assert(geothermal.geology.candidate(surface,1,0,true));field.position={x=576,y=96};field.radius=128
    field.accessible=2;field.sustainable=24e6;field.reserve_capacity=24e6*1800;field.reserve=field.reserve_capacity*0.68
    field.last_tick=tick;field.stress=42;field.trend=0.05;field.causes={circulation=0.05};field.last_extraction=18e6
    field.geological_limit=2600;field.absolute_limit=28000;field.biological_seal=22000
    state.fields[field.id]=field;state.cells[field.id]=field.id
    geothermal.geology.knowledge(player.force.index).fields[field.id]={confirmed=true,surveyed=tick}
    f.field=field
    local function create(name,x,y)
        local entity=assert(surface.create_entity{name=prefix..name,position={x,y},force=player.force,raise_built=true})
        entity.destructible=false
        local record=assert(state.installations[entity.unit_number]);scheduler.deadline_remove(state.queue,record.id)
        if record.bore_id then
            local bore=state.bores[record.bore_id];local prior=state.fields[record.field_id]
            if prior then prior.wells[record.id]=nil end
            record.field_id=field.id;bore.field_id=field.id;bore.depth=2500;bore.target=2500;bore.casing=2;field.wells[record.id]=true
        end
        if operations then operations.register(entity) end
        return record
    end
    f.survey=create("survey-station",552,84);f.survey.state="ready-to-survey"
    f.rig=create("boring-rig",564,84);f.rig.state="missing-drill-materials";state.bores[f.rig.bore_id].target=3000
    f.producer=create("production-wellhead",552,108);f.producer.state="operating";f.producer.output=18e6;f.producer.condition=86;f.producer.route="brine";f.producer.commissioned=config.commissioning_ticks
    f.receiver=create("reinjection-wellhead",600,108);f.receiver.state="reinjection";f.producer.pair=f.receiver.id;f.receiver.pair=f.producer.id;f.producer.spacing=48
    f.skid=create("service-skid",556,96);f.skid.state="servicing"
    f.vessel=create("cultivation-vessel",568,108);f.vessel.state="contained"
    for _,row in ipairs(config.technologies) do player.force.technologies[prefix..row.id].researched=true end
    if operations then
        local group=operations.edit_group(player.force.index,nil,"North circulation",{[f.producer.id]=true,[f.receiver.id]=true})
        f.group=group.id
    end
    f.scenes=spec.parameters.baseline and {"survey","rig","well","reservoirs"} or {
        "survey","rig","well","service","automation","review","center","reservoirs","batch","overlays","planning",
        "depth-review","cultivation-review","locked","relative","circuit","rescue","containment","colony","dense","groups","placement-detail"}
    if spec.parameters.handoff then
        f.heat=create("heat-export-head",580,120);f.barrier=create("sterile-barrier",588,120)
        f.scenes={"rig","native-rig","native-return","native-reopen","native-well","native-heat","native-barrier","native-cultivation"}
    end
    if abc then f.scenes=abc.prepare(f,player,tick,create) end
    if spec.parameters.hazard_overview then f.scenes={"hazard-overview"} end
    if world then f.scenes=world.prepare(f,player,tick) end
    if spec.parameters.launcher then f.scenes={"launcher","launcher-center","launcher-hidden"} end
    return f
end
local function step(tick)
    local player=game.players[1];if not player then return end
    local f=storage.ei.geothermal_ui_capture
    if not f then f=prepare(player,tick);storage.ei.geothermal_ui_capture=f;return end
    if f.complete or tick<f.next_tick then return end
    if spec.parameters.interactive then remote.call("esir-geothermal-ui-input","step",tick);return end
    if f.after_scene then abc.after(f,player,f.after_scene,tick);f.after_scene=nil end
    local name=f.scenes[f.index]
    if not name then
        local passed=true;for _,check in ipairs(f.checks) do passed=passed and check.passed end
        helpers.write_file("geothermal-ui.json",helpers.table_to_json{passed=spec.parameters.baseline or passed,translation_passed=passed,run_id=spec.run_id,input_hash=spec.input_hash,
            frames=f.frames,checks=f.checks,actual_locale=player.locale,actual_scale=player.display_scale,resolution=player.display_resolution},false)
        f.complete=true;return
    end
    local state=geothermal.geology.state()
    if f.phase=="open" then
        if not spec.parameters.baseline and not spec.parameters.launcher then state.ui=state.ui or {};state.ui[player.index]={sections={}} end
        if name=="locked" then player.force.technologies[prefix.."well-servicing"].researched=false
        else player.force.technologies[prefix.."well-servicing"].researched=true end
        if abc then abc.open(f,player,name,tick)
        elseif world then world.open(f,player,name,tick)
        elseif spec.parameters.launcher then
            gui.on_player_event{player_index=player.index,tick=tick}
            local flow=mod_gui.get_button_flow(player)
            if name=="launcher" then gui.close(player);player.opened=nil
            elseif name=="launcher-center" then
                script.get_event_handler(defines.events.on_gui_click){element=assert(flow["ei-geothermal-button"]),player_index=player.index,tick=tick}
            else click(player,"toggle-launcher",tick) end
            assert((flow["ei-geothermal-button"]~=nil)==(name~="launcher-hidden"),"Launcher visibility disagrees with scene")
            if name~="launcher" then assert(player.gui.screen["ei-geothermal-dashboard"],"Toggle must retain the center") end
        elseif name:find("native-",1,true)==1 then
            local record=name=="native-well" and f.producer or name=="native-heat" and f.heat or name=="native-barrier" and f.barrier
                or name=="native-cultivation" and f.vessel or f.rig
            if name=="native-return" then click(player,"return-console",tick)
            else
                player.opened=nil
                if name=="native-barrier" then gui.open(player,record,tick,true) else player.opened=record.entity end
                if name=="native-rig" and player.display_resolution.width/player.display_scale>=1500 then
                    assert(player.gui.relative["ei-geothermal-console"],"Wide native-open path must create an attached console")
                end
                if name=="native-barrier" or name=="native-well" then
                    assert(not find(player.gui.screen["ei-geothermal-console"],"native").enabled)
                else
                    local before
                    if name=="native-cultivation" then
                        record.entity.set_recipe(prefix.."cultivation")
                        assert(record.entity.get_inventory(defines.inventory.crafter_input).insert{name="ei-carbon-structure",count=4}==4)
                        assert(record.entity.get_inventory(defines.inventory.crafter_input).insert{name="ei-ceramic",count=4}==4)
                        assert(record.entity.get_inventory(defines.inventory.crafter_output).insert{name=prefix.."live-mantle-material",count=2}==2)
                        assert(record.entity.set_fluid(1,{name=prefix.."sterilant",amount=20})==20)
                        before=custody(record.entity)
                    end
                    click(player,"native",tick)
                    assert(player.opened==record.entity,"Machine handoff must retain the native entity")
                    if before then
                        assert(custody(record.entity)==before,"Machine handoff changed cultivation custody")
                        click(player,"return-console",tick)
                        assert(custody(record.entity)==before,"Back changed cultivation custody")
                        click(player,"native",tick)
                        assert(custody(record.entity)==before,"Repeated Machine handoff changed cultivation custody")
                        f.checks[#f.checks+1]={name="stocked-cultivation-native-handoff-custody",passed=true}
                    end
                end
                if name=="native-reopen" then player.opened=nil;player.opened=record.entity end
            end
        elseif name=="center" or name=="batch" or name=="dense" or name=="groups" then
            if name=="dense" then
                for index=1,22 do operations.register(assert(player.surface.create_entity{name=prefix.."exchanger",position={x=520+index%6*7,y=140+math.floor(index/6)*7},force=player.force})) end
            end
            gui.dashboard(player,tick)
            if name=="batch" then click(player,"select-page",tick);click(player,"preview",tick) end
            if name=="groups" then
                local view=state.viewers[player.index]
                view.elements.pane.scroll_to_element(view.elements.name,"top-third")
            end
        elseif name=="containment" then
            gui.dashboard(player,tick)
            local view=find(player.gui.screen["ei-geothermal-dashboard"],"view");view.selected_index=4
            gui.on_action{element=view,player_index=player.index,tick=tick}
        elseif name=="colony" then gui.colony_report(player,f.colony.origin,player.surface,tick)
        elseif name=="reservoirs" then gui.dashboard(player,tick,1,f.field.id)
        elseif name=="overlays" then gui.close(player);player.opened=nil;visual.pin(player,f.field.id,tick)
        elseif name=="placement-detail" then
            gui.close(player);player.opened=nil;visual.pin(player,f.field.id,tick)
            local notice=player.gui.screen["ei-rebuild-monitor"]
            if notice then rebuild_monitor.on_gui_click{element=find(notice,"close"),player_index=player.index,tick=tick} end
            player.set_controller{type=defines.controllers.remote,surface=player.surface,position={x=576,y=108}}
            player.zoom=0.4
        elseif name=="planning" then
            local sample=visual.assess(player,{x=552,y=60},prefix.."production-wellhead",tick)
            state.visualization.players[player.index].sample=sample;visual.open(player,tick)
        else
            local record=name=="survey" and f.survey or (name=="rig" or name=="depth-review" or name=="relative") and f.rig
                or name=="cultivation-review" and f.vessel or f.producer
            if name=="rescue" then
                f.producer.entity.destructible=true
                f.colony=assert(geothermal.bloom.release(player.surface,{x=548,y=108},player.force,tick,24e6))
                scheduler.deadline_remove(geothermal.bloom.state().queue,f.colony.id)
                geothermal.bloom.contact(f.producer.entity,f.colony,tick-config.contact_ticks)
                geothermal.bloom.contact(f.producer.entity,f.colony,tick)
                assert(geothermal.bloom.state().encasements[f.producer.id].deadline)
            end
            f.producer.circuit.input_enabled=name=="circuit"
            if name=="relative" then gui.close(player);player.opened=record.entity;gui.open(player,record,tick,false)
            else gui.open(player,record,tick,true) end
            if name=="service" or name=="automation" or name=="review" or name=="depth-review" or name=="cultivation-review" or name=="locked" or name=="circuit" then
                local is_review=name:find("review",1,true)
                local section=is_review and "advanced" or (name=="locked" or name=="circuit") and "automation" or name
                local root=player.gui.screen["ei-geothermal-console"]
                root.body[section].visible=true
                if is_review then click(player,"review",tick)
                else root.body.scroll_to_element(root.body[section],"top-third") end
            end
        end
        f.pending={}
        local launcher=spec.parameters.launcher and mod_gui.get_button_flow(player)["ei-geothermal-button"]
        if launcher then translations(player,launcher,f) end
        for _,record in ipairs{f.survey,f.rig,f.producer,f.skid,f.vessel} do
            f.pending[player.request_translation(record.entity.localised_name)]=name.."-native-entity"
            local recipe=record.entity.get_recipe()
            if recipe then f.pending[player.request_translation(recipe.localised_name)]=name.."-native-recipe" end
        end
        for _,root in ipairs(player.gui.screen.children) do
            if root.name=="ei-geothermal-console" or root.name=="ei-geothermal-dashboard" or root.name=="ei-geothermal-overlay-options" or root.name=="ei-admin-console" then translations(player,root,f) end
        end
        if player.gui.relative["ei-geothermal-console"] then translations(player,player.gui.relative["ei-geothermal-console"],f) end
        if player.gui.relative["ei-geothermal-console-recipe"] then translations(player,player.gui.relative["ei-geothermal-console-recipe"],f) end
        local personal=state.visualization and state.visualization.players[player.index]
        for _,panel in ipairs(personal and personal.panels or {}) do if panel.valid then translations(player,panel,f) end end
        f.phase=abc and "hazard-translations" or "capture";f.next_tick=tick+60
    elseif f.phase=="hazard-translations" then
        abc.translations(f,player,name,tick)
        local personal=state.visualization and state.visualization.players[player.index]
        for _,panel in ipairs(personal and personal.panels or {}) do if panel.valid then translations(player,panel,f) end end
        f.phase="capture";f.next_tick=tick+30
    else
        assert(not next(f.pending),"GUI translations did not complete")
        -- The passive rebuild monitor may auto-open during the translation wait.
        -- Dismiss its current episode immediately before the unobstructed capture.
        if spec.parameters.hazard_overview or spec.parameters.launcher then
            local notice=player.gui.screen["ei-rebuild-monitor"]
            if notice then rebuild_monitor.on_gui_click{element=find(notice,"close"),player_index=player.index,tick=tick} end
        end
        if abc then abc.verify(f,player,name,tick) end
        local path="geothermal-ui/"..string.format("%02d",f.index).."-"..name..".png"
        game.take_screenshot{player=player,resolution=player.display_resolution,zoom=player.zoom,path=path,show_gui=not world,force_render=true,hide_clouds=true,hide_fog=true}
        f.frames[#f.frames+1]={path=path,scene=name,zoom=player.zoom};f.checks[#f.checks+1]={name="capture-"..name,passed=true}
        if abc then f.after_scene=name end
        f.index=f.index+1;f.phase="open";f.next_tick=tick+30
    end
end
remote.add_interface("esir-geothermal-ui-capture",{step=step})
