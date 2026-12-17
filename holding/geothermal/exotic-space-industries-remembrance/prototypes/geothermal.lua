--==============================================================================
-- ESIR FILE MAP
-- owns: geothermal crafting group, native machines, fluids, recipes and finite research
-- loaded_by: data.lua, data-final-fixes.lua
-- cadence: data and final prototype passes
-- forwarded_events: finalize, finalize_recycling
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: prototype startup
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
-- Public catalogue and native machinery. Donor graphics remain development art until asset acceptance.
local config=require("lib/geothermal-config")
local lib=require("lib/lib")
local science=require("lib/data").science
local prefix="ei-geothermal-"
for _,name in ipairs{"geological-rumble","mantle-pulse"} do
    data:extend{{type="sound",name=prefix..name,filename=ei_sounds_7_path.."geothermal/"..name..".ogg",
        volume=0.45,category="environment",audible_distance_modifier=0.65,
        aggregation={max_count=2,remove=true,count_already_playing=true,priority="closest"}}}
end
local function item(name,group,order,icon)
    local p=table.deepcopy(data.raw.item[icon or "steel-plate"])
    p.name=prefix..name;p.subgroup=prefix..group;p.order=order;p.stack_size=100
    p.localised_name={"item-name."..p.name};p.localised_description=nil
    p.place_result=nil;p.fuel_category=nil;p.fuel_value=nil;p.burnt_result=nil
    data:extend{p};return p
end
local function ingredient(name,amount,kind) return {type=kind or "item",name=name,amount=amount} end
local function recipe(name,group,order,inputs,outputs,category,time)
    data:extend{{type="recipe",name=prefix..name,categories={category or "crafting"},enabled=false,
        subgroup=prefix..group,order=order,energy_required=time or 5,ingredients=inputs,
        results=outputs or {ingredient(prefix..name,1)},allow_productivity=false,maximum_productivity=0,
        allow_quality=false,auto_recycle=false,allow_decomposition=false,
        icon="__base__/graphics/icons/heat-boiler.png",icon_size=64,
        localised_name=outputs and {"recipe-name."..prefix..name} or nil}}
end
local function fluid(name,group,order,capacity,temperature,color)
    data:extend{{type="fluid",name=prefix..name,subgroup=prefix..group,order=order,
        icon="__base__/graphics/icons/fluid/steam.png",icon_size=64,default_temperature=25,
        max_temperature=temperature,heat_capacity=capacity,base_color=color,flow_color=color,
        auto_barrel=false,localised_name={"fluid-name."..prefix..name}}}
end
data:extend{{type="item-group",name="ei-geothermal",order="c-c",inventory_order="c-c",
    icon=ei_graphics_7_path.."graphics/other/geothermal-group.png",icon_size=128}}
for i,name in ipairs(config.subgroups) do
    data:extend{{type="item-subgroup",name=prefix..name,group="ei-geothermal",order=string.format("%02d",i)}}
end
for _,name in ipairs{"exchange","drilling","survey","service","deep","cultivation","sterilization"} do
    data:extend{{type="recipe-category",name=prefix..name}}
end
data:extend{{type="autoplace-control",name="ei-geothermal",category="resource",richness=true,order="z-geothermal",
    localised_name={"autoplace-control-names.ei-geothermal"}}}

