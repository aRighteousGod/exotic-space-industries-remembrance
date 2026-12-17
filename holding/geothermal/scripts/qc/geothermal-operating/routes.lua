-- Connected later-age plant. Researched checkpoints, completed bore depth and
-- imported startup media are preparation. Production, recipe conversion, return
-- circulation, native electricity and service consumption run unmodified.
local geothermal=require("scripts/control/geothermal")
local config=require("lib/geothermal-config")
local geology,wells=geothermal.geology,geothermal.wells
local prefix="ei-geothermal-"
local checks,f={},nil
local function check(name,passed,detail) checks[#checks+1]={name=name,passed=not not passed,detail=detail} end
-- Private diagnostics decorate the existing dispatchers without changing their
-- filters or replacing their behavior. Electric damage is already admitted by
-- ESIR's damage filter; all native deaths remain observable here.
for _,event_id in ipairs{defines.events.on_entity_damaged,defines.events.on_entity_died} do
    local previous=script.get_event_handler(event_id)
    local filters=script.get_event_filter(event_id)
    script.on_event(event_id,function(event)
        local entity=event.entity
        local identity=f and entity.valid and f.by_unit[entity.unit_number]
        if identity then
            local record={tick=event.tick,damage=event.damage_type and event.damage_type.name,
                force=event.force and event.force.name,amount=event.final_damage_amount,health=event.final_health}
            for _,key in ipairs{"cause","source"} do
                local source=event[key]
                if source and source.valid then record[key]={name=source.name,type=source.type,position=source.position} end
            end
            identity[event.name==defines.events.on_entity_died and "death" or "last_damage"]=record
        end
        if previous then previous(event) end
    end,filters)
end
local function make(name,x,y)
    local position={f.x+x,f.y+y}
    assert(f.surface.can_place_entity{name=name,position=position,force="player"},"Plant layout collision: "..name.." at "..x..","..y)
    local entity=assert(f.surface.create_entity{name=name,position=position,force="player",raise_built=true})
    f.construction[name]=(f.construction[name] or 0)+1
    f.entities[#f.entities+1]=entity
    local identity={name=name,position=entity.position,unit_number=entity.unit_number}
    f.identities[#f.entities]=identity
    if entity.unit_number then f.by_unit[entity.unit_number]=identity end
    return entity
end
local function port(entity,name)
    for index=1,entity.fluids_count do
        local filter=entity.get_fluid_filter(index)
        if filter and filter.name==name then return index end
    end
    error("Missing recipe port: "..entity.name.."/"..name)
end
local function endpoint(entity,index,near)
    local best,distance
    for _,connection in ipairs(entity.get_fluid_box_pipe_connections(index)) do
        if connection.target_position then
            local p={x=connection.target_position.x-f.x,y=connection.target_position.y-f.y}
            local d=near and (p.x-near.x)^2+(p.y-near.y)^2 or 0
            if not distance or d<distance then best,distance=p,d end
        end
    end
    if best then return best end
    error("No exterior port: "..entity.name.."/"..index)
end
local function pipe(x,y)
    local existing=f.surface.find_entity("pipe",{f.x+x,f.y+y})
    return existing or make("pipe",x,y)
end
local function route(points)
    local x,y=points[1].x or points[1][1],points[1].y or points[1][2]
    local first=pipe(x,y)
    for i=2,#points do
        local tx,ty=points[i].x or points[i][1],points[i].y or points[i][2]
        assert(x==tx or y==ty,"Diagonal fluid route")
        while x~=tx or y~=ty do
            x=x+(tx>x and 1 or tx<x and -1 or 0);y=y+(ty>y and 1 or ty<y and -1 or 0);pipe(x,y)
        end
    end
    return first
end
local function feed(entity,index,name,amount)
    if not entity.has_fluid_segment(index) then return end
    local accepted=entity.add_fluid_segment_fluid(index,{name=name,amount=amount,temperature=prototypes.fluid[name].default_temperature})
    f.imports[name]=(f.imports[name] or 0)+accepted
end
local function stock(entity,index)
    local fluid=entity.has_fluid_segment(index) and entity.get_fluid_segment_fluid(index) or entity.get_fluid(index)
    return fluid and fluid.amount or 0
end
local function makeup(entity,index,name)
    -- Leave native spent-fluid return capacity. Closed working fluid is only
    -- primed at startup; ordinary makeup replaces actual withdrawal/loss.
    if not entity.has_fluid_segment(index) then return end
    local room=entity.get_fluid_segment_capacity(index)*0.5-stock(entity,index)
    if room>0 then feed(entity,index,name,math.min(room,2000)) end
end
local function setup_heat()
    f.head=make(prefix.."heat-export-head",-20,20);f.record=assert(wells.from_entity(f.head))
    local bore=geology.state().bores[f.record.bore_id];assert(bore.field_id==f.field.id)
    bore.depth=f.field.layers[4].depth;bore.target=bore.depth;bore.casing=3;bore.deep_completion=true
    geology.unlock_layer(f.field,bore.depth,f.started)
    f.skid=make(prefix.."service-skid",-13,20)
    f.skid.get_inventory(defines.inventory.crafter_input).insert{name=prefix.."service-pack",count=100}
    local sp=endpoint(f.skid,port(f.skid,prefix.."treatment-compound"));f.treatment=pipe(sp.x,sp.y)
    f.exchanger=make("heat-exchanger",0,0.5)
    f.heat_pipes={}
    local function hp(x,y) f.heat_pipes[#f.heat_pipes+1]=make("heat-pipe",x,y) end
    for y=4,18 do hp(-20,y) end
    for x=-19,0 do hp(x,4) end
    hp(0,3);hp(0,2)
    for x=-18,-15 do hp(x,20) end
    for y=15,19 do hp(-15,y) end
    -- Native heat alongside every exposed Aquilo fluid route, including the
    -- uninsulated turbine and treatment feed. No frozen flag is bypassed.
    for y=-2,3 do hp(-3,y) end
    hp(-2,-2)
    for y=-31,-2 do hp(-1,y) end
    for x=0,21 do hp(x,-31) end
    for y=-30,-23 do hp(21,y) end
    local input=endpoint(f.exchanger,1);f.secondary=pipe(input.x,input.y);f.secondary_name="water"
    local generator=make("steam-turbine",20,-20);f.generators={generator}
    local output=endpoint(f.exchanger,2);local target=endpoint(generator,1,{x=20,y=-30})
    route{output,{output.x,-30},{target.x,-30},target}
end
local function setup_anomaly()
    local frow=f.row
    f.head=make(prefix.."production-wellhead",-25,-35)
    f.record=assert(wells.from_entity(f.head));f.record.route="anomalous";f.record.enabled=false
    local bore=geology.state().bores[f.record.bore_id];assert(bore.field_id==f.field.id)
    bore.depth=f.field.layers[5].depth;bore.target=bore.depth;bore.deep_completion=true;bore.casing=4
    geology.unlock_layer(f.field,bore.depth,f.started)
    f.skid=make(prefix.."service-skid",-18,-30)
    local inventory=f.skid.get_inventory(defines.inventory.crafter_input)
    inventory.insert{name=prefix.."service-pack",count=100};inventory.insert{name=prefix.."containment-membrane",count=100}
    local supply=endpoint(f.skid,port(f.skid,prefix.."treatment-compound"));f.treatment=pipe(supply.x,supply.y)
    make(prefix.."containment-pylon",-14,-35);make(prefix.."containment-pylon",-25,-24)
    f.quench=make(prefix.."quench-assembly",-35,-28)
    local qi=endpoint(f.quench,1);f.quench_water=pipe(qi.x,qi.y)
    local qo=endpoint(f.quench,wells.output_index(f.quench))
    local vent_generator=make(prefix.."condensing-turbine",-45,-10)
    local vi=endpoint(vent_generator,1);route{qo,{qo.x,-18},{vi.x,-18},vi}
    local vo=endpoint(vent_generator,2)
    route{vo,{-60,vo.y},{-60,-45},{qi.x,-45},qi}
    f.exchanger=make(prefix.."anomalous-separator",0,0);f.exchanger.set_recipe(prefix.."anomalous-separation")
    local hot=endpoint(f.head,wells.output_index(f.head));local input=endpoint(f.exchanger,port(f.exchanger,prefix.."anomalous-fluid"))
    f.primary_hot=route{hot,{hot.x,-10},{input.x,-10},input}
    local output=endpoint(f.exchanger,port(f.exchanger,prefix.."purified-anomalous-fluid"))
    route{output,{output.x,9},{60,9}}
    f.generators={vent_generator}
    for i=1,3 do
        local generator=make(prefix.."anomalous-converter",20+(i-1)*16,20)
        f.generators[#f.generators+1]=generator
        local a,b=endpoint(generator,1),endpoint(generator,2)
        route{{a.x,9},a};route{b,{b.x,30}}
        make("substation",26+(i-1)*16,20)
    end
    f.purifier=make(prefix.."anomalous-separator",15,55);f.purifier.set_recipe(prefix.."anomalous-purification")
    local spent=endpoint(f.purifier,port(f.purifier,prefix.."spent-anomalous-fluid"))
    route{{20,30},{70,30},{70,45},{spent.x,45},spent}
    f.secondary_name=prefix.."sterilant"
    local sterile=endpoint(f.purifier,port(f.purifier,f.secondary_name));f.secondary=pipe(sterile.x,sterile.y)
    f.injection=make(prefix.."reinjection-wellhead",-25,35);f.inject_record=assert(wells.from_entity(f.injection))
    local ib=geology.state().bores[f.inject_record.bore_id];assert(ib.field_id==f.field.id)
    ib.depth=f.field.layers[1].depth;ib.target=ib.depth
    local cold=endpoint(f.purifier,port(f.purifier,prefix.."anomalous-carrier"));local inlet=endpoint(f.injection,1)
    f.primary_cold=route{cold,{cold.x,75},{-50,75},{-50,25},{inlet.x,25},inlet}
    local inserter=make("bulk-inserter",19,55);inserter.direction=defines.direction.west;f.residue_inserter=inserter
    f.residue=make("steel-chest",20,55)
    make("substation",24,55)
    frow.cold="anomalous-carrier"
end
local function lightning_stock()
    local energy=f.pole.electric_network_statistics.get_output_count("lightning-rod")
    local buffers=0
    for _,rod in ipairs(f.lightning_rods or {}) do buffers=buffers+rod.energy end
    return energy+buffers,buffers,energy
end
local function protect_fulgora()
    if f.row.planet~="fulgora" then return end
    f.lightning_rods={}
    local values=prototypes.mod_data["geothermal-operating-qc"].data
    for _,y in ipairs{-40,-10,20,50,80} do for _,x in ipairs{-55,-25,5,35,65,95,115} do
        local position=assert(f.surface.find_non_colliding_position("lightning-rod",{f.x+x,f.y+y},3,0.5,true),"No safe protection-grid position")
        f.lightning_rods[#f.lightning_rods+1]=make("lightning-rod",position.x-f.x,position.y-f.y)
    end end
    -- This geometric bound is inferred from the captured search/elongation
    -- values; selected positional native strikes below test actual attraction.
    local bound=values.fulgora.search_radius+values.rod.range_elongation
    local farthest=0
    for _,entity in ipairs(f.entities) do
        local nearest=math.huge
        for _,rod in ipairs(f.lightning_rods) do
            nearest=math.min(nearest,((entity.position.x-rod.position.x)^2+(entity.position.y-rod.position.y)^2)^0.5)
        end
        farthest=math.max(farthest,nearest)
    end
    check("fulgora-nominal-protection-grid",farthest<=bound,{farthest=farthest,inferred_bound=bound,final_prototypes=values})
    f.measurements.lightning={prototypes=values,rod_count=#f.lightning_rods,
        coverage="Inferred geometric bound plus selected native positional strikes; natural lightning remains enabled.",
        probe_witness="Aggregate collection and unchanged machinery health; individual collection at every requested position is not established."}
end
local function snapshot(tick)
    local r=f.record;local stats=f.pole.electric_network_statistics
    local electricity={}
    for name in pairs(f.construction) do electricity[name]={generated=stats.get_output_count(name),consumed=stats.get_input_count(name)} end
    electricity[prefix.."pump-buffer"]={generated=0,consumed=stats.get_input_count(prefix.."pump-buffer")}
    -- This row is the whole pumping load, including any legacy saved category.
    for _,name in pairs(config.pump_helpers) do
        electricity[config.legacy_pump_helper].consumed=electricity[config.legacy_pump_helper].consumed+stats.get_input_count(name)
    end
    local fluids,fluid_heat,segments={},{},{}
    local heat_inventory=0
    for _,entity in ipairs(f.entities) do
        local prototype=entity.prototype
        local buffer=prototype.heat_buffer_prototype or prototype.heat_energy_source_prototype
        if buffer then heat_inventory=heat_inventory+buffer.specific_heat*(entity.temperature-buffer.default_temperature) end
    end
    for _,entity in ipairs(f.entities) do for index=1,entity.fluids_count do
        local fluid
        if entity.has_fluid_segment(index) then
            local id=entity.get_fluid_segment_id(index)
            if not segments[id] then segments[id]=true;fluid=entity.get_fluid_segment_fluid(index) end
        else fluid=entity.get_fluid(index) end
        if fluid then
            fluids[fluid.name]=(fluids[fluid.name] or 0)+fluid.amount
            local prototype=prototypes.fluid[fluid.name]
            fluid_heat[fluid.name]=(fluid_heat[fluid.name] or 0)+fluid.amount*prototype.heat_capacity*(fluid.temperature-prototype.default_temperature)
        end
    end end
    local _,lightning_buffers,lightning_generated=lightning_stock()
    return {tick=tick,thermal_j=f.thermal,generator_j=f.generated,generator_by_name=table.deepcopy(f.generated_by_name),
        lightning_buffer_j=lightning_buffers,lightning_generated_j=lightning_generated,
        fluid_stores=fluids,fluid_heat_j=fluid_heat,heat_inventory_j=heat_inventory,transient_recipe_inputs_excluded=true,reserve_j=f.field.reserve,capacity_j=f.field.reserve_capacity,
        sustainable_w=f.field.sustainable,stress=f.field.stress,condition=r.condition,state=r.state,commissioned=r.commissioned,
        imports=table.deepcopy(f.imports),electricity=electricity,treatment=stock(f.treatment,1),
        service_packs=f.skid.get_inventory(defines.inventory.crafter_input).get_item_count(prefix.."service-pack"),
        service_debt=r.service_debt,treatment_debt=r.treatment_debt,pending_service=r.pending_service and table.deepcopy(r.pending_service),
        return_total=f.inject_record and f.inject_record.return_total or 0,fluid_inventory=f.field.fluid,
        carrier_inventory=table.deepcopy(f.field.carriers or {}),secondary_stock=stock(f.secondary,1),
        source_stock=f.primary_cold and stock(f.primary_cold,1) or 0,
        recipe_finished=f.exchanger.type=="assembling-machine" and f.exchanger.products_finished or 0,
        residue=f.residue and f.residue.get_inventory(defines.inventory.chest).get_item_count(prefix.."breach-residue"),
        purifier_finished=f.purifier and f.purifier.products_finished,
        head_temperature=f.head.type=="heat-pipe" and f.head.temperature or nil,
        heat_pipe_temperature=f.heat_pipes and f.heat_pipes[#f.heat_pipes].temperature}
end
local function begin(tick)
    local row=({brine={layer=2,planet="nauvis",recipe="brine-to-steam",hot="hot-brine",cold="brine"},
        binary={layer=2,planet="fulgora",recipe="binary-heating",hot="hot-brine",cold="brine",binary=true},
        sealed={layer=3,planet="gleba",recipe="sealed-to-steam",hot="hot-sealed-fluid",cold="sealed-working-fluid"},
        intrusion={layer=4,planet="vulcanus",recipe="intrusion-to-steam",hot="hot-thermal-carrier",cold="thermal-carrier"},
        anomalous={layer=5,planet="gaia",cold="anomalous-carrier"},heat={layer=4,planet="aquilo"}})[operating_route]
    assert(row,"Unknown connected route: "..operating_route)
    local surface=game.planets[row.planet].surface or game.planets[row.planet].create_surface()
    local field
    for x=3,12 do for y=3,12 do field=field or geology.admit(surface,x,y,tick) end end
    assert(field,"Missing field")
    f={surface=surface,field=field,x=math.floor(field.position.x)+0.5,y=math.floor(field.position.y)+0.5,
        row=row,started=tick,phase="commission",construction={},entities={},identities={},by_unit={},imports={},thermal=0,generated=0,generated_by_name={},measurements={}}
    surface.request_to_generate_chunks({f.x,f.y},4);surface.force_generate_chunk_requests()
    local removed_segmented_units=0
    if row.planet=="vulcanus" then
        -- Prepared operating checkpoint, not a demolisher-defense assessment.
        -- Remove existing enemy segmented units once across this private surface;
        -- retain destructible machines and the native death/survival diagnostics.
        for _,unit in ipairs(surface.get_segmented_units()) do
            if unit.valid and unit.force==game.forces.enemy then
                unit.destroy{raise_destroy=true}
                if not unit.valid then removed_segmented_units=removed_segmented_units+1 end
            end
        end
        local remaining=0
        for _,unit in ipairs(surface.get_segmented_units()) do
            if unit.valid and unit.force==game.forces.enemy then remaining=remaining+1 end
        end
        check("intrusion-prepared-segmented-unit-isolation",remaining==0,
            {removed=removed_segmented_units,remaining=remaining,scope="Existing enemy segmented units across the private Vulcanus surface; one-time preparation"})
    end
    for _,entity in ipairs(surface.find_entities_filtered{area={{f.x-70,f.y-50},{f.x+120,f.y+90}}}) do
        if entity.valid and entity.type~="character" then entity.destroy{raise_destroy=true} end
    end
    local tiles={};for x=-70,120 do for y=-50,90 do tiles[#tiles+1]={name="refined-concrete",position={f.x+x,f.y+y}} end end
    surface.set_tiles(tiles)
    local visited={}
    local function research(technology)
        if visited[technology.name] then return end
        visited[technology.name]=true
        for _,parent in pairs(technology.prerequisites) do research(parent) end
        technology.researched=true
    end
    local technology=({brine="well-servicing",binary="binary-thermal-conversion",sealed="sealed-circulation",
        intrusion="thermal-intrusion-drilling",heat="industrial-geothermal-heat",anomalous="anomalous-thermal-conversion"})[operating_route]
    research(assert(game.forces.player.technologies[prefix..technology]))
    if operating_route=="sealed" then research(assert(game.forces.player.technologies[prefix.."binary-thermal-conversion"])) end
    if operating_route=="anomalous" then setup_anomaly()
    elseif operating_route=="heat" then setup_heat() else
    f.head=make(prefix..(operating_route=="sealed" and "sealed-loop-head" or "production-wellhead"),-30,-20)
    f.record=assert(wells.from_entity(f.head));f.record.route=row.binary and "brine" or operating_route
    local bore=geology.state().bores[f.record.bore_id]
    assert(bore.field_id==field.id,"Checkpoint producer outside field")
    bore.depth=field.layers[row.layer].depth;bore.target=bore.depth;bore.deep_completion=true;bore.casing=row.layer>=4 and 3 or row.layer>=3 and 2 or 1
    -- Preserve real field yield/richness; the age checkpoint supplies bore work.
    geology.unlock_layer(field,bore.depth,tick)
    f.skid=make(prefix.."service-skid",-23,-22)
    f.skid.get_inventory(defines.inventory.crafter_input).insert{name=prefix.."service-pack",count=100}
    local sp=endpoint(f.skid,port(f.skid,prefix.."treatment-compound"));f.treatment=pipe(sp.x,sp.y)
    f.exchanger=make(prefix.."exchanger",0,0);f.exchanger.set_recipe(prefix..row.recipe)
    local hot=endpoint(f.head,wells.output_index(f.head));local hot_in=endpoint(f.exchanger,port(f.exchanger,prefix..row.hot))
    f.primary_hot=route{hot,{hot.x,-8},{hot_in.x,-8},hot_in}
    local cold=endpoint(f.exchanger,port(f.exchanger,prefix..row.cold))
    if operating_route=="sealed" then
        local input=endpoint(f.head,1)
        f.primary_cold=route{cold,{cold.x,45},{-50,45},{-50,-35},{input.x,-35},input}
    else
        f.injection=make(prefix.."reinjection-wellhead",-30,50)
        f.inject_record=assert(wells.from_entity(f.injection))
        local ib=geology.state().bores[f.inject_record.bore_id]
        assert(ib.field_id==field.id,"Checkpoint reinjector outside field")
        ib.depth=field.layers[1].depth;ib.target=ib.depth
        local target=endpoint(f.injection,1)
        f.primary_cold=route{cold,{cold.x,35},{target.x,35},target}
    end
    f.secondary_name=row.binary and prefix.."binary-working-fluid" or "water"
    local secondary_hot=row.binary and prefix.."energized-working-fluid" or "steam"
    local output=endpoint(f.exchanger,port(f.exchanger,secondary_hot))
    route{output,{output.x,7},{90,7}}
    f.generators={}
    for i=1,6 do
        local generator=make(operating_route=="brine" and "steam-engine" or prefix..(row.binary and "binary-turbine" or "condensing-turbine"),20+(i-1)*12,20)
        f.generators[#f.generators+1]=generator
        local a=endpoint(generator,1,{x=generator.position.x-f.x,y=7})
        route{{a.x,7},a}
        if operating_route~="brine" then local b=endpoint(generator,2);route{b,{b.x,30}} end
        make("substation",26+(i-1)*12,20)
    end
    local input=endpoint(f.exchanger,port(f.exchanger,f.secondary_name))
    f.secondary=operating_route=="brine" and route{{100,-12},{input.x,-12},input}
        or route{{20,30},{100,30},{100,-12},{input.x,-12},input}
    end
    -- More than one small pipe's local capacity is needed by the high-output
    -- service recipes. This is real connected storage, not injected debt relief.
    local treatment={x=f.treatment.position.x-f.x,y=f.treatment.position.y-f.y}
    route{treatment,{treatment.x,treatment.y-3}}
    -- Poles are a separate row lattice outside the fluid corridors.
    for _,y in ipairs{-29,-11,7,25,43,61,79} do for x=-59,103,18 do
        local pos={f.x+x,f.y+y}
        if surface.can_place_entity{name="substation",position=pos,force="player"} then f.pole=make("substation",x,y) end
    end end
    f.power=make("electric-energy-interface",105,74);f.power.power_usage=0;f.power.power_production=2e9;f.power.electric_buffer_size=2e9
    f.load=make("electric-energy-interface",111,74);f.load.power_production=0;f.load.power_usage=2e9;f.load.electric_buffer_size=2e9
    f.by_unit[f.pole.unit_number].role="metering substation"
    protect_fulgora()
    f.measurements.prepared={planet=row.planet,layers=table.deepcopy(field.layers),depth=geology.state().bores[f.record.bore_id].depth,route=operating_route,
        sustainable=field.sustainable,construction=f.construction,researched=visited,
        removed_enemy_segmented_units=removed_segmented_units,
        source="Age checkpoint: the named branch and prerequisite unlocks, completed and cased bore depth, terrain and constructed plant; no commissioned progress, hot-fluid import or generator buffer granted. Consumer capacity is explicitly limited to this layout; extraction_fraction records any derate."}
    if row.planet=="vulcanus" then
        local destructible=true
        for _,entity in ipairs(f.entities) do destructible=destructible and entity.valid and entity.destructible end
        check("intrusion-prepared-machines-remain-destructible",destructible)
    end
    local ingredients={}
    for name,count in pairs(f.construction) do
        local recipe=prototypes.recipe[name]
        if recipe then for _,ingredient in pairs(recipe.ingredients) do
            ingredients[ingredient.name]=(ingredients[ingredient.name] or 0)+ingredient.amount*count
        end end
    end
    f.measurements.prepared.construction_ingredients=ingredients
    check("later-route-default-settings",settings.global["ei-geothermal-yield-multiplier"].value==1 and settings.global["ei-geothermal-maintenance-multiplier"].value==1)
end
local function step(tick)
    if not f then begin(tick);return {complete=false} end
    for _,generator in ipairs(f.generators) do
        if generator.valid then
            local energy=generator.energy_generated_last_tick;f.generated=f.generated+energy
            f.generated_by_name[generator.name]=(f.generated_by_name[generator.name] or 0)+energy
        end
    end
    if tick%60~=0 then return {complete=false} end
    local lost={}
    for index,entity in ipairs(f.entities) do if not entity.valid then lost[#lost+1]=f.identities[index] end end
    if #lost>0 then
        local detail={tick=tick,seed=f.surface.map_gen_settings.seed,planet=f.row.planet,lost=lost}
        check("later-route-native-bodies-survive",false,detail)
        helpers.write_file("geothermal-operating-damage-"..operating_route..".json",helpers.table_to_json(detail),false)
        return {complete=true,checks=checks,metrics=f.measurements}
    end
    if f.lightning_rods and not f.lightning_probe then
        f.lightning_probe={tick=tick,energy=lightning_stock(),health={}}
        for index,entity in ipairs(f.entities) do f.lightning_probe.health[index]=entity.health end
        local points={{-60,-45},{113,-45},{-60,80},{113,80},{0,0},
            {f.pole.position.x-f.x,f.pole.position.y-f.y}}
        f.measurements.lightning.probe_positions=points
        for _,point in ipairs(points) do f.surface.execute_lightning{name="lightning",position={f.x+point[1],f.y+point[2]}} end
    elseif f.lightning_probe and not f.lightning_probe.checked and tick-f.lightning_probe.tick>=120 then
        f.lightning_probe.checked=true
        local healthy=true
        for index,entity in ipairs(f.entities) do healthy=healthy and (entity.health or 0)>=(f.lightning_probe.health[index] or 0) end
        local energy=lightning_stock()-f.lightning_probe.energy
        check("fulgora-native-strike-batch-harvested",energy>0,energy)
        check("fulgora-native-positional-strikes-no-machinery-damage",healthy)
        f.measurements.lightning.probe_energy_delta_j=energy
    end
    f.thermal=f.thermal+f.record.output
    if not f.row.binary or tick-f.started<1200 then makeup(f.secondary,1,f.secondary_name) end
    feed(f.treatment,1,prefix.."treatment-compound",2000)
    if f.quench_water then makeup(f.quench_water,1,"water") end
    if operating_route=="anomalous" and not f.support_ready and geothermal.contained(f.record,tick) and geothermal.quenched(f.record,tick) then
        f.support_ready=true;f.record.enabled=true
        check("anomalous-support-ready-before-production",geothermal.contained(f.record,tick) and geothermal.quenched(f.record,tick))
    end
    if f.row.cold and f.row.cold~="brine" and tick-f.started<1200 then feed(f.primary_cold,1,prefix..f.row.cold,2000) end
    if f.phase=="commission" and f.record.commissioned>=7200 then
        f.phase="warmup";f.warming=tick;f.measurements.commission=snapshot(tick)
        f.measurements.commission.elapsed_seconds=(tick-f.started)/60
    elseif f.phase=="warmup" and tick-f.warming>=36000 then
        -- Warm finite pipe/heat stores before measuring useful delivery; retain
        -- remaining energy changes so accumulation is never counted as power.
        f.phase="operate";f.measuring=tick;f.measurements.start=snapshot(tick)
        f.measurements.start.warmup_seconds=(tick-f.warming)/60
        for index,entity in ipairs(f.entities) do
            if entity.name=="lightning-rod" then
                check("fulgora-rod-output-accounted-"..index,not entity.electric_network_id or entity.electric_network_id==f.pole.electric_network_id)
            elseif entity.prototype.electric_energy_source_prototype then
                check("later-route-electrical-network-"..index,entity.electric_network_id~=nil and entity.electric_network_id==f.pole.electric_network_id,entity.name)
            end
            local installation=wells.from_entity(entity)
            if installation and installation.pump then check("later-route-pumping-network-"..index,installation.pump.electric_network_id==f.pole.electric_network_id,entity.name) end
            if f.row.planet=="aquilo" then check("aquilo-native-thawed-"..index,not entity.frozen,entity.name) end
        end
        -- A metered external grid remains for auxiliaries. Net output subtracts
        -- its actual consumption rather than pretending a cold start is free.
    elseif f.phase=="operate" then
        if f.record.output>0 then f.last_extraction=tick end
        if tick-f.measuring<18000 then return {complete=false} end
        f.measurements.finish=snapshot(tick)
        local a,b=f.measurements.start,f.measurements.finish
        b.measured_seconds=(tick-f.measuring)/60
        b.thermal_w=(b.thermal_j-a.thermal_j)/b.measured_seconds
        b.gross_w=(b.generator_j-a.generator_j)/b.measured_seconds
        local consumed=0
        for name,v in pairs(b.electricity) do if name~="electric-energy-interface" then consumed=consumed+v.consumed-(a.electricity[name] and a.electricity[name].consumed or 0) end end
        b.auxiliary_w=consumed/b.measured_seconds;b.net_w=b.gross_w-b.auxiliary_w
        b.lightning_generated_w=(b.lightning_generated_j-a.lightning_generated_j)/b.measured_seconds
        b.lightning_buffer_change_j=b.lightning_buffer_j-a.lightning_buffer_j
        b.reserve_change_j=b.reserve_j-a.reserve_j
        b.heat_inventory_change_j=b.heat_inventory_j-a.heat_inventory_j
        b.fluid_heat_change_j={}
        for name,joules in pairs(b.fluid_heat_j) do b.fluid_heat_change_j[name]=joules-(a.fluid_heat_j[name] or 0) end
        for name,joules in pairs(a.fluid_heat_j) do if not b.fluid_heat_j[name] then b.fluid_heat_change_j[name]=-joules end end
        b.secondary_net_supply_withdrawal=(b.imports[f.secondary_name]-a.imports[f.secondary_name])-(b.secondary_stock-a.secondary_stock)
        local condensing=prefix.."condensing-turbine"
        b.generation_derived_expected_condensate_loss=((b.generator_by_name[condensing] or 0)-(a.generator_by_name[condensing] or 0))
            /(prototypes.fluid.steam.heat_capacity*(165-prototypes.fluid.steam.default_temperature))*0.02
        b.treatment_consumed=(b.imports[prefix.."treatment-compound"]-a.imports[prefix.."treatment-compound"])
            +(a.fluid_stores[prefix.."treatment-compound"] or 0)-(b.fluid_stores[prefix.."treatment-compound"] or 0)
        b.extraction_fraction=b.thermal_w/b.sustainable_w
        b.derated=b.extraction_fraction<(operating_route=="sealed" and 0.64 or 0.99)
        b.consumer_layout_limited=true
        check("later-route-native-commission",f.record.commissioned==7200)
        check("later-route-ongoing-extraction",b.thermal_w>0 and f.last_extraction and tick-f.last_extraction<=600,{thermal_w=b.thermal_w,last_extraction_tick=f.last_extraction,tick=tick})
        check("later-route-native-conversion",f.row.planet=="aquilo" and b.heat_pipe_temperature>15 or b.recipe_finished>a.recipe_finished,b)
        check("later-route-useful-net-power",b.net_w>0,b)
        check("later-route-real-return",not f.inject_record or (b.return_total-a.return_total)>0,b.return_total-a.return_total)
        check("later-route-service-stable",f.record.condition==100,b)
        if f.purifier then
            check("anomalous-dedicated-converter-generated",(b.generator_by_name[prefix.."anomalous-converter"] or 0)>(a.generator_by_name[prefix.."anomalous-converter"] or 0))
            check("anomalous-native-purification-and-residue",b.purifier_finished>a.purifier_finished and b.residue>a.residue,b)
            check("anomalous-return-exceeds-retained-startup-pipe-stock",b.return_total-a.return_total>(a.fluid_stores[prefix.."anomalous-carrier"] or 0))
            check("anomalous-residue-inserter-targets",f.residue_inserter.pickup_target==f.purifier and f.residue_inserter.drop_target==f.residue)
        end
        helpers.write_file("geothermal-operating-"..operating_route..".json",helpers.table_to_json(f.measurements),false)
        return {complete=true,checks=checks,metrics=f.measurements}
    end
    if tick-f.started>120000 then
        check("later-route-completes",false,snapshot(tick))
        return {complete=true,checks=checks,metrics=f.measurements}
    end
    return {complete=false}
end
remote.add_interface("esir-native-tests",{step=step})
