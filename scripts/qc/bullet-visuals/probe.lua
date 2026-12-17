-- Snapshot the real finalizer boundary, then compare every non-presentation field.
local families=require("__exotic-space-industries-remembrance__.lib.bullet-visual-assets")
local probe={}
local before={}
local checks={}
local native_flights={}
local function check(name,value,detail)
    checks[#checks+1]={name=name,passed=not not value,detail=detail}
    assert(value,name..(detail and (": "..detail) or ""))
end
local function equal(a,b,path)
    if type(a)~=type(b) then return false,path end
    if type(a)~="table" then return a==b,path end
    for k,v in pairs(a) do local ok,where=equal(v,b[k],path.."."..tostring(k));if not ok then return false,where end end
    for k in pairs(b) do if a[k]==nil then return false,path.."."..tostring(k) end end
    return true
end
local function entries(value) return value and (value.type and {value} or value) or {} end

-- Follow the live delivery to its impact so instant and traveling rounds use the same check.
local function count_damaging_stickers(node, expected)
    if type(node) ~= "table" then return 0 end
    if node.type == "create-sticker" then
        local damage = data.raw.sticker[node.sticker].damage_per_tick
        if not damage or damage.amount == 0 then return 0 end
        assert(node.sticker == expected, "Unexpected damaging sticker: " .. node.sticker)
        return 1
    end
    local count = 0
    if node.type == "projectile" and node.projectile then
        local projectile = assert(data.raw.projectile[node.projectile])
        count = count_damaging_stickers(projectile.action, expected)
            + count_damaging_stickers(projectile.final_action, expected)
    end
    for _, child in pairs(node) do
        if type(child) == "table" then count = count + count_damaging_stickers(child, expected) end
    end
    return count
end
local external={}
for _,color in ipairs{"basic","piercing","blue","cyan","green","magenta","olive","orange","purple","red","teal","white","yellow"} do
    for _,suffix in ipairs{"","-faint"} do
        local name="bullet-beam-"..color..suffix
        local p=data.raw.explosion[name]
        if p and p.beam and not p.created_effect and not p.explosion_effect then external[name]=true end
    end
end
local function remove_known(node,own)
    for i=#node,1,-1 do
        local e=node[i]
        if type(e)=="table" and (e.type=="create-explosion" or e.type=="create-entity")
            and (external[e.entity_name] or (own and string.find(e.entity_name or "","^ei%-bullet%-tracer%-"))) then table.remove(node,i) end
    end
    for k,v in pairs(node) do if type(v)=="table" then
        if (v.type=="create-explosion" or v.type=="create-entity") and external[v.entity_name] then node[k]=nil
        else remove_known(v,own) end
    end end
end
function probe.capture()
    local references={}
    for _,f in ipairs(families) do
        local ammo=data.raw.ammo[f.ammo]
        local kind=ammo.ammo_type[1] or ammo.ammo_type
        local delivery=entries(entries(kind.action)[1].action_delivery)[1]
        local owned="ei-ballistic-divergence-"..f.ammo.."-1-1-1"
        local name=delivery.type=="projectile" and delivery.projectile or owned
        local reference=table.deepcopy(assert(data.raw.projectile[name]))
        reference.name="esir-bullet-reference-"..f.key
        references[#references+1]=reference
        native_flights[#native_flights+1]={family=f.key,ammo=f.ammo,reference=reference.name,owned=owned}
    end
    data:extend(references)
    before.ammo=table.deepcopy(data.raw.ammo)
    before.projectile=table.deepcopy(data.raw.projectile)
    before.robots=table.deepcopy(data.raw["combat-robot"])
    before.guns=table.deepcopy(data.raw.gun)
    before.turrets=table.deepcopy(data.raw["ammo-turret"])
end
function probe.verify()
    local mode=settings.startup["ei-bullet-visual-fidelity"].value
    local custom_hits=settings.startup["ei-bullet-impact-style"].value ~= "original"
    -- Account for the independent contact preset in the expected snapshot. Only
    -- the initial vanilla hit's ID may change; every other payload field is compared.
    local function expected_contact(actions, key)
        if not custom_hits then return end
        local name = (key=="firearm" or key=="piercing" or key=="uranium") and
            "ei-bullet-impact-"..key or "ei-"..key.."-ammo-impact-burst"
        for _, action in ipairs(entries(actions)) do
            if action.type=="direct" then
                for _, delivery in ipairs(entries(action.action_delivery)) do
                    if delivery.type=="instant" then
                        for _, target in ipairs(entries(delivery.target_effects)) do
                            if (target.type=="create-entity" or target.type=="create-explosion") and target.entity_name=="explosion-hit" then
                                target.entity_name=name
                            end
                        end
                    end
                end
            end
        end
    end
    local selected={};for _,f in ipairs(families) do selected[f.ammo]=f end
    local aliases={}
    for name in pairs(before.projectile) do for _,f in ipairs(families) do
        local prefix="ei-ballistic-divergence-"..f.ammo.."-"
        if name:sub(1,#prefix)==prefix then aliases[name]=f end
    end end
    local function remove_residue(copy,reference,family)
        if copy.smoke then
            for i=#copy.smoke,1,-1 do
                if copy.smoke[i].name=="ei-bullet-residue-"..family.key then table.remove(copy.smoke,i) end
            end
            if not reference.smoke and #copy.smoke==0 then copy.smoke=nil end
        end
    end
    local dressed={}
    for name,original in pairs(before.ammo) do
        local current=table.deepcopy(data.raw.ammo[name])
        local baseline=table.deepcopy(original)
        local family=selected[name]
        if family then
            local kinds=baseline.ammo_type[1] and baseline.ammo_type or {baseline.ammo_type}
            for _, kind in ipairs(kinds) do expected_contact(kind.action,family.key) end
        end
        if family and mode~="off" then
            local kinds=current.ammo_type[1] and current.ammo_type or {current.ammo_type}
            local oldkinds=baseline.ammo_type[1] and baseline.ammo_type or {baseline.ammo_type}
            for bi,kind in ipairs(kinds) do
                for ai,action in ipairs(entries(kind.action)) do
                    if action.type=="direct" then for di,delivery in ipairs(entries(action.action_delivery)) do
                        local old=entries(entries(oldkinds[bi].action)[ai].action_delivery)[di]
                        if delivery.type=="projectile" then
                            dressed[delivery.projectile]=true
                            local p=data.raw.projectile[delivery.projectile]
                            for index,variant in ipairs(p.animation.layers and {p.animation} or p.animation) do
                                check("flight-sheet-"..name.."-"..index,variant.layers[1].filename:find(family.key.."-flight",1,true)~=nil)
                            end
                            local normalized=table.deepcopy(p)
                            local reference=before.projectile[old.projectile]
                            normalized.name=reference.name;normalized.hidden=reference.hidden
                            normalized.animation=table.deepcopy(reference.animation);normalized.rotatable=reference.rotatable
                            remove_residue(normalized,reference,family)
                            local r=table.deepcopy(reference)
                            expected_contact(r.action,family.key)
                            expected_contact(r.final_action,family.key)
                            if mods["bullet-trails"] then remove_known(normalized,false);remove_known(r,false) end
                            local ok,where=equal(normalized,r,"projectile")
                            check("all-flight-behavior-preserved-"..name,ok,where)
                            local residue=0
                            for _,smoke in ipairs(p.smoke or {}) do if smoke.name=="ei-bullet-residue-"..family.key then
                                residue=residue+1;check("bounded-residue-"..name,smoke.frequency==0.125 and smoke.starting_vertical_speed==0)
                            end end
                            check("residue-selection-"..name,residue==((mode=="standard" and family.residue) and 1 or 0))
                            delivery.projectile=old.projectile
                        elseif delivery.type=="instant" and old.target_effects then
                            local tracer=0
                            for _,e in ipairs(entries(delivery.target_effects)) do
                                if e.entity_name=="ei-bullet-tracer-"..family.key then
                                    tracer=tracer+1;check("cosmetic-fallback-"..name,e.type=="create-explosion" and e.only_when_visible and not e.trigger_created_entity)
                                end
                            end
                            check("one-fallback-"..name,tracer==1)
                            remove_known(delivery.target_effects,true)
                            if mods["bullet-trails"] then remove_known(old.target_effects,false) end
                            -- The authored pass may convert the target-effect union to its list form.
                            old.target_effects=entries(old.target_effects)
                        end
                    end end
                end
            end
        end
        local ok,where=equal(current,baseline,"ammo")
        check("complete-ammo-contract-"..name,ok,where)
    end
    for name,old in pairs(before.projectile) do
        if not dressed[name] then
            local now=data.raw.projectile[name]
            -- Inactive Ballistic aliases are intentionally dressed for stable transitions.
            local copy=table.deepcopy(now)
            if aliases[name] then
                old=table.deepcopy(old)
                expected_contact(old.action,aliases[name].key)
                expected_contact(old.final_action,aliases[name].key)
            end
            if mode~="off" and aliases[name] then
                copy.animation=table.deepcopy(old.animation);copy.rotatable=old.rotatable
                remove_residue(copy,old,aliases[name])
                if mods["bullet-trails"] then remove_known(copy,false);old=table.deepcopy(old);remove_known(old,false) end
            end
            local ok,where=equal(copy,old,"projectile")
            check("unrelated-projectile-"..name,ok,where)
        end
    end
    for _,row in ipairs{{"robots","combat-robot"},{"guns","gun"},{"turrets","ammo-turret"}} do
        check("all-"..row[1].."-unchanged",equal(before[row[1]],data.raw[row[2]],row[1]))
    end
    for _,f in ipairs(families) do
        local tracer=data.raw.explosion["ei-bullet-tracer-"..f.key]
        check("tracer-has-no-damage-or-light-"..f.key,not tracer.created_effect and not tracer.explosion_effect and not tracer.light and not tracer.smoke and tracer.beam)
        check("stable-clone-"..f.key,data.raw.projectile["ei-bullet-visual-"..f.key.."-1-1-1"]~=nil)
        if f.residue then
            local smoke=data.raw["trivial-smoke"]["ei-bullet-residue-"..f.key]
            check("native-expiry-"..f.key,smoke.duration==12 and not smoke.affected_by_wind and smoke.movement_slow_down_factor==0)
        end
    end
    for _,f in ipairs(native_flights) do
        local ammo=data.raw.ammo[f.ammo]
        local kind=ammo.ammo_type[1] or ammo.ammo_type
        if f.ammo:match("^ei%-") then
            check("one-damaging-sticker-" .. f.family, count_damaging_stickers(kind.action, f.ammo .. "-sticker") == 1)
        end
        local delivery=entries(entries(kind.action)[1].action_delivery)[1]
        f.candidate=delivery.type=="projectile" and delivery.projectile or f.owned
    end
    data:extend{{type="mod-data",name="esir-qc-bullet-visuals",data={checks=checks,native_flights=native_flights}}}
end
return probe
