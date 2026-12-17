local api=require("__parallax-radar__.lib.registration")
local fleet=api.new("exotic-space-industries-remembrance","ei","external")
fleet.defer_discovery=true
fleet.adopt_from="parallax-radar"
fleet.previous_tag="parallax_sweeping_radar"
fleet.renames={["parallax-sweeping-radar"]="ei-sweeping-radar",["parallax-phased-array-radar"]="ei-phased-array-radar"}
fleet.signal_aliases={}
for key,name in pairs(fleet.signals) do fleet.signal_aliases["parallax-radar-"..key]=name end
api.register(fleet)
local config=require("__parallax-radar__.lib.fleet").resolve(fleet,false)
local recipes={
    {{"radar",1},{"advanced-circuit",8},{"ei-electronic-parts",4},
        {"ei-steel-mechanical-parts",10},{"ei-insulated-wire",10}},
    {{config.names[1],1},{"processing-unit",20},{"ei-advanced-motor",8},
        {"ei-steel-beam",8},{"ei-simulation-data",40},{"ei-high-energy-crystal",8}},
}
local function technology(name, prerequisites, age, effects, time, chassis)
    return {type="technology",name=name,icons={{icon="__parallax-radar__/graphics/items/"..config.art[chassis].asset..".png",
        icon_size=128,icon_mipmaps=3}},prerequisites=prerequisites,
        effects=effects,unit={count=100,time=time,ingredients=ei_data.science[age]},age=age}
end
for tier,name in ipairs(config.names) do
    local ingredients={}
    for _,ingredient in ipairs(recipes[tier]) do
        ingredients[#ingredients+1]={type="item",name=ingredient[1],amount=ingredient[2]}
    end
    data:extend({
        {type="recipe",name=name,enabled=false,energy_required=tier*10,allow_productivity=false,
            ingredients=ingredients,results={{type="item",name=name,amount=1}}},
        technology(name,tier==1 and {"radar","circuit-network","ei-electronic-parts"}
            or {config.names[1],"ei-advanced-computer-age-tech","ei-high-energy-crystal"},
            tier==1 and "electricity-age" or "advanced-computer-age",
            {{type="unlock-recipe",recipe=name}},20,name),
    })
end
for _,branch in ipairs(config.branches) do
    for level=1,3 do
        local name="ei-radar-"..branch.."-"..level
        local prerequisites={level==1 and config.names[1] or "ei-radar-"..branch.."-"..(level-1)}
        prerequisites[#prerequisites+1]=level==1 and "ei-computer-age" or level==2 and config.names[2] or "ei-quantum-age"
        local tech=technology(name,prerequisites,({"computer-age","advanced-computer-age","quantum-age"})[level],
            {{type="nothing",effect_description={"sweeping-radar.research-"..branch,
                tostring(branch=="range" and config.range_bonus[level+1] or branch=="capacity"
                    and (config.rate_bonus[level+1]-1)*100 or (1-config.energy_bonus[level+1])*100)}}},
            level==3 and 30 or 20,config.names[level==1 and 1 or 2])
        tech.localised_name={"sweeping-radar.research-name-"..branch,tostring(level)}
        data:extend({tech})
    end
end
