-- Private native listening audit; no production prototype changes.
-- Contract: README.md#contract. The helper loads after the selected ESIR pack.
local audit={ambient={},deaths={},factory={},scenes={}}
local config=require("audio-config")
local shipped_collapse="__exotic-space-industries-remembrance-graphics-7__/sounds/geothermal/mantle-collapse.ogg"
local collapse=config.collapse_filename or shipped_collapse
assert(collapse==shipped_collapse or collapse=="__esir-qc-native-tests__/sounds/mantle-collapse.ogg")
audit.review={defer_rumble=config.defer_rumble or false,collapse_filename=collapse}
for _,name in ipairs{"geological-rumble","mantle-pulse"} do
    audit.ambient[name]=table.deepcopy(assert(data.raw.sound["ei-geothermal-"..name]))
end
for _,name in ipairs{"root","node","siphon","brood-loom","furnace","cocoon","blight","scavenger","carrier"} do
    local body
    for _,kind in ipairs{"simple-entity-with-force","simple-entity-with-owner","unit","turret"} do
        body=body or (data.raw[kind] and data.raw[kind]["ei-mantle-bloom-"..name])
    end
    assert(body,"Missing Bloom body: "..name)
    local explosion=assert(data.raw.explosion[body.dying_explosion],"Missing Bloom death: "..name)
    -- Only the private helper substitutes this clip. Preserve its authored mix
    -- and native creature death layer, including shared explosion definitions.
    assert(explosion.sound.filename==shipped_collapse or explosion.sound.filename==collapse)
    explosion.sound.filename=collapse
    audit.deaths[name]={body=body.name,explosion=explosion.name,sound=table.deepcopy(explosion.sound),
        body_sound=table.deepcopy(body.dying_sound)}
end
-- Resolve final definitions, including the native body sound layered with the
-- custom death explosion. The host groups identical fields for listening.
for _,kind in ipairs{"assembling-machine","generator","heat-pipe","wall","fluid-turret","simple-entity-with-force","unit"} do
    for name,body in pairs(data.raw[kind]) do
        if name:sub(1,16)=="ei-mantle-bloom-" or name:sub(1,14)=="ei-geothermal-" and not body.hidden then
            local sounds={}
            for key,value in pairs(body) do
                if key:find("sound",1,true) then sounds[key]=table.deepcopy(value) end
            end
            if body.attack_parameters then
                sounds.attack=table.deepcopy(body.attack_parameters.sound)
                sounds.cyclic_attack=table.deepcopy(body.attack_parameters.cyclic_sound)
            end
            local explosion=body.dying_explosion and data.raw.explosion[body.dying_explosion]
            audit.scenes[#audit.scenes+1]={name=name,kind=kind,sounds=sounds,
                minable=table.deepcopy(body.minable) or false,
                death_explosion=body.dying_explosion,death_sound=explosion and table.deepcopy(explosion.sound),
                damaged_trigger_effect=table.deepcopy(body.damaged_trigger_effect),
                simulation=table.deepcopy(assert(body.factoriopedia_simulation))}
        end
    end
end
table.sort(audit.scenes,function(a,b) return a.name<b.name end)
assert(#audit.scenes==31,"Canonical audio scene coverage changed")
-- Retain full final definitions behind the four inherited hit-effect families,
-- including particle landing effects. A root explosion lacking sound is not
-- sufficient evidence that its descendants are silent.
local graph={roots={},nodes={},unresolved={}}
local reference_fields={entity_name=true,particle_name=true,particle=true,smoke_name=true,sticker=true,projectile=true,stream=true}
local kinds={"explosion","optimized-particle","particle-source","trivial-smoke","smoke-with-trigger","fire","sticker","projectile","stream"}
local visit
visit=function(name)
    local matches={}
    for _,kind in ipairs(kinds) do
        if data.raw[kind] and data.raw[kind][name] then matches[#matches+1]={kind=kind,prototype=data.raw[kind][name]} end
    end
    if #matches~=1 then graph.unresolved[#graph.unresolved+1]={name=name,matches=#matches};return end
    local row=matches[1];local key=row.kind.."/"..name
    if graph.nodes[key] then return end
    graph.nodes[key]={kind=row.kind,name=name,prototype=table.deepcopy(row.prototype),references={}}
    local function walk(value,path)
        if type(value)~="table" then return end
        if value.type=="script" or value.type=="damage" then
            graph.unresolved[#graph.unresolved+1]={owner=key,path=path,type=value.type}
        end
        for field,child in pairs(value) do
            local child_path=path.."/"..tostring(field)
            if reference_fields[field] and type(child)=="string" then
                graph.nodes[key].references[#graph.nodes[key].references+1]={path=child_path,name=child}
                visit(child)
            elseif type(child)=="table" then walk(child,child_path) end
        end
    end
    walk(row.prototype,"")
end
for _,name in ipairs{"spark-explosion","wall-damaged-explosion","rock-damaged-explosion","enemy-damaged-explosion"} do
    graph.roots[#graph.roots+1]=name;visit(name)
end
audit.hit_graph=graph
local machine=assert(data.raw["assembling-machine"]["assembling-machine-3"])
local recipe=assert(data.raw.recipe["iron-gear-wheel"])
audit.factory={name=machine.name,working_sound=table.deepcopy(machine.working_sound),
    recipe=recipe.name,ingredients=table.deepcopy(recipe.ingredients)}
data:extend{{type="mod-data",name="geothermal-audio-review-audit",data=audit}}
