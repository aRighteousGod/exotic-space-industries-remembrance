-- Final-data assertions supplement the common geothermal catalogue fixture.
local science=require("__exotic-space-industries-remembrance__/lib/data").science
local shared=require("__exotic-space-industries-remembrance__/lib/tech-scaling-common")
local lib=require("__exotic-space-industries-remembrance__/lib/lib")
local ei_data=require("__exotic-space-industries-remembrance__/lib/data")
local expected_count=shared.get_effective_base_start_price(lib.config("tech-scaling-startPrice"),
    lib.switch_string(ei_data.tech_scaling.switch_table,lib.config("tech-scaling-maxCost")),lib.config("tech-scaling-additionalMultiplier"))
for _,row in ipairs(config.technologies) do
    local tech=data.raw.technology["ei-geothermal-"..row.id];local template=science[row.age]
    check(tech.name.."-science-template-not-shared",tech.unit.ingredients~=template)
    local actual={};for _,input in ipairs(tech.unit.ingredients) do actual[input.name or input[1]]=input.amount or input[2] end
    local equal=true;local allowed={}
    for index,input in ipairs(template) do
        allowed[input.name or input[1]]=true
        equal=equal and actual[input.name or input[1]]==(input.amount or input[2])
        check(tech.name.."-nested-science-copy-"..index,tech.unit.ingredients[index]~=input)
    end
    -- ESIR's final pass also inherits science from capability prerequisites.
    for _,name in ipairs(tech.prerequisites or {}) do
        for _,input in ipairs(data.raw.technology[name].unit and data.raw.technology[name].unit.ingredients or {}) do
            allowed[input.name or input[1]]=true
        end
    end
    for name in pairs(actual) do equal=equal and allowed[name]==true end
    check(tech.name.."-age-science",equal)
    check(tech.name.."-existing-cost-normalization",tech.unit.count==(settings.startup["ei-no-tech-scaling"].value and math.min(9999,100*#tech.unit.ingredients) or expected_count))
    check(tech.name.."-no-trigger-replacement",tech.research_trigger==nil)
end
local visiting,visited={},{}
local function acyclic(name)
    if visiting[name] then return false end
    if visited[name] then return true end
    local tech=data.raw.technology[name];if not tech then return false end
    visiting[name]=true
    for _,parent in ipairs(tech.prerequisites or {}) do if not acyclic(parent) then return false end end
    visiting[name]=nil;visited[name]=true;return true
end
for name in pairs(config.technology_by_id) do check(name.."-reachable-dag",acyclic(name)) end
for name,tech in pairs(data.raw.technology) do
    if not config.technology_by_id[name] then
        local optional=true
        for _,parent in ipairs(tech.prerequisites or {}) do if config.technology_by_id[parent] then optional=false end end
        check(name.."-geothermal-remains-optional",optional)
    end
end
for _,kind in ipairs{"selection-tool","assembling-machine","generator","heat-pipe","wall","fluid-turret"} do
    for name,p in pairs(data.raw[kind]) do
        if name:sub(1,14)=="ei-geothermal-" and not p.hidden then
            check(kind.."-explicit-geothermal-group-"..name,p.subgroup and data.raw["item-subgroup"][p.subgroup].group=="ei-geothermal" and type(p.order)=="string")
        end
    end
end
for index,id in ipairs(config.subgroups) do
    local group=data.raw["item-subgroup"]["ei-geothermal-"..id]
    check("subgroup-row-"..id,group.group=="ei-geothermal" and group.order==string.format("%02d",index))
end
for name,p in pairs(data.raw.recipe) do
    if name:sub(1,14)=="ei-geothermal-" and not p.hidden and not name:find("%-recycling$") then
        local unlocking=false
        for _,row in ipairs(config.technologies) do
            for _,id in ipairs(row.unlocks) do if name=="ei-geothermal-"..id then unlocking=true end end
        end
        check(name.."-has-explicit-research-unlock",unlocking and p.enabled==false)
        local fluids=false
        for _,input in ipairs(p.ingredients or {}) do if input.type=="fluid" then fluids=true end end
        if fluids then
            local hand=false
            for _,category in ipairs(p.categories or {}) do if category=="crafting" then hand=true end end
            check(name.."-machine-only-fluid-processing",not hand)
        end
    end
end
local lab=table.deepcopy(data.raw.lab.lab)
lab.name="esir-qc-geothermal-lab";lab.energy_source={type="void"};lab.researching_speed=1000;lab.module_slots=0
lab.inputs={};for _,input in ipairs(science["steam-age"]) do lab.inputs[#lab.inputs+1]=input[1] or input.name end
data:extend{lab}
