local config=require("__exotic-space-industries-remembrance__/lib/geothermal-config")
local checks={}
local function check(name,value) checks[#checks+1]={name=name,passed=not not value} end
check("twenty-finite-technologies",#config.technologies==20)
check("geothermal-quickbar-shortcut-retired",data.raw.shortcut["ei-geothermal-center"]==nil)
check("geothermal-key-binding-retained",data.raw["custom-input"]["ei-geothermal-console"].key_sequence=="CONTROL + G")
for index,row in ipairs(config.technologies) do
    local name="ei-geothermal-"..row.id;local tech=data.raw.technology[name]
    check(name.."-age",tech.age==row.age)
    check(name.."-finite",tech.max_level~="infinite" and tech.unit and tech.unit.count~=nil)
    check(name.."-unit-time",tech.unit and tech.unit.time==config.age_times[row.age])
    check(name.."-principal-art",tech.icons and tech.icons[1].icon:find("geothermal-"..row.id..".png",1,true) and tech.icons[1].icon_size==512)
    check(name.."-separate-symbol",tech.icons and tech.icons[2] and tech.icons[2].icon:find("symbol-"..config.technology_symbols[index]..".png",1,true))
    for _,required in ipairs(row.requires) do
        required=required:sub(1,3)=="ei-" and required or "ei-geothermal-"..required
        local found=false;for _,prerequisite in ipairs(tech.prerequisites or {}) do if prerequisite==required then found=true end end
        check(name.."-requires-"..required,found)
    end
end
for name,tech in pairs(data.raw.technology) do
    if name:find("%-dummy$") then
        for _,required in ipairs(tech.prerequisites or {}) do check(name.."-optional-"..required,not config.technology_by_id[required]) end
    end
end
for _,kind in ipairs{"item","fluid","recipe"} do
    for name,p in pairs(data.raw[kind]) do
        if name:sub(1,14)=="ei-geothermal-" then
            check(kind.."-group-"..name,p.subgroup and data.raw["item-subgroup"][p.subgroup].group=="ei-geothermal")
            if kind=="recipe" then check(name.."-no-productivity",p.allow_productivity==false) end
        end
    end
end
for name,indices in pairs{
    ["production-wellhead"]={1,2},["reinjection-wellhead"]={1},["sealed-loop-head"]={1,2},
    ["service-skid"]={1,3},["relief-stack"]={},["vent-collector"]={2},
    ["quench-assembly"]={1,2},["containment-pylon"]={},
    ["anomalous-separator"]={1,2,3},["cultivation-vessel"]={1},
} do
    local expected={}
    for _,index in ipairs(indices) do expected[index]=true end
    local boxes=data.raw["assembling-machine"]["ei-geothermal-"..name].fluid_boxes
    check(name.."-stable-local-stores",#boxes==4)
    for index,box in ipairs(boxes) do
        check(name.."-native-external-port-"..index,#box.pipe_connections==(expected[index] and 1 or 0))
    end
end
local function equal(a,b)
    if type(a)~=type(b) then return false end
    if type(a)~="table" then return a==b end
    for key,value in pairs(a) do if not equal(value,b[key]) then return false end end
    for key in pairs(b) do if a[key]==nil then return false end end
    return true
end
local legacy=data.raw["electric-energy-interface"][config.legacy_pump_helper]
for kind,name in pairs(config.pump_helpers) do
    local pump=data.raw["electric-energy-interface"][name]
    local owner=data.raw.item["ei-geothermal-"..kind]
    local icons=true
    for _,field in ipairs{"icon","icons","icon_size","icon_mipmaps"} do icons=icons and equal(pump[field],owner[field]) end
    check(name.."-finished-owner-icon",icons and (pump.icon~=nil or pump.icons~=nil))
    check(name.."-owner-name",equal(pump.localised_name,{"entity-name.ei-geothermal-"..kind}))
    check(name.."-same-electrical-contract",equal(pump.energy_source,legacy.energy_source)
        and pump.energy_usage==legacy.energy_usage and pump.energy_production==legacy.energy_production)
    check(name.."-private-helper",pump.hidden and pump.hidden_in_factoriopedia and pump.selectable_in_game==false
        and equal(pump.picture,legacy.picture) and equal(pump.collision_mask,legacy.collision_mask))
end
check("legacy-power-statistics-identity",legacy.icon~=nil and equal(legacy.localised_name,{"item-group-name.ei-geothermal"}))
data:extend{{type="mod-data",name="esir-qc-geothermal",data={checks=checks}}}
