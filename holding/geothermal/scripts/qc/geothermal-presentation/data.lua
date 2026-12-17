local config=require("__exotic-space-industries-remembrance__/lib/geothermal-config")
local checks,scenes={},{}
local function check(name,value,detail) checks[#checks+1]={name=name,passed=not not value,detail=detail} end
local alpha=require("__exotic-space-industries-remembrance__/prototypes/geothermal-alpha-assets")
local motion_art=require("__exotic-space-industries-remembrance__/prototypes/geothermal-motion-assets")
local motion_by_name={}
for _,asset in ipairs(motion_art) do motion_by_name[asset.name]=asset end
-- Retiring alpha bodies requires absence from every resolved consumer, including
-- hidden workers and descendants. Item icons have a separate path and stay owned.
local replaced_media={}
-- Native wall joins now compose the retained straight/end sheets. Verify all
-- resolved consumers before retiring the four incompatible alpha junction sets.
for _,role in ipairs{"corner-left-down","corner-right-down","t-up","filling"} do
    for _,suffix in ipairs{"","_shadow","_light_additive"} do
        replaced_media["__exotic-space-industries-remembrance-graphics-7__/graphics/entities/geothermal/sterile-barrier/"
            .."geothermal-sterile-barrier-"..role..suffix..".png"]={}
    end
end
for _,asset in ipairs(alpha.machines) do
    if motion_by_name[asset.name] then
        local path="__exotic-space-industries-remembrance-graphics-7__/graphics/entities/geothermal/"
            ..asset.name.."/"..asset.stem
        for _,suffix in ipairs{"","_shadow","_light_additive"} do
            replaced_media[path..suffix..".png"]={}
        end
    end
end
-- Trace final prototype ownership, including assets whose basename is generic.
-- Shared Graphics 6 art keeps its established owner; exclusive feature media may not.
local graphics6="__exotic-space-industries-remembrance-graphics-6__/graphics/"
local media_owners={}
local function collect_media(value,owner,feature)
    if type(value)=="string" then
        if replaced_media[value] then replaced_media[value][owner]=true end
        if value:sub(1,#graphics6)==graphics6 then
            local row=media_owners[value] or {feature={},shared={}}
            row[feature and "feature" or "shared"][owner]=true
            media_owners[value]=row
        end
    elseif type(value)=="table" then
        for _,child in pairs(value) do collect_media(child,owner,feature) end
    end
end
for kind,prototypes_of_kind in pairs(data.raw) do
    if kind~="mod-data" then
        for name,prototype in pairs(prototypes_of_kind) do
            collect_media(prototype,kind.."/"..name,
                name:find("geothermal",1,true)~=nil or name:find("mantle-bloom",1,true)~=nil)
        end
    end
end
for filename,owners in pairs(media_owners) do
    if next(owners.feature) then
        check("geothermal-media-owner:"..filename,next(owners.shared)~=nil,
            {filename=filename,feature=owners.feature,shared=owners.shared})
    end
end
for filename,consumers in pairs(replaced_media) do
    local family=filename:find("/sterile-barrier/",1,true) and "wall" or "body"
    check("geothermal-retired-"..family.."-unreferenced:"..filename,next(consumers)==nil,
        {filename=filename,consumers=consumers})
end
local function owned_effect(value,prefix)
    if type(value)=="string" then return value:sub(1,#prefix)==prefix end
    if type(value)=="table" then for _,child in pairs(value) do if owned_effect(child,prefix) then return true end end end
    return false
end
local survey=data.raw["assembling-machine"]["ei-geothermal-survey-station"]
for index,direction in ipairs{"north","east","south","west"} do
    local animation=survey.graphics_set.animation[direction]
    check("survey-native-direction-"..direction,animation and #animation.layers==(motion_by_name["survey-station"] and 2 or 3))
    if animation and not motion_by_name["survey-station"] then
        for _,layer in ipairs(animation.layers) do
            check("survey-alpha-static-facing-"..direction,layer.frame_count==1 and layer.line_length==1
                and layer.y==(index-1)*layer.height and layer.direction_count==nil)
        end
        check("survey-additive-glow-"..direction,animation.layers[3].draw_as_glow
            and animation.layers[3].blend_mode=="additive")
    end
end
for _,asset in ipairs(motion_art) do
    local entity=data.raw[asset.kind]["ei-geothermal-"..asset.name]
    local owner=asset.mode=="worker" and data.raw["assembling-machine"][entity.name.."-worker"] or entity
    for _,direction in ipairs{"north","east","south","west"} do
        if asset.mode=="native-full" then
            local layers=entity.graphics_set.animation[direction].layers
            check(asset.name.."-transparent-native-cycle-"..direction,layers[1].frame_count==32
                and layers[1].line_length==8 and layers[2].draw_as_shadow)
        elseif asset.mode=="generator" then
            local layers=entity.pictures[direction].animation.layers
            check(asset.name.."-generator-static-repeat-"..direction,layers[1].frame_count==1 and layers[1].repeat_count==32)
        else
            local fixed=entity.graphics_set.animation[direction].layers
            local visual=owner.graphics_set.working_visualisations[1]
            local moving=visual[direction.."_animation"].layers
            check(asset.name.."-reviewed-fixed-body-"..direction,fixed[1].frame_count==1 and fixed[2].draw_as_shadow)
            check(asset.name.."-reviewed-native-motion-"..direction,moving[1].frame_count==32 and moving[1].line_length==8
                and moving[2].draw_as_shadow and visual.always_draw and visual.constant_speed==(asset.mode=="ambient"))
            if asset.motion.glow then check(asset.name.."-reviewed-motion-glow-"..direction,
                moving[3].draw_as_glow and moving[3].blend_mode=="additive") end
        end
    end
end
local bloom_art=require("__exotic-space-industries-remembrance__/prototypes/mantle-bloom-assets")
local contact=data.raw["simple-entity-with-owner"]["ei-mantle-bloom-contact"]
local cocoon=data.raw["simple-entity-with-force"]["ei-mantle-bloom-cocoon"]
check("contact-hidden-ground-presentation",contact and contact.hidden and contact.hidden_in_factoriopedia
    and not contact.selectable_in_game and not contact.is_military_target and contact.render_layer=="lower-object"
    and #contact.pictures==5 and not contact.minable and not contact.dying_explosion and not contact.loot)
local ground_art=require("__exotic-space-industries-remembrance__/prototypes/mantle-bloom-ground-assets")
if ground_art.encasement then
    check("cocoon-five-animated-size-bands",cocoon.animations and #cocoon.animations==20
        and #cocoon.lower_pictures==20 and not cocoon.pictures
        and cocoon.render_layer=="higher-object-above" and cocoon.lower_render_layer=="lower-object")
else
    check("cocoon-five-alpha-size-bands",cocoon.pictures and #cocoon.pictures==20 and cocoon.render_layer=="lower-object")
end
require("ground")(check)
require("purge-data")(check)
for _,asset in ipairs(bloom_art.organs) do
    local p=data.raw["simple-entity-with-force"]["ei-mantle-bloom-"..asset.name]
    local layers=p.animations and p.animations[1].layers
    check(asset.name.."-bespoke-native-cycle",not p.picture and not p.pictures and layers
        and layers[1].frame_count==32 and layers[1].line_length==8 and layers[2].draw_as_shadow)
    check(asset.name.."-bespoke-matching-icon",p.icon:find("mantle-bloom-"..asset.name..".png",1,true)~=nil)
    check(asset.name.."-bespoke-owned-media",layers and layers[1].filename:find("__exotic-space-industries-remembrance-graphics-7__/",1,true)~=nil)
end
for _,asset in ipairs(bloom_art.units or {}) do
    local p=data.raw.unit["ei-mantle-bloom-"..asset.name]
    for action,animation in pairs{move=p.run_animation,attack=p.attack_parameters.animation} do
        local body=animation.layers[1]
        check(asset.name.."-bespoke-"..action,body.frame_count==16 and body.direction_count==16
            and body.line_length==16 and animation.layers[2].draw_as_shadow and body.apply_projection)
        local glow=animation.layers[3]
        check(asset.name.."-"..action.."-optional-seam",asset[action].glow and glow
            and glow.draw_as_glow and glow.blend_mode=="additive" and glow.direction_count==16
            and glow.frame_count==16 or not asset[action].glow and not glow)
    end
    check(asset.name.."-bespoke-icon-and-remains",p.corpse==nil and p.icon:find("mantle-bloom-"..asset.name..".png",1,true)~=nil)
end
check("alpha-complete-machinery-catalogue",#alpha.machines==18 and #alpha.rigs==1)
for _,asset in ipairs(alpha.rigs) do
    local entity=data.raw["assembling-machine"]["ei-geothermal-"..asset.name]
    local worker=data.raw["assembling-machine"][entity.name.."-worker"]
    for _,direction in ipairs{"north","east","south","west"} do
        check(asset.name.."-alpha-native-motion-"..direction,worker.graphics_set.working_visualisations[1][direction.."_animation"].layers[1].frame_count==32
            and entity.graphics_set.animation[direction].layers[1].frame_count==1)
    end
end
for _,asset in ipairs(alpha.machines) do
    local prototype=data.raw[asset.kind]["ei-geothermal-"..asset.name]
    check(asset.name.."-alpha-matching-icon",prototype.icon:find("geothermal-"..asset.name..".png",1,true)~=nil)
    if asset.kind~="heat-pipe" and not motion_by_name[asset.name] then
        local facings=asset.kind=="generator" and prototype.pictures or prototype.graphics_set.animation
        for _,direction in ipairs{"north","east","south","west"} do
            local animation=asset.kind=="generator" and facings[direction].animation or facings[direction]
            check(asset.name.."-alpha-static-"..direction,animation.layers[1].frame_count==1
                and animation.layers[2].draw_as_shadow and animation.layers[1].width>1)
        end
    elseif asset.kind=="heat-pipe" then
        local count=0
        for _,variant in pairs(prototype.connection_sprites) do
            count=count+1
            check("heat-export-alpha-native-topology-"..count,variant[1].layers[1].width>1)
        end
        check("heat-export-alpha-all-native-topologies",count==16)
    end
end
local rig=data.raw["assembling-machine"]["ei-geothermal-boring-rig"]
local worker=data.raw["assembling-machine"]["ei-geothermal-boring-rig-worker"]
local moving=worker.graphics_set.working_visualisations[1]
check("rig-worker-idle-pose",moving.always_draw and moving.secondary_draw_order==10)
for _,direction in ipairs{"north","east","south","west"} do
    local body=rig.graphics_set.animation[direction]
    local motion=moving[direction.."_animation"]
    check("rig-public-fixed-body-"..direction,body and body.layers[1].frame_count==1
        and body.layers[1].filename:find("base-"..direction..".png",1,true))
    check("rig-native-moving-parts-"..direction,motion and motion.layers[1].frame_count==32
        and motion.layers[1].line_length==8 and motion.layers[1].filename:find("motion-"..direction..".png",1,true))
    check("rig-additive-motion-glow-"..direction,motion.layers[2].draw_as_glow
        and motion.layers[2].blend_mode=="additive")
end
for _,kind in ipairs{"assembling-machine","generator","heat-pipe","wall","fluid-turret","simple-entity-with-force","unit"} do
    for name,p in pairs(data.raw[kind]) do
        local bloom=name:sub(1,16)=="ei-mantle-bloom-"
        if bloom or name:sub(1,14)=="ei-geothermal-" and not p.hidden then
            check(name.."-native-scene",p.factoriopedia_simulation and p.factoriopedia_simulation.init:find(name,1,true))
            if name=="ei-geothermal-purge-turret" then
                local mods=p.factoriopedia_simulation.mods
                check("purge-preview-loads-cosmetic-controller",mods and #mods==2 and mods[1]=="exotic-space-industries-remembrance" and mods[2]=="foam-cannon-library")
            end
            check(name.."-damage-presentation",p.damaged_trigger_effect~=nil)
            check(name.."-interaction-sounds",p.open_sound~=nil and p.close_sound~=nil)
            local prefix=bloom and "ei-death-explosion-mantle-" or "ei-death-explosion-"
            local presentation
            if name=="ei-geothermal-purge-turret" then
                local sounds={}
                for key,value in pairs(p) do
                    if key:find("sound",1,true) then sounds[key]=table.deepcopy(value) end
                end
                sounds.attack=p.attack_parameters.sound or false
                sounds.cyclic_attack=p.attack_parameters.cyclic_sound or false
                presentation={dying_explosion=p.dying_explosion or false,
                    dying_trigger_effect=p.dying_trigger_effect or false,corpse=p.corpse or false,
                    damaged_trigger_effect=p.damaged_trigger_effect or false,sounds=sounds,
                    boundary="Resolved final prototype inheritance; audible and visual acceptance are separate"}
            end
            check(name.."-owned-death",owned_effect(p.dying_explosion,prefix) or owned_effect(p.dying_trigger_effect,prefix),presentation)
            scenes[#scenes+1]={name=name,kind=kind,rig=config.rigs[name]~=nil,simulation=p.factoriopedia_simulation,
                expected_tile=bloom and "stone-path" or "refined-concrete"}
        end
    end
end
table.sort(scenes,function(a,b) return a.name<b.name end)
check("canonical-scene-count",#scenes==31)
for name in pairs(config.rigs) do
    local worker=data.raw["assembling-machine"][name.."-worker"]
    check(name.."-worker-has-no-independent-page",worker.hidden and worker.hidden_in_factoriopedia and worker.selectable_in_game==false)
end
for _,name in ipairs{"geological-rumble","mantle-pulse"} do
    local p=data.raw.sound["ei-geothermal-"..name]
    check(name.."-environment-audio",p and p.category=="environment" and p.aggregation.max_count==2 and p.volume<=0.5)
end
data:extend{{type="mod-data",name="esir-qc-geothermal-presentation",data={checks=checks,scenes=scenes}}}
