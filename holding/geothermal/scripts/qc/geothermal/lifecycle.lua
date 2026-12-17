-- Actual native mining, teleport, force merge, chunk deletion and surface deletion.
-- Authored geology isolates custody from random field admission; no fake lifecycle events.
local geothermal=require("scripts/control/geothermal")
local geology=geothermal.geology
local wells=geothermal.wells
local scheduler=require("lib/runtime-scheduler")
local gui=require("scripts/control/geothermal-gui")
local model={}
local prefix="ei-geothermal-"
local function find(root,action)
    if root.tags and root.tags.action==action then return root end
    for _,child in pairs(root.children) do local result=find(child,action);if result then return result end end
end

function model.begin(tick,check)
    local s=geology.state();local surface=game.planets.nauvis.surface
    surface.request_to_generate_chunks({-320,96},3);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{area={{-400,32},{-224,176}},type={"tree","simple-entity","resource"}}) do entity.destroy() end
    local tiles={};for x=-400,-224 do for y=32,176 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end;surface.set_tiles(tiles)
    local f={start=tick,surface=surface}
    local field=assert(geology.candidate(surface,-1,0,true));field.id="qc-lifecycle";field.position={x=-320,y=96};field.radius=128
    field.last_tick=tick;field.stress_tick=tick;s.fields[field.id]=field;f.field=field
    local function create(kind,position,force)
        local entity=assert(surface.create_entity{name=prefix..kind,position=position,force=force or "player",raise_built=true})
        local record=assert(s.installations[entity.unit_number]);local bore=s.bores[record.bore_id]
        if bore then
            if s.fields[record.field_id] then s.fields[record.field_id].wells[record.id]=nil end
            record.field_id=field.id;bore.field_id=field.id;field.wells[record.id]=true
        end
        return record,bore
    end
    local rig,bore=create("boring-rig",{-380,64});bore.depth=500;bore.casing=2;bore.casing_sections[5]=2;bore.bypass=true
    rig.condition=47;rig.treatment_debt=9.5;rig.service_debt=0.125
    local worker=rig.worker;local inventory=game.create_inventory(20)
    check("native-mining-rig",rig.entity.mine{inventory=inventory})
    check("native-mining-removes-worker",not worker.valid and not s.installations[rig.id])
    check("native-mining-retains-bore",s.bores[bore.id]==bore and bore.depth==500 and bore.condition==47 and not bore.bypass)
    check("native-mined-item-is-ordinary",inventory.get_item_count(prefix.."boring-rig")==1)
    local replacement,reused=create("advanced-boring-rig",{-380,64})
    check("native-upgrade-reuses-depth-casing-debt",reused==bore and reused.casing_sections[5]==2 and replacement.treatment_debt==9.5 and replacement.service_debt==0.125)
    replacement.permitted=1.5;replacement.override=true;reused.bypass=true
    check("native-rig-teleport",replacement.entity.teleport({-300,64},nil,true))
    local moved=s.installations[replacement.id];local new_bore=s.bores[moved.bore_id]
    check("native-teleport-keeps-old-bore",not bore.installation and bore.depth==500 and not bore.bypass)
    check("native-teleport-new-site-unarmed",new_bore~=bore and new_bore.depth==0 and not new_bore.bypass and moved.permitted==1 and not moved.override)
    new_bore.depth=300;new_bore.casing=3;new_bore.casing_sections[3]=3;new_bore.capped=true
    f.chunk_bore=new_bore;f.moved=moved
    inventory.destroy()

    f.drill,f.drill_bore=create("boring-rig",{-380,128})
    local input=f.drill.entity.get_inventory(defines.inventory.crafter_input)
    input.insert{name=prefix.."basic-casing",count=1};input.insert{name=prefix.."cutting-head",count=1}
    f.drill.entity.set_fluid(1,{name="ei-drill-fluid",amount=1000})
    f.survey=create("survey-station",{-360,128});f.survey.entity.set_fluid(1,{name="ei-drill-fluid",amount=240})
    wells.start_survey(f.survey,tick)
    f.danger,f.danger_bore=create("boring-rig",{-340,64})
    local restricted=table.deepcopy(field);restricted.id="qc-owner-stop";restricted.wells={[f.danger.id]=true};restricted.geological_limit=100
    field.wells[f.danger.id]=nil;s.fields[restricted.id]=restricted;f.danger.field_id=restricted.id;f.danger_bore.field_id=restricted.id
    f.danger_bore.depth=100;f.danger_bore.target=200;f.danger_bore.bypass=true
    local danger_input=f.danger.entity.get_inventory(defines.inventory.crafter_input)
    danger_input.insert{name=prefix.."basic-casing",count=1};danger_input.insert{name=prefix.."cutting-head",count=1}
    f.danger.entity.set_fluid(1,{name="ei-drill-fluid",amount=1000})

    f.producer,f.production_bore=create("production-wellhead",{-320,112})
    f.receiver=create("reinjection-wellhead",{-256,112})
    f.producer.enabled=false;f.receiver.enabled=false
    check("native-pair-before-force-change",wells.find_pair(f.producer)==f.receiver)
    f.other=game.create_force("geothermal-native-owner");f.other_index=f.other.index
    f.receiver.entity.force=f.other;wells.step(f.receiver,tick)
    check("native-force-change-unpairs",not f.receiver.pair and not f.producer.pair)
    check("native-cross-force-pair-rejected",wells.find_pair(f.producer)==nil)
    f.producer.request=1.5;f.producer.permitted=1.5;f.producer.override=true;f.production_bore.bypass=true
    f.producer.entity.force=f.other;wells.step(f.producer,tick)
    check("native-force-change-clears-dangerous-controls",f.producer.request==1 and f.producer.permitted==1 and not f.producer.override and not f.production_bore.bypass)
    check("native-force-change-updates-helper",f.producer.pump.force==f.other and f.production_bore.force_index==f.other.index)
    check("native-pair-new-owner",wells.find_pair(f.producer)==f.receiver)
    geology.knowledge(f.other.index).fields[field.id]={surveyed=tick,confirmed=true}
    game.merge_forces(f.other,game.forces.player)

    local unsupported=game.create_surface("geothermal-unsupported",{width=64,height=64})
    unsupported.request_to_generate_chunks({0,0},1);unsupported.force_generate_chunk_requests()
    local excluded=assert(unsupported.create_entity{name=prefix.."boring-rig",position={0,0},force="player",raise_built=true})
    check("native-unknown-surface-excluded",not geology.planet(unsupported) and not s.installations[excluded.unit_number] and excluded.disabled_by_script)
    local platform=game.forces.player.create_space_platform{name="Geothermal exclusion fixture",planet="nauvis",starter_pack="space-platform-starter-pack"}
    check("native-platform-excluded",platform and not geology.planet(platform.surface))

    for _,planet in ipairs{"nauvis","vulcanus","fulgora","gleba","aquilo","gaia"} do
        local target=game.planets[planet].surface;local original=target.map_gen_settings
        local altered=table.deepcopy(original);altered.autoplace_controls=altered.autoplace_controls or {}
        for _,axis in ipairs{"frequency","size","richness"} do
            altered.autoplace_controls["ei-geothermal"]={frequency=1,size=1,richness=1};altered.autoplace_controls["ei-geothermal"][axis]=0
            target.map_gen_settings=altered
            check("native-map-control-zero-"..planet.."-"..axis,geology.candidate(target,8,8,true)==nil)
        end
        altered.autoplace_controls["ei-geothermal"]={frequency=1,size=1,richness=1};target.map_gen_settings=altered
        local ordinary=assert(geology.candidate(target,8,8,true))
        altered.autoplace_controls["ei-geothermal"]={frequency=1,size=0.25,richness=2};target.map_gen_settings=altered
        local changed=assert(geology.candidate(target,8,8,true))
        check("native-map-control-size-"..planet,math.abs(changed.radius-ordinary.radius*0.5)<0.001)
        check("native-map-control-richness-"..planet,changed.sustainable==ordinary.sustainable*2 and changed.reserve==ordinary.reserve*2 and changed.fluid==ordinary.fluid*2)
        target.map_gen_settings=original
    end
    f.player=game.get_player(1)
    f.player.teleport(f.drill.entity.position,f.surface)
    gui.open(f.player,f.drill,tick,true)
    gui.on_action{element=find(f.player.gui.screen["ei-geothermal-console"],"native"),player_index=f.player.index,tick=tick}
    check("native-machine-before-player-surface-change",f.player.opened==f.drill.entity and s.viewers[f.player.index].mode=="native")
    check("native-machine-player-surface-change-moved",f.player.teleport({0,0},unsupported) and f.player.surface==unsupported)
    return f