local materials={
    {"basic-casing","construction","a-1",{{"ei-steel-mechanical-parts",4},{"ei-ceramic",2}}},
    {"reinforced-casing","construction","a-2",{{prefix.."basic-casing",1},{"ei-carbon-structure",2},{"ei-ceramic",4}}},
    {"refractory-casing","construction","a-3",{{prefix.."reinforced-casing",1},{"ei-clean-plating",4},{"ei-carbon-structure",4}}},
    {"abyssal-casing","construction","a-4",{{prefix.."refractory-casing",1},{"ei-exotic-matter-up",2},{"ei-clean-plating",8}}},
    {"cutting-head","construction","b",{{"ei-steel-mechanical-parts",2},{"ei-ceramic",2}}},
    {"service-pack","service","b",{{"ei-steel-mechanical-parts",2},{"ei-ceramic",1}}},
    {"containment-membrane","containment","d",{{"ei-carbon-structure",4},{"ei-clean-plating",2},{"ei-cryodust",2}}},
    {"stimulation-pack","construction","c",{{"explosives",10},{prefix.."reinforced-casing",2}}},
    {"deep-completion","construction","d",{{prefix.."refractory-casing",10},{prefix.."containment-membrane",5}}},
    {"bore-cap","construction","e",{{prefix.."basic-casing",2},{"ei-steel-mechanical-parts",5}}},
    {"rescue-tool","containment","e",{{prefix.."containment-membrane",1},{"ei-advanced-motor",1}}},
    {"emergency-purge","containment","a",{{"ei-ceramic",5},{"ei-cryodust",2}}},
}
for _,row in ipairs(materials) do
    item(row[1],row[2],row[3]);local inputs={}
    for _,v in ipairs(row[4]) do inputs[#inputs+1]=ingredient(v[1],v[2]) end
    recipe(row[1],row[2],row[3],inputs)
end
data.raw.recipe[prefix.."emergency-purge"].ingredients={ingredient("ei-ceramic",5),ingredient(prefix.."sterilant",50,"fluid")}
data.raw.recipe[prefix.."emergency-purge"].categories={"chemistry"}
for _,row in ipairs{
    {"core-sample","exploration","z"},{"dormant-sample","biotechnology","a"},
    {"live-mantle-material","biotechnology","b"},
    {"inert-mantle-biomass","biotechnology","c"},{"imprint-gel","biotechnology","d"},
    {"breach-residue","deep","z"},
} do item(row[1],row[2],row[3]) end
for _,metal in ipairs{"iron","copper","sulfur","gold"} do item(metal.."-concentrate","processing","d-"..metal) end
for _,name in ipairs{"survey-token","drill-receipt"} do
    local p=item(name,"exploration","z");p.hidden=true;p.hidden_in_factoriopedia=true;p.stack_size=1
    p.localised_name={"technology-name.ei-geothermal-"..(name=="survey-token" and "geophysical-surveying" or "exploratory-boring")}
end
fluid("brine","processing","a-1","4kJ",600,{0.48,0.35,0.16})
fluid("hot-brine","processing","a-2","4kJ",600,{0.90,0.40,0.10})
fluid("treatment-compound","service","a","200J",100,{0.6,0.35,0.2})
fluid("binary-working-fluid","processing","b-1","4kJ",250,{0.4,0.7,0.8})
fluid("energized-working-fluid","processing","b-2","4kJ",250,{0.9,0.7,0.3})
fluid("sealed-working-fluid","processing","b-3","4kJ",600,{0.65,0.7,0.7})
fluid("hot-sealed-fluid","processing","b-4","4kJ",600,{0.9,0.55,0.2})
fluid("thermal-carrier","deep","a-1","10kJ",1200,{0.5,0.45,0.35})
fluid("hot-thermal-carrier","deep","a-2","10kJ",1200,{1,0.7,0.35})
fluid("anomalous-carrier","deep","b-1","20kJ",2500,{0.2,0.1,0.3})
fluid("anomalous-fluid","deep","b-2","20kJ",2500,{0.65,0.35,0.9})
fluid("purified-anomalous-fluid","deep","b-3","20kJ",2500,{0.85,0.65,1})
fluid("spent-anomalous-fluid","deep","b-4","20kJ",2500,{0.3,0.25,0.4})
fluid("sterilant","containment","b","200J",100,{0.75,0.9,0.95})

local quality_speed={}
for name,q in pairs(data.raw.quality or {}) do quality_speed[name]=1+math.min(0.2,(q.level or 0)*0.05) end
local function box(kind,position,direction,filter,id)
    return {volume=2000,production_type=kind,filter=filter,pipe_covers=pipecoverspictures(),
        pipe_connections=id and {{connection_type="linked",linked_connection_id=id,flow_direction=kind,hide_connection_info=true}}
        or {{position=position,direction=direction,flow_direction=kind}}}
end
local function machine(name,group,order,size,category)
    local p=table.deepcopy(data.raw["assembling-machine"]["assembling-machine-2"])
    p.name=prefix..name;p.localised_name={"entity-name."..p.name};p.localised_description={"entity-description."..p.name}
    p.minable={mining_time=1,result=p.name};p.next_upgrade=nil;p.fast_replaceable_group=nil
    p.subgroup=prefix..group;p.order=order;p.max_health=600;p.module_slots=0;p.allowed_effects={}
    p.effect_receiver={uses_module_effects=false,uses_beacon_effects=false,uses_surface_effects=false}
    p.crafting_categories={prefix..(category or "service")};p.crafting_speed=1
    p.crafting_speed_quality_multiplier={};for q in pairs(data.raw.quality or {}) do p.crafting_speed_quality_multiplier[q]=1 end
    p.quality_affects_energy_usage=false;p.quality_affects_module_slots=false
    p.collision_box={{-size/2+0.2,-size/2+0.2},{size/2-0.2,size/2-0.2}}
    p.selection_box={{-size/2,-size/2},{size/2,size/2}}
    p.energy_usage="100kW";p.energy_source={type="electric",usage_priority="secondary-input",emissions_per_minute={pollution=0.2}}
    p.fluid_boxes_off_when_no_fluid_recipe=false
    local side=size==2 and 0.5 or 1
    p.fluid_boxes={box("input",{-side,-size/2+0.5},defines.direction.north),
        box("output",{-side,size/2-0.5},defines.direction.south),
        box("input",{side,-size/2+0.5},defines.direction.north),
        box("output",{side,size/2-0.5},defines.direction.south)}
    p.heating_energy="10kW"
    data:extend{p};local it=item(name,group,order,"assembling-machine-2");it.place_result=p.name;it.stack_size=10
    recipe(name,group,order,{ingredient("ei-steel-mechanical-parts",size*4),ingredient("ei-ceramic",size*2),ingredient("electronic-circuit",size*2)})
    return p
end
local survey=machine("survey-station","exploration","a",3,"survey")
data.raw.recipe[prefix.."survey-station"].ingredients={ingredient("ei-steel-mechanical-parts",12),ingredient("ei-copper-mechanical-parts",6),ingredient("ei-ceramic",6)}
survey.energy_source={type="fluid",burns_fluid=true,scale_fluid_usage=true,
    fluid_box=box("input",{0,-1},defines.direction.north,"ei-drill-fluid")}
survey.energy_usage="2MW";survey.fluid_boxes=nil;survey.fixed_recipe=prefix.."survey"
recipe("survey","exploration","z",{ingredient(prefix.."survey-token",1)},{},prefix.."survey",60)
data.raw.recipe[prefix.."survey"].enabled=true;data.raw.recipe[prefix.."survey"].hidden=true
data.raw.recipe[prefix.."survey"].hidden_in_factoriopedia=true
data.raw.recipe[prefix.."survey"].localised_name={"ei-geothermal.survey"}
for name,r in pairs(config.rigs) do
    local p=machine(name:sub(#prefix+1),"exploration","b-"..r.tier,r.size,"drilling")
    -- Copy native tall visibility to the worker so fixed and moving layers fade together.
    p.tall=true
    if r.tier==1 then data.raw.recipe[name].ingredients={ingredient("ei-steel-mechanical-parts",40),ingredient("ei-copper-mechanical-parts",20),ingredient("ei-ceramic",20)} end
    -- The public supply magazine is disabled. The native worker receives exactly one
    -- casing/head pair, so no second craft can consume materials beyond a stop.
    local supply=prefix.."supplies-"..r.tier
    recipe("supplies-"..r.tier,"exploration","z",{ingredient(prefix..r.casing.."-casing",100),ingredient(prefix.."cutting-head",100),ingredient("ei-drill-fluid",1,"fluid")}, {ingredient(prefix.."core-sample",1)},prefix.."drilling",1)
    data.raw.recipe[supply].enabled=true;data.raw.recipe[supply].hidden=true;data.raw.recipe[supply].hidden_in_factoriopedia=true
    data.raw.recipe[supply].localised_name={"ei-geothermal-ui.drill-supplies"}
    data.raw.recipe[supply].localised_description={"ei-geothermal-ui.drill-supplies-description"}
    p.fixed_recipe=supply;p.energy_usage="1W"
    p.fluid_boxes={box("input",{0,-r.size/2+0.5},defines.direction.north,"ei-drill-fluid")}
    p.fluid_boxes[1].pipe_connections[2]={connection_type="linked",linked_connection_id=1,flow_direction="output",hide_connection_info=true}
    local worker=table.deepcopy(p);worker.name=name.."-worker";worker.minable=nil;worker.hidden=true;worker.hidden_in_factoriopedia=true
    worker.selectable_in_game=false;worker.flags={"not-on-map","not-blueprintable","not-deconstructable","not-flammable","not-upgradable"}
    worker.collision_mask={layers={}};worker.selection_box={{0,0},{0,0}};worker.fixed_recipe=nil;worker.fluid_boxes=nil
    worker.crafting_speed_quality_multiplier=table.deepcopy(quality_speed)
    worker.graphics_set={animation=util.empty_sprite()};worker.working_sound=nil;worker.corpse=nil;worker.dying_explosion=nil
    worker.energy_source={type="fluid",burns_fluid=true,scale_fluid_usage=true,fluid_box=box("input",nil,nil,"ei-drill-fluid",1)}
    worker.energy_usage=tostring(r.fluid_rate).."MW"
    data:extend{worker}
    for index,resistance in ipairs{1,1.5,2,3} do
        local key="drill-"..r.tier.."-"..index
        recipe(key,"exploration","z",{ingredient(prefix..r.casing.."-casing",1),ingredient(prefix.."cutting-head",1)},
            {ingredient(prefix.."drill-receipt",1)},prefix.."drilling",r.seconds*resistance)
        local drill=data.raw.recipe[prefix..key];drill.enabled=true;drill.hidden=true;drill.hidden_in_factoriopedia=true
        drill.localised_name={"technology-name.ei-geothermal-exploratory-boring"}
    end
end
for _,row in ipairs{
    {"production-wellhead","construction","f-1",3,"service"},
    {"reinjection-wellhead","construction","f-2",3,"service"},
    {"sealed-loop-head","construction","f-3",3,"service"},
    {"exchanger","power","a",5,"exchange"},{"service-skid","service","c",3,"service"},
    {"relief-stack","service","d-1",3,"service"},{"vent-collector","service","d-2",3,"service"},
    {"quench-assembly","service","e",5,"exchange"},
    {"anomalous-separator","deep","c",7,"deep"},
    {"cultivation-vessel","biotechnology","a",5,"cultivation"},
    {"containment-pylon","containment","c-1",2,"service"},
} do machine(row[1],row[2],row[3],row[4],row[5]) end
-- blueprint-ref: .codex/esir/blueprints/geothermal.md#conservation
-- Retain stable local storage indices while exposing each body's actual circuits.
for name,ports in pairs{
    ["production-wellhead"]={[1]=true,[2]=true},
    ["reinjection-wellhead"]={[1]=true},
    ["sealed-loop-head"]={[1]=true,[2]=true},
    ["service-skid"]={[1]=true,[3]=true},
    ["relief-stack"]={},["vent-collector"]={[2]=true},
    ["quench-assembly"]={[1]=true,[2]=true},["containment-pylon"]={},
    ["anomalous-separator"]={[1]=true,[2]=true,[3]=true},
    ["cultivation-vessel"]={[1]=true},
} do
    for index,fluid_box in ipairs(data.raw["assembling-machine"][prefix..name].fluid_boxes) do
        if not ports[index] then fluid_box.pipe_connections={} end
    end
end
data.raw["assembling-machine"][prefix.."service-skid"].fixed_recipe=prefix.."service-stock"
recipe("service-stock","service","z",{ingredient(prefix.."service-pack",100),ingredient(prefix.."containment-membrane",100),ingredient(prefix.."treatment-compound",1000,"fluid"),ingredient(prefix.."sterilant",1000,"fluid")},
    {ingredient(prefix.."iron-concentrate",1),ingredient(prefix.."copper-concentrate",1),ingredient(prefix.."sulfur-concentrate",1),ingredient(prefix.."gold-concentrate",1)},prefix.."service",1)
data.raw.recipe[prefix.."service-stock"].enabled=true;data.raw.recipe[prefix.."service-stock"].hidden=true
data.raw.recipe[prefix.."service-stock"].localised_name={"entity-name.ei-geothermal-service-skid"}
data.raw.recipe[prefix.."service-stock"].hidden_in_factoriopedia=true
-- The quench circuit has fixed native port roles; its script owns reservoir heat
-- and accepted transfers, so the stock recipe is never allowed to craft.
data.raw["assembling-machine"][prefix.."quench-assembly"].fixed_recipe=prefix.."quench-stock"
recipe("quench-stock","service","z",{ingredient("water",100,"fluid")},
    {{type="fluid",name="steam",amount=100,temperature=165}},prefix.."exchange",1)
data.raw.recipe[prefix.."quench-stock"].enabled=true;data.raw.recipe[prefix.."quench-stock"].hidden=true
data.raw.recipe[prefix.."quench-stock"].localised_name={"entity-name.ei-geothermal-quench-assembly"}
data.raw.recipe[prefix.."quench-stock"].hidden_in_factoriopedia=true

local function generator(name,group,order,input,output,temperature,efficiency,ratio,power)
    local p=table.deepcopy(data.raw.generator["steam-turbine"])
    p.name=prefix..name;p.localised_name={"entity-name."..p.name};p.minable={mining_time=1,result=p.name}
    p.subgroup=prefix..group;p.order=order;p.effectivity=efficiency;p.maximum_temperature=temperature
    p.minimum_input_temperature=input=="energized-working-fluid" and 125 or temperature;p.maximum_input_temperature=temperature
    p.fluid_usage_per_tick=input=="steam" and 10 or 1;p.max_power_output=power
    p.burns_fluid=false;p.scale_fluid_usage=true;p.fast_replaceable_group=nil;p.next_upgrade=nil
    local width,height=name=="binary-turbine" and 7 or name=="anomalous-converter" and 7 or 5,name=="binary-turbine" and 5 or name=="anomalous-converter" and 7 or 3
    p.collision_box={{-width/2+0.2,-height/2+0.2},{width/2-0.2,height/2-0.2}};p.selection_box={{-width/2,-height/2},{width/2,height/2}}
    p.fluid_box=box("input",{0,-height/2+0.5},defines.direction.north,prefix..input)
    if input=="steam" then p.fluid_box.filter="steam" end
    p.output_fluid_box=box("output",{0,height/2-0.5},defines.direction.south,output=="water" and "water" or prefix..output)
    p.spent_fluid={name=p.output_fluid_box.filter,amount=ratio,temperature=output=="water" and data.raw.fluid.water.default_temperature or 25}
    data:extend{p};local it=item(name,group,order,"steam-turbine");it.place_result=p.name;it.stack_size=10
    recipe(name,group,order,{ingredient("ei-steel-mechanical-parts",40),ingredient("ei-advanced-motor",4),ingredient("ei-ceramic",20)})
end
generator("binary-turbine","power","b","energized-working-fluid","binary-working-fluid",250,0.55,1,"30MW")
generator("condensing-turbine","power","c","steam","water",165,1,0.98,"12MW")
generator("anomalous-converter","deep","d","purified-anomalous-fluid","spent-anomalous-fluid",2000,0.55,1,"400MW")

local heat=table.deepcopy(data.raw["heat-pipe"]["heat-pipe"])
heat.name=prefix.."heat-export-head";heat.minable={mining_time=1,result=heat.name};heat.subgroup=prefix.."power";heat.order="d"
heat.localised_name={"entity-name."..heat.name};heat.max_health=900;heat.heat_buffer.specific_heat="10MJ";heat.heat_buffer.max_transfer="1GW"
heat.heat_buffer.max_temperature=1000;heat.collision_box={{-1.3,-1.3},{1.3,1.3}};heat.selection_box={{-1.5,-1.5},{1.5,1.5}}
heat.heat_buffer.connections={{position={0,-1},direction=defines.direction.north},{position={1,0},direction=defines.direction.east},
    {position={0,1},direction=defines.direction.south},{position={-1,0},direction=defines.direction.west}}
data:extend{heat};item("heat-export-head","power","d","heat-pipe").place_result=heat.name
recipe("heat-export-head","power","d",{ingredient(prefix.."refractory-casing",10),ingredient("heat-pipe",10),ingredient("ei-clean-plating",10)})
local barrier=table.deepcopy(data.raw.wall["stone-wall"])
barrier.name=prefix.."sterile-barrier";barrier.localised_name={"entity-name."..barrier.name};barrier.minable={mining_time=0.2,result=barrier.name}
barrier.subgroup=prefix.."containment";barrier.order="c-2";barrier.max_health=1000;barrier.next_upgrade=nil
data:extend{barrier};item("sterile-barrier","containment","c-2","stone-wall").place_result=barrier.name
recipe("sterile-barrier","containment","c-2",{ingredient("stone-wall",1),ingredient(prefix.."containment-membrane",1)})
local turret=table.deepcopy(data.raw["fluid-turret"]["flamethrower-turret"])
turret.name=prefix.."purge-turret";turret.localised_name={"entity-name."..turret.name};turret.minable={mining_time=1,result=turret.name}
turret.subgroup=prefix.."containment";turret.order="c-3";turret.attack_parameters.fluids={{type=prefix.."sterilant",damage_modifier=4}}
turret.attack_parameters.range=18;turret.attack_parameters.min_range=2;turret.next_upgrade=nil
-- blueprint-ref: .codex/esir/blueprints/geothermal.md#purge-presentation
local purge_area_factor=(config.purge_radius/config.purge_reference_radius)^2
turret.attack_parameters.fluid_consumption=config.purge_reference_fluid_consumption*purge_area_factor
turret.localised_description={"entity-description."..turret.name,tostring(config.purge_radius*2),tostring(purge_area_factor),tostring(config.sterile_ticks/3600)}
local purge_stream=table.deepcopy(data.raw.stream["flamethrower-fire-stream"])
purge_stream.name=prefix.."sterilant-stream";purge_stream.smoke_sources=nil
-- Cocoons and blight share occupied ground with machinery and have no physical
-- collision layers. Native area hits must include those hostile targets.
purge_stream.action={{type="area",radius=config.purge_radius,force="enemy",ignore_collision_condition=true,action_delivery={type="instant",target_effects={
    {type="script",effect_id=config.sterilize_effect},
    {type="damage",damage={amount=3,type="fire"},apply_damage_to_trees=false},
}}},{type="direct",action_delivery={type="instant",target_effects={
    {type="script",effect_id=config.ground_impact_effect},
}}}}
purge_stream.spine_animation.tint={r=0.65,g=0.95,b=1,a=0.6}
purge_stream.particle.tint={r=0.65,g=0.95,b=1,a=0.6}
-- Match the native overlay recoloring used by ESIR's fuel streams: multiplying
-- cyan into the donor's orange pixels still leaves a misleading gold flame.
purge_stream.spine_animation.tint_as_overlay=true
purge_stream.particle.tint_as_overlay=true
turret.attack_parameters.ammo_type.action.action_delivery.stream=purge_stream.name
data:extend{purge_stream}
data:extend{turret};item("purge-turret","containment","c-3","flamethrower-turret").place_result=turret.name
recipe("purge-turret","containment","c-3",{ingredient("flamethrower-turret",1),ingredient("ei-clean-plating",10),ingredient(prefix.."containment-membrane",4)})

data:extend{{type="electric-energy-interface",name=config.legacy_pump_helper,hidden=true,hidden_in_factoriopedia=true,
    icon=ei_graphics_7_path.."graphics/other/geothermal-group.png",icon_size=128,
    localised_name={"item-group-name.ei-geothermal"},
    flags={"not-on-map","not-blueprintable","not-deconstructable","not-flammable","not-upgradable"},
    collision_mask={layers={}},collision_box={{0,0},{0,0}},selection_box={{0,0},{0,0}},selectable_in_game=false,
    -- Supports 150% of a standard 720 MW seam through the bounded two-second
    -- accounting interval. Actual pumping still debits 2% of accepted heat.
    energy_source={type="electric",buffer_capacity="50MJ",usage_priority="secondary-input",input_flow_limit="50MW",output_flow_limit="0W"},
    energy_production="0W",energy_usage="0W",picture=util.empty_sprite()}}
for kind,name in pairs(config.pump_helpers) do
    local pump=table.deepcopy(data.raw["electric-energy-interface"][config.legacy_pump_helper])
    pump.name=name;pump.localised_name={"entity-name."..prefix..kind}
    data:extend{pump}
end
local circuit=table.deepcopy(data.raw["constant-combinator"]["constant-combinator"])
local terminal=table.deepcopy(circuit)
terminal.name=prefix.."circuit-terminal";terminal.localised_name={"entity-name."..terminal.name}
terminal.hidden=true;terminal.hidden_in_factoriopedia=true;terminal.minable=nil;terminal.next_upgrade=nil
terminal.flags={"not-on-map","not-blueprintable","not-deconstructable","not-flammable","not-upgradable"}
terminal.collision_mask={layers={}};terminal.collision_box={{0,0},{0,0}};terminal.selection_box={{-0.3,-0.3},{0.3,0.3}}
terminal.subgroup=prefix.."power";terminal.order="z-terminal"
data:extend{terminal}
circuit.name=prefix.."circuit-interface";circuit.hidden=true;circuit.hidden_in_factoriopedia=true;circuit.minable=nil
circuit.flags={"not-on-map","not-blueprintable","not-deconstructable","not-flammable","not-upgradable"}
circuit.collision_mask={layers={}};circuit.selectable_in_game=false;circuit.selection_box={{0,0},{0,0}}
circuit.sprites={north=util.empty_sprite(),east=util.empty_sprite(),south=util.empty_sprite(),west=util.empty_sprite()}
data:extend{circuit}
local marker=table.deepcopy(data.raw["simple-entity"]["big-rock"])
marker.type="simple-entity-with-owner";marker.name=prefix.."bore-site";marker.hidden=true;marker.hidden_in_factoriopedia=false
marker.localised_name={"entity-name."..marker.name};marker.minable=nil;marker.max_health=500
marker.collision_mask={layers={}};marker.collision_box={{-0.3,-0.3},{0.3,0.3}};marker.selection_box={{-0.5,-0.5},{0.5,0.5}}
marker.flags={"placeable-neutral","not-blueprintable","not-deconstructable"};marker.count_as_rock_for_filtered_deconstruction=false
data:extend{marker}
local clue=table.deepcopy(marker)
clue.name=prefix.."thermal-anomaly";clue.localised_name={"entity-name."..clue.name}
clue.selectable_in_game=false;clue.hidden_in_factoriopedia=true;clue.selection_box={{0,0},{0,0}}
data:extend{clue}

recipe("treatment-compound","service","a",{ingredient("sulfuric-acid",10,"fluid"),ingredient("water",100,"fluid"),ingredient("ei-ceramic",1)},
    {ingredient(prefix.."treatment-compound",100,"fluid")},"chemistry",5)
recipe("binary-working-fluid","processing","b-1",{ingredient("lubricant",20,"fluid"),ingredient("water",100,"fluid")},
    {ingredient(prefix.."binary-working-fluid",100,"fluid")},"chemistry",10)
recipe("sealed-working-fluid","processing","b-3",{ingredient("lubricant",20,"fluid"),ingredient("water",100,"fluid"),ingredient("ei-carbon",5)},
    {ingredient(prefix.."sealed-working-fluid",100,"fluid")},"chemistry",10)
recipe("thermal-carrier","deep","a-1",{ingredient("water",100,"fluid"),ingredient("ei-clean-plating",1)},
    {ingredient(prefix.."thermal-carrier",100,"fluid")},"chemistry",10)
recipe("anomalous-carrier","deep","b-1",{ingredient(prefix.."thermal-carrier",100,"fluid"),ingredient("ei-exotic-matter-down",1)},
    {ingredient(prefix.."anomalous-carrier",100,"fluid")},"chemistry",10)
recipe("sterilant","containment","b",{ingredient("sulfuric-acid",20,"fluid"),ingredient("water",100,"fluid"),ingredient("ei-cryodust",1)},
    {ingredient(prefix.."sterilant",100,"fluid")},"chemistry",10)
-- Amounts below are placeholders only until finalize() derives enthalpy from final fluids.
for _,row in ipairs{{"brine-to-steam","hot-brine","brine",300,"processing"},{"sealed-to-steam","hot-sealed-fluid","sealed-working-fluid",400,"processing"},{"intrusion-to-steam","hot-thermal-carrier","thermal-carrier",1000,"deep"}} do
    recipe(row[1],row[5],"f-"..row[1],{ingredient(prefix..row[2],100,"fluid"),ingredient("water",100,"fluid")},
        {{type="fluid",name=prefix..row[3],amount=100,temperature=25},{type="fluid",name="steam",amount=100,temperature=165}},prefix.."exchange",1)
    data.raw.recipe[prefix..row[1]].ingredients[1].minimum_temperature=row[4]
end
recipe("binary-heating","processing","f-binary",{ingredient(prefix.."hot-brine",100,"fluid"),ingredient(prefix.."binary-working-fluid",100,"fluid")},
    {{type="fluid",name=prefix.."brine",amount=100,temperature=25},{type="fluid",name=prefix.."energized-working-fluid",amount=100,temperature=250}},prefix.."exchange",1)
data.raw.recipe[prefix.."binary-heating"].ingredients[1].minimum_temperature=300
recipe("low-temperature-binary-heating","processing","f-binary-low",{ingredient(prefix.."hot-brine",100,"fluid"),ingredient(prefix.."binary-working-fluid",100,"fluid")},
    {{type="fluid",name=prefix.."brine",amount=100,temperature=25},{type="fluid",name=prefix.."energized-working-fluid",amount=100,temperature=125}},prefix.."exchange",1)
data.raw.recipe[prefix.."low-temperature-binary-heating"].ingredients[1].minimum_temperature=150
data.raw.recipe[prefix.."low-temperature-binary-heating"].ingredients[1].maximum_temperature=150
recipe("anomalous-separation","deep","e-1",{ingredient(prefix.."anomalous-fluid",100,"fluid")},
    {{type="fluid",name=prefix.."purified-anomalous-fluid",amount=100,temperature=2000}},prefix.."deep",1)
data.raw.recipe[prefix.."anomalous-separation"].ingredients[1].minimum_temperature=2000
recipe("anomalous-purification","deep","e-2",{ingredient(prefix.."spent-anomalous-fluid",100,"fluid"),ingredient(prefix.."sterilant",1,"fluid")},
    {ingredient(prefix.."anomalous-carrier",100,"fluid"),ingredient(prefix.."breach-residue",1)},prefix.."deep",2)
recipe("residue-treatment","deep","e-3",{ingredient(prefix.."breach-residue",10),ingredient(prefix.."sterilant",20,"fluid")},
    {ingredient("stone",5)},"chemistry",10)
for _,metal in ipairs{"iron","copper","sulfur","gold"} do
    local output=metal=="sulfur" and "sulfur" or "ei-"..metal.."-chunk"
    recipe(metal.."-recovery","processing","e-"..metal,{ingredient(prefix..metal.."-concentrate",1),ingredient("water",10,"fluid")},
        {ingredient(output,2)},"chemistry",5)
end
recipe("sample-analysis","biotechnology","a-1",{ingredient(prefix.."dormant-sample",1),ingredient(prefix.."sterilant",10,"fluid")},
    {ingredient(prefix.."inert-mantle-biomass",1)},"chemistry",10)
recipe("cultivation","biotechnology","b",{ingredient("ei-carbon-structure",2),ingredient("ei-ceramic",2),ingredient(prefix.."sterilant",10,"fluid")},
    {ingredient(prefix.."live-mantle-material",1)},prefix.."cultivation",30)
recipe("biomass-sterilization","biotechnology","c",{ingredient(prefix.."live-mantle-material",1),ingredient(prefix.."sterilant",10,"fluid")},
    {ingredient(prefix.."inert-mantle-biomass",1)},"chemistry",5)
recipe("imprint-gel","biotechnology","d",{ingredient(prefix.."inert-mantle-biomass",2),ingredient("ei-exotic-matter-up",1),ingredient("lubricant",10,"fluid")},
    {ingredient(prefix.."imprint-gel",1)},"chemistry",10)
recipe("improved-membrane","biotechnology","e",{ingredient(prefix.."imprint-gel",1),ingredient(prefix.."containment-membrane",1)},
    {ingredient(prefix.."containment-membrane",3)},"crafting",5)
recipe("imprinted-service-pack","biotechnology","f",{ingredient(prefix.."imprint-gel",1),ingredient(prefix.."service-pack",1)},
    {ingredient(prefix.."service-pack",4)},"crafting",5)

for index,row in ipairs(config.technologies) do
    local art=ei_graphics_7_path.."graphics/techs/geothermal/"
    local p={type="technology",name=prefix..row.id,age=row.age,localised_description={"technology-description."..prefix..row.id},
        icons={{icon=art.."geothermal-"..row.id..".png",icon_size=512,icon_mipmaps=5,scale=128/512},
            {icon=art.."symbol-"..config.technology_symbols[index]..".png",icon_size=128,icon_mipmaps=3,scale=56/128,shift={36,36},floating=true}},
        order=string.format("g-%02d",index),prerequisites={},effects={},
        unit={count=100,time=config.age_times[row.age],ingredients=table.deepcopy(assert(science[row.age],row.age))}}
    for _,id in ipairs(row.requires) do p.prerequisites[#p.prerequisites+1]=id:sub(1,3)=="ei-" and id or prefix..id end
    for _,id in ipairs(row.unlocks) do p.effects[#p.effects+1]={type="unlock-recipe",recipe=prefix..id} end
    data:extend{p}
end

-- Later hardware requires the existing age's structural materials; the branch
-- adds no parallel motor, electronics or exotic-matter economy.
for name,rows in pairs{
    ["advanced-boring-rig"]={{prefix.."boring-rig",1},{"ei-advanced-motor",12},{"ei-carbon-structure",30},{prefix.."reinforced-casing",8}},
    ["thermal-lance-rig"]={{prefix.."advanced-boring-rig",1},{"ei-clean-plating",80},{"ei-carbon-structure",60},{prefix.."refractory-casing",12}},
    ["abyssal-boring-rig"]={{prefix.."thermal-lance-rig",1},{"ei-exotic-matter-up",40},{"ei-clean-plating",120},{prefix.."abyssal-casing",16}},
    ["sealed-loop-head"]={{prefix.."production-wellhead",1},{prefix.."reinforced-casing",12},{"ei-carbon-structure",20}},
    ["quench-assembly"]={{"ei-clean-plating",60},{"ei-advanced-motor",12},{"ei-cryodust",40},{prefix.."refractory-casing",8}},
    ["containment-pylon"]={{"ei-clean-plating",20},{"ei-carbon-structure",20},{prefix.."containment-membrane",4}},
    ["anomalous-separator"]={{"ei-clean-plating",80},{"ei-exotic-matter-down",20},{prefix.."abyssal-casing",8},{prefix.."containment-membrane",12}},
    ["anomalous-converter"]={{prefix.."binary-turbine",1},{"ei-clean-plating",100},{"ei-exotic-matter-up",30},{prefix.."containment-membrane",12}},
    ["cultivation-vessel"]={{"ei-clean-plating",60},{"ei-exotic-matter-down",10},{prefix.."containment-membrane",20},{"ei-ceramic",40}},
} do
    local inputs={};for _,row in ipairs(rows) do inputs[#inputs+1]=ingredient(row[1],row[2]) end
    data.raw.recipe[prefix..name].ingredients=inputs
end

local module={}
function module.finalize_recycling()
    -- ESIR generates recycling after the normal recipe pass. Keep receipts and
    -- finite geological products out of productivity/quality multiplication there too.
    for name,p in pairs(data.raw.recipe) do
        if name:sub(1,#prefix)==prefix then
            p.allow_productivity=false;p.maximum_productivity=0
            if name:find("%-recycling$") then
                p.allow_quality=false
                local source=name:sub(1,-11)
                local original=data.raw.item[source]
                if original and original.hidden then p.hidden=true;p.hidden_in_factoriopedia=true end
            end
        end
    end
end
data:extend{{type="custom-input",name="ei-geothermal-console",key_sequence="CONTROL + G",consuming="none"}}
for _,tool in ipairs{{"planning","nothing"},{"group","any-entity"}} do
    local selection={border_color={r=1,g=0.65,b=0.2},mode={tool[2]},cursor_box_type="entity"}
    if tool[1]=="group" then selection.entity_filters=table.deepcopy(config.public_entities);selection.mode={"any-entity","same-force"} end
    data:extend{{type="selection-tool",name=prefix..tool[1].."-tool",icon=ei_graphics_7_path.."graphics/other/geothermal-group.png",icon_size=128,
        stack_size=1,flags={"only-in-cursor"},hidden=true,hidden_in_factoriopedia=true,
        subgroup=prefix.."exploration",order="z-planning",select=selection,alt_select=table.deepcopy(selection)}}
end
-- blueprint-ref: .codex/esir/blueprints/geothermal.md#conservation
function module.finalize()
    require("prototypes/geothermal-graphics").apply()
    -- Network statistics render the helper's entity icon, even while its world
    -- sprite and Factoriopedia entry are hidden. Copy finished owner artwork.
    for kind,name in pairs(config.pump_helpers) do
        local owner=data.raw.item[prefix..kind]
        local pump=data.raw["electric-energy-interface"][name]
        pump.icon=owner.icon;pump.icon_size=owner.icon_size;pump.icon_mipmaps=owner.icon_mipmaps
        pump.icons=table.deepcopy(owner.icons)
    end
    -- Approved inventory sources use the normal 128/64/32 ESIR strip. Variant
    -- mineral identity is a separate native icon layer, never baked into the art.
    for _,name in ipairs{"basic-casing","reinforced-casing","refractory-casing","abyssal-casing","cutting-head","service-pack",
        "treatment-compound","binary-working-fluid","sterilant","containment-membrane","inert-mantle-biomass","imprint-gel","anomalous-fluid",
        "core-sample","deep-completion","bore-cap","rescue-tool","emergency-purge","dormant-sample","live-mantle-material",
        "breach-residue","brine","sealed-working-fluid","thermal-carrier"} do
        for _,kind in ipairs{"item","selection-tool","fluid","recipe"} do
            local p=data.raw[kind][prefix..name]
            if p then
                p.icon=ei_graphics_7_path.."graphics/items/geothermal-"..name..".png";p.icon_size=128;p.icon_mipmaps=3;p.icons=nil
                if kind=="item" or kind=="selection-tool" then p.pictures=nil end
            end
        end
    end
    -- Fluid families keep a shared silhouette. Native overlays distinguish heat,
    -- purification and return state without changing the underlying source art.
    local fluid_variants = {
        {name="hot-brine",source="brine",overlay="__base__/graphics/icons/fluid/steam.png",size=64},
        {name="energized-working-fluid",source="binary-working-fluid",overlay="__base__/graphics/icons/fluid/steam.png",size=64},
        {name="hot-sealed-fluid",source="sealed-working-fluid",overlay="__base__/graphics/icons/fluid/steam.png",size=64},
        {name="hot-thermal-carrier",source="thermal-carrier",overlay="__base__/graphics/icons/fluid/steam.png",size=64},
        {name="anomalous-carrier",source="anomalous-fluid",tint={r=0.65,g=0.65,b=0.8,a=1}},
        {name="purified-anomalous-fluid",source="anomalous-fluid",overlay=ei_graphics_7_path.."graphics/items/geothermal-sterilant.png",size=128,mipmaps=3},
        {name="spent-anomalous-fluid",source="anomalous-fluid",overlay=ei_graphics_7_path.."graphics/techs/geothermal/symbol-circulation.png",size=128,mipmaps=3},
    }
    for _,variant in ipairs(fluid_variants) do
        local base = ei_graphics_7_path.."graphics/items/geothermal-"..variant.source..".png"
        local icons = lib.make_icons(base,128,variant.overlay,variant.size,
            variant.size and 16/variant.size or nil,{8,8},nil,
            {base_mipmaps=3,base_scale=32/128,overlay_mipmaps=variant.mipmaps})
        icons[1].tint = variant.tint
        for _,kind in ipairs{"fluid","recipe"} do
            local prototype = data.raw[kind][prefix..variant.name]
            if prototype then
                prototype.icon=nil;prototype.icon_size=nil;prototype.icon_mipmaps=nil
                prototype.icons=table.deepcopy(icons)
            end
        end
    end
    local explosive = data.raw.item.explosives
    local explosive_icon = explosive.icon and {icon=explosive.icon,icon_size=explosive.icon_size,icon_mipmaps=explosive.icon_mipmaps} or explosive.icons[1]
    local explosive_size = explosive_icon.icon_size or explosive.icon_size or 64
    for _,kind in ipairs{"item","recipe"} do
        local prototype = data.raw[kind][prefix.."stimulation-pack"]
        prototype.icon=nil;prototype.icon_size=nil;prototype.icon_mipmaps=nil;prototype.pictures=nil
        prototype.icons=lib.make_icons(ei_graphics_7_path.."graphics/items/geothermal-reinforced-casing.png",128,
            explosive_icon.icon,explosive_size,16/explosive_size,{8,8},explosive_icon.tint,
            {base_mipmaps=3,base_scale=32/128,overlay_mipmaps=explosive_icon.icon_mipmaps})
    end
    for _,metal in ipairs{"iron","copper","sulfur","gold"} do
        local mineral=data.raw.item[metal=="sulfur" and "sulfur" or "ei-"..metal.."-chunk"]
        local overlay=mineral.icon and {icon=mineral.icon,icon_size=mineral.icon_size,icon_mipmaps=mineral.icon_mipmaps} or mineral.icons[1]
        local overlay_size=overlay.icon_size or mineral.icon_size or 64
        for _,name in ipairs{metal.."-concentrate",metal.."-recovery"} do
            local p=data.raw.item[prefix..name] or data.raw.recipe[prefix..name]
            p.icon=nil;p.icon_size=nil;p.icon_mipmaps=nil;p.pictures=nil
            p.icons=lib.make_icons(ei_graphics_7_path.."graphics/items/geothermal-hydrothermal-concentrate.png",128,
                overlay.icon,overlay_size,16/overlay_size,{8,8},overlay.tint,
                {base_mipmaps=3,base_scale=32/128,overlay_mipmaps=overlay.icon_mipmaps})
        end
    end
    for name,p in pairs(data.raw.item) do
        if name:sub(1,#prefix)==prefix and p.place_result then
            p.localised_name={"entity-name."..p.place_result};p.localised_description={"entity-description."..p.place_result}
        end
    end
    for _,kind in ipairs{"generator","heat-pipe","wall","fluid-turret"} do
        for name,p in pairs(data.raw[kind]) do if name:sub(1,#prefix)==prefix and not p.hidden then p.localised_description={"entity-description."..name} end end
    end
    -- Keep parameterized facts after the general placing-item/body locale pass.
    local purge_description={"entity-description."..turret.name,tostring(config.purge_radius*2),
        tostring((config.purge_radius/config.purge_reference_radius)^2),tostring(config.sterile_ticks/3600)}
    data.raw["fluid-turret"][turret.name].localised_description=purge_description
    data.raw.item[turret.name].localised_description=table.deepcopy(purge_description)
    local function joules(value)
        if type(value)=="number" then return value end
        local number,unit=value:match("([%d%.]+)(.*)")
        return tonumber(number)*(({J=1,kJ=1e3,MJ=1e6,GJ=1e9})[unit] or 1)
    end
    local steam=data.raw.fluid.steam
    local steam_energy=joules(steam.heat_capacity)*(165-steam.default_temperature)
    for _,row in ipairs{{"brine-to-steam","hot-brine",300},{"sealed-to-steam","hot-sealed-fluid",400},{"intrusion-to-steam","hot-thermal-carrier",1000}} do
        local source=data.raw.fluid[prefix..row[2]]
        local amount=100*joules(source.heat_capacity)*(row[3]-source.default_temperature)*config.transfer_efficiency/steam_energy
        local r=data.raw.recipe[prefix..row[1]];r.ingredients[2].amount=amount;r.results[2].amount=amount
        -- Bound source temperatures so mixed/hotter networks cannot silently change conversion accounting.
        r.ingredients[1].maximum_temperature=row[3]
    end
    local source=data.raw.fluid[prefix.."hot-brine"];local target=data.raw.fluid[prefix.."energized-working-fluid"]
    local amount=100*joules(source.heat_capacity)*(300-source.default_temperature)*config.transfer_efficiency/
        (joules(target.heat_capacity)*(250-target.default_temperature))
    local r=data.raw.recipe[prefix.."binary-heating"];r.ingredients[2].amount=amount;r.results[2].amount=amount
    r.ingredients[1].maximum_temperature=300
    local low=data.raw.recipe[prefix.."low-temperature-binary-heating"]
    local low_amount=100*joules(source.heat_capacity)*(150-source.default_temperature)*config.transfer_efficiency/(joules(target.heat_capacity)*(125-target.default_temperature))
    low.ingredients[2].amount=low_amount;low.results[2].amount=low_amount
    data.raw.recipe[prefix.."anomalous-separation"].ingredients[1].maximum_temperature=2000
    local fuel=joules(data.raw.fluid["ei-drill-fluid"].fuel_value)
    survey.energy_usage=tostring(fuel*2).."W"
    for name,rig in pairs(config.rigs) do data.raw["assembling-machine"][name.."-worker"].energy_usage=tostring(fuel*rig.fluid_rate).."W" end
    -- Restore just these capability edges after optional flattening; existing cost owners remain authoritative.
    for _,row in ipairs(config.technologies) do
        local p=data.raw.technology[prefix..row.id];p.prerequisites=p.prerequisites or {}
        for _,id in ipairs(row.requires) do
            local required=id:sub(1,3)=="ei-" and id or prefix..id;local found=false
            for _,existing in ipairs(p.prerequisites) do if existing==required then found=true;break end end
            if not found then p.prerequisites[#p.prerequisites+1]=required end
        end
    end
end
return module
