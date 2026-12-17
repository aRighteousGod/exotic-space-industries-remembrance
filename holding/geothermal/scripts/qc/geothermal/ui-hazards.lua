-- Authored graphical states and connected-player overlay assertions. Controlled
-- contact/biomass/ages prepare evidence; elapsed rescue timing is in native QC.
local geothermal=require("scripts/control/geothermal")
local bloom=geothermal.bloom
local gui=require("scripts/control/geothermal-gui")
local visual=require("scripts/control/geothermal-visualization")
local hazards=require("scripts/control/geothermal-hazards")
local scheduler=require("lib/runtime-scheduler")
local admin=require("scripts/control/admin-tools")
local options=require("lib/runtime-options-config")
local model={}
local prefix="ei-geothermal-"
local function check(f,name,passed,detail) f.checks[#f.checks+1]={name=name,passed=not not passed,detail=detail} end
local function find(element,action)
    if element.tags.action==action then return element end
    for _,child in ipairs(element.children) do local result=find(child,action);if result then return result end end
end
function model.prepare(f,player,tick,create)
    f.barrier=create("sterile-barrier",588,120);f.barrier.state="barrier-offline"
    local old=settings.global["ei-geothermal-rescue-seconds"].value
    settings.global["ei-geothermal-rescue-seconds"]={value=600}
    local colony=assert(bloom.release(player.surface,{x=620,y=100},player.force,tick,10e6))
    scheduler.deadline_remove(bloom.state().queue,colony.id);f.colony=colony
    -- Fixture feedstock is explicit; all resulting cocoons still debit it.
    colony.stock=colony.stock+400;colony.biomass=colony.biomass+400;colony.seed_biomass=colony.seed_biomass+400
    f.threats={}
    for index=1,35 do
        local machine=assert(player.surface.create_entity{name="steel-chest",position={x=608+(index%7)*4,y=116+math.floor(index/7)*4},force=player.force})
        machine.insert{name="iron-plate",count=index}
        bloom.contact(machine,colony,tick-1800);bloom.contact(machine,colony,tick)
        f.threats[index]=assert(bloom.state().encasements[machine.unit_number])
        assert(f.threats[index].cocoon and f.threats[index].rescue_duration,"Fixture needs a fully formed cocoon")
    end
    settings.global["ei-geothermal-rescue-seconds"]={value=old}
    -- A real non-encased contact record, held for the contact screenshot only.
    f.contact=assert(player.surface.create_entity{name="assembling-machine-2",position={x=604,y=108},force=player.force})
    bloom.contact(f.contact,colony,tick)
    scheduler.deadline_remove(bloom.state().encasement_queue,f.contact.unit_number)
    f.ordinary=f.threats[35]
    player.force.chart(player.surface,{{544,64},{672,160}})
    visual.open(player,tick);player.opened=nil
    f.personal=geothermal.geology.state().visualization.players[player.index]
    check(f,"hazards-personal-default-off",f.personal.layers.hazards==false)
    return {"warning","service-warning","contact","ordinary-rescue","rescue-1","rescue-2","rescue-3","rescue-4","hazard-options","hazard-cap","barrier","balance-settings"}
end
function model.open(f,player,name,tick)
    gui.close(player);player.opened=nil
    local old=player.gui.screen["ei-geothermal-overlay-options"];if old then old.destroy() end
    local personal=f.personal;personal.pinned=nil;personal.held=nil;personal.layers.hazards=false
    if name=="warning" or name=="service-warning" then
        f.producer.starved=name=="service-warning";gui.open(player,f.producer,tick,true)
    elseif name=="barrier" then gui.open(player,f.barrier,tick,true)
    elseif name=="balance-settings" then
        settings.global[options.runtime_name("ei-admin-tools-enabled")]={value=true}
        player.admin=true;admin.open(player,"options",tick)
        local session=storage.ei.admin_tools.sessions[player.index]
        local ui=session.options
        for index,group in pairs(ui.group_ids) do if group=="geothermal" then ui.category.selected_index=index end end
        admin.on_gui_change{player_index=player.index,element=ui.category,tick=tick}
    elseif name=="hazard-options" then visual.open(player,tick)
    elseif name=="contact" then
        local record=bloom.state().encasements[f.contact.unit_number]
        record.started=tick-900;record.last_contact=tick
        player.teleport({604,108},player.surface);player.opened=f.contact
    elseif name=="ordinary-rescue" or name:find("rescue-",1,true)==1 then
        local record=f.ordinary;local stage=tonumber(name:match("rescue%-(%d)")) or 1
        record.encased_at=tick-(stage-1)*record.rescue_duration/4;record.deadline=record.encased_at+record.rescue_duration
        record.cocoon.graphics_variation=((record.presentation_band or 1)-1)*4+bloom.rescue_stage(record,tick)
        player.teleport(record.entity.position,player.surface);player.opened=record.entity
        check(f,"ordinary-native-machine-identity-"..name,player.opened==record.entity and record.entity.get_item_count("iron-plate")==35)
    elseif name=="hazard-overview" then
        player.teleport({620,124},player.surface);personal.layers.hazards=true;player.selected=nil
        local rows,omitted=hazards.collect(player,nil,true,tick)
        check(f,"unobstructed-overview-has-capped-threats",#rows==32 and omitted)
    elseif name=="hazard-cap" then
        player.teleport({620,124},player.surface);personal.layers.hazards=true;player.opened=f.ordinary.entity
        local rows,omitted=hazards.collect(player,f.ordinary.entity,true,tick)
        check(f,"hazards-visible-cap-and-selected-first",#rows==32 and omitted and rows[1].entity==f.ordinary.entity,{count=#rows,omitted=omitted})
        local single,hidden=hazards.collect(player,f.ordinary.entity,false,tick)
        check(f,"hazards-off-still-selected-ordinary-machine",#single==1 and not hidden and single[1].kind=="rescue")
        local distant=hazards.collect(player,f.producer.entity,false,tick)
        check(f,"hazards-unaffected-machine-no-marker",#distant==0)
    end
    visual.on_context{player_index=player.index,tick=tick}
    local queue=geothermal.geology.state().visualization.queue
    local due=queue.nodes[queue.indices[player.index]].due
    for delta=1,8 do visual.on_context{player_index=player.index,tick=tick+delta} end
    check(f,"hazards-notifications-keep-earlier-deadline-"..name,queue.nodes[queue.indices[player.index]].due==due)
    player.zoom=name:find("rescue",1,true) and 1.6 or 0.8
end
function model.verify(f,player,name,tick)
    local p=f.personal
    check(f,"hazards-object-budget-"..name,#p.objects<=512)
    if name=="hazard-cap" then check(f,"hazards-native-render-cap",p.threat_count==32 and p.omitted) end
    if name=="hazard-overview" then
        check(f,"unobstructed-overview-native-marker-cap",p.threat_count==32 and p.omitted)
        check(f,"unobstructed-overview-no-native-window",player.opened==nil)
        check(f,"unobstructed-overview-no-rebuild-monitor",not player.gui.screen["ei-rebuild-monitor"])
        check(f,"unobstructed-overview-readable-omission-panel",#p.panels==1 and p.panels[1].valid
            and p.panels[1].name=="ei-geothermal-hazard-omitted")
        local labels=0
        for _,object in ipairs(p.objects) do
            if object.valid and object.type=="text" and type(object.text)=="table"
                and object.text[1]=="ei-geothermal-ui.hazard-short-rescue" then labels=labels+1 end
        end
        check(f,"unobstructed-overview-all-countdowns-rendered",labels==32,labels)
    end
    if name=="ordinary-rescue" or name=="contact" then
        check(f,"hazards-native-context-"..name,p.threat_count==1)
        check(f,"hazards-native-inspection-panel-"..name,p.panels and #p.panels>=1 and p.panels[1].valid)
    end
    if name=="warning" then check(f,"geology-warning-visible",player.gui.screen["ei-geothermal-console"].body.geology_warning.visible) end
    if name=="service-warning" then check(f,"service-warning-distinct",player.gui.screen["ei-geothermal-console"].body.service_warning.visible) end
    if name=="warning" or name=="barrier" then
        local queue=geothermal.geology.state().visualization.queue
        check(f,"unaffected-inspection-no-recurring-view-"..name,p.threat_count==0 and not queue.indices[player.index] and #p.panels==0)
    end
end
function model.translations(f,player,name,tick)
    if f.index==1 then
        for _,text in ipairs{{"ei-geothermal-ui.hazard-short-contact",30},{"ei-geothermal-ui.hazard-short-rescue",180,1},
            {"ei-geothermal.cause-stimulation"}} do
            f.pending[player.request_translation(text)]="literal-label:"..text[1]
        end
    end
    for _,row in ipairs(hazards.collect(player,player.opened_gui_type==defines.gui_type.entity and player.opened or nil,f.personal.layers.hazards,tick)) do
        f.pending[player.request_translation(row.text)]=name.."-visible-threat"
        if row.kind=="contact" or row.kind=="rescue" then
            f.pending[player.request_translation{"ei-geothermal-ui.hazard-short-"..row.kind,row.seconds,row.stage}]=name.."-compact-threat"
        end
    end
end
function model.after(f,player,name,tick)
    if name=="hazard-overview" then
        local notice=f.personal.panels[1]
        local other=player.gui.screen.add{type="frame",name="qc-geothermal-unrelated-panel",caption="Unrelated menu"}
        player.opened=other
        visual.on_context{player_index=player.index,tick=tick};visual.tick(tick+1)
        check(f,"overview-notice-does-not-cover-unrelated-gui",not notice.valid and #f.personal.panels==0
            and player.opened==other and f.personal.threat_count==32)
        player.opened=nil;other.destroy()
        visual.on_context{player_index=player.index,tick=tick+2};visual.tick(tick+3)
        check(f,"overview-notice-returns-after-menu-closes",#f.personal.panels==1 and f.personal.panels[1].valid)
        notice=f.personal.panels[1]
        f.personal.layers.hazards=false;player.selected=nil
        visual.on_context{player_index=player.index,tick=tick+4};visual.tick(tick+5)
        check(f,"overview-toggle-off-cleans-notice-and-markers",not notice.valid and #f.personal.panels==0 and #f.personal.objects==0)
    end
    if name=="contact" then
        local old_panel=f.personal.panels[1]
        local other=assert(player.surface.create_entity{name="assembling-machine-2",position={x=596,y=108},force=player.force})
        player.opened=other
        check(f,"same-native-type-replacement-clears-old-panel",not old_panel.valid and #f.personal.panels==0)
        player.opened=nil;other.destroy{raise_destroy=true}
    end
    if name~="hazard-cap" then return end
    f.ordinary.cocoon.die(player.force)
    check(f,"ordinary-rescue-native-flags",f.ordinary.entity.valid and f.ordinary.entity.minable_flag
        and not bloom.state().encasements[f.ordinary.entity.unit_number])
    f.personal.layers.hazards=false
    visual.on_context{player_index=player.index,tick=tick};visual.tick(tick+1)
    check(f,"rescued-inspection-cleans-owned-panel",#f.personal.panels==0 and #f.personal.objects==0)
    f.personal.layers.hazards=true
    visual.on_context{player_index=player.index,tick=tick};visual.tick(tick+2)
    local old_force=player.force
    player.force=game.forces["qc-geothermal-viewer"] or game.create_force("qc-geothermal-viewer")
    check(f,"native-force-change-cleans-hazard-view",#f.personal.objects==0 and #f.personal.panels==0)
    local rows,omitted=hazards.collect(player,nil,true,tick)
    check(f,"uncharted-force-no-threat-or-omission",#rows==0 and not omitted)
    player.force=old_force
    local original_surface=player.surface;local position=player.position
    local other=game.create_surface("qc-hazard-presentation",{width=32,height=32})
    player.teleport({0,0},other)
    check(f,"native-surface-change-cleans-hazard-view",#f.personal.objects==0 and #f.personal.panels==0)
    rows,omitted=hazards.collect(player,f.ordinary.entity,true,tick)
    check(f,"other-surface-no-threat-or-omission",#rows==0 and not omitted)
    player.teleport(position,original_surface);f.personal.layers.hazards=false
end
return model