end

function model.step(f,tick,check)
    local elapsed=tick-f.start;local s=geology.state()
    if elapsed==60 then
        check("native-machine-player-surface-change-closes",not s.viewers[f.player.index]
            and not f.player.gui.screen["ei-geothermal-console"] and not f.player.gui.relative["ei-geothermal-console"]
            and not f.player.gui.relative["ei-geothermal-console-recipe"])
        f.player.teleport(f.drill.entity.position,f.surface);gui.open(f.player,f.drill,tick,true)
        check("native-machine-reopens-after-surface-change",s.viewers[f.player.index] and s.viewers[f.player.index].installation==f.drill.id)
        gui.close(f.player)
        check("native-force-merge-completed",not game.forces[f.other_index] and f.producer.entity.force==game.forces.player)
        check("native-force-merge-knowledge",geology.knowledge(game.forces.player.index).fields[f.field.id].confirmed and not s.surveys[f.other_index])
        check("native-force-merge-preserves-ledger",s.fields[f.field.id]==f.field)
        f.drill.enabled=false;f.survey.enabled=false;wells.step(f.drill,tick);wells.step(f.survey,tick)
        f.progress=f.drill.worker.crafting_progress;f.survey_progress=f.survey.entity.crafting_progress
        check("native-pause-fixture-in-progress",f.progress>0 and f.survey_progress>0)
        f.danger.entity.force=game.create_force("geothermal-new-driller");wells.step(f.danger,tick)
        f.danger_progress=f.danger.worker.crafting_progress
        check("native-new-owner-pauses-forbidden-operation",f.danger_progress>0 and not f.danger_bore.bypass and f.danger.worker.disabled_by_script and f.danger.state=="surveyed-stop")
    elseif elapsed==120 then
        check("native-paused-drill-no-progress",f.drill.worker.crafting_progress==f.progress and f.drill_bore.depth==0)
        check("native-paused-survey-no-progress",f.survey.entity.crafting_progress==f.survey_progress and f.survey.state=="closed")
        check("native-interrupted-rig-mined",f.drill.entity.mine{})
        check("native-interruption-no-unearned-depth",f.drill_bore.depth==0 and not f.drill_bore.installation)
        check("native-forbidden-operation-retains-partial-progress",f.danger.worker.crafting_progress==f.danger_progress and f.danger_bore.depth==100)
        f.danger_bore.bypass=true;wells.step(f.danger,tick)
        f.surface.delete_chunk({-10,2})
    elseif elapsed==180 then
        check("native-new-owner-can-rearm-original-operation",f.danger.worker.crafting_progress>f.danger_progress and f.danger.operation and f.danger.operation.depth==200)
        f.danger.enabled=false;wells.step(f.danger,tick)
        check("native-chunk-delete-removes-installation",not f.moved.entity.valid and not s.installations[f.moved.id])
        f.surface.request_to_generate_chunks({-300,64},0);f.surface.force_generate_chunk_requests()
        local replacement=assert(f.surface.create_entity{name=prefix.."advanced-boring-rig",position={-300,64},force="player",raise_built=true})
        local restored=s.installations[replacement.unit_number]
        check("native-chunk-regeneration-preserves-bore",restored and restored.bore_id==f.chunk_bore.id and f.chunk_bore.depth==300 and f.chunk_bore.casing_sections[3]==3 and f.chunk_bore.capped)
        f.deleted_surface=game.planets.vulcanus.surface.index
        local known=geology.knowledge(game.forces.player.index);known.stations[f.deleted_surface..":0:0"]={}
        check("native-surface-delete-admitted",game.delete_surface(f.deleted_surface))
    elseif elapsed==240 then
        local remaining=false
        for _,field in pairs(s.fields) do if field.surface_index==f.deleted_surface then remaining=true end end
        for _,bore in pairs(s.bores) do if bore.surface_index==f.deleted_surface then remaining=true end end
        check("native-surface-delete-prunes-geology",not game.surfaces[f.deleted_surface] and not remaining)
        check("native-surface-delete-prunes-survey-cache",not geology.knowledge(game.forces.player.index).stations[f.deleted_surface..":0:0"])
        f.complete=true
    end
end
return model
