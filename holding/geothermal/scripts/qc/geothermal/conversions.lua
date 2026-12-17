-- Native recipe/generator probes. Inputs and native buffers are explicit fixture
-- supply; outputs and electrical work must follow the shipped prototypes.
local prefix="ei-geothermal-"
local model={}
local function near(a,b) return math.abs(a-b)<=math.max(0.01,math.abs(b)*0.00001) end
local function port(entity,name)
    for index=1,entity.fluids_count do
        local filter=entity.get_fluid_filter(index)
        if filter and filter.name==name then return index end
    end
    error("No native recipe port for "..name.." in "..entity.name)
end
function model.begin(tick,check)
    local surface=game.create_surface("geothermal-conversion-native",{width=256,height=128})
    surface.request_to_generate_chunks({0,0},4);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{type={"tree","simple-entity","resource"}}) do entity.destroy() end
    local tiles={};for x=-120,120 do for y=-56,56 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
    local f={surface=surface,start=tick,recipes={},generators={}}
    for i,row in ipairs{
        {"brine-to-steam",300},{"sealed-to-steam",400},{"intrusion-to-steam",1000},
        {"binary-heating",300},{"low-temperature-binary-heating",150},
        {"anomalous-separation",2000,"anomalous-separator"},{"anomalous-purification",25,"anomalous-separator"},
    } do
        local x=-108+(i-1)*32
        game.forces.player.recipes[prefix..row[1]].enabled=true
        local entity=assert(surface.create_entity{name=prefix..(row[3] or "exchanger"),position={x,-30},force="player"})
        entity.set_recipe(prefix..row[1])
        local recipe=prototypes.recipe[prefix..row[1]]
        for index,ingredient in ipairs(recipe.ingredients) do
            if ingredient.type=="fluid" then
                local fluid={name=ingredient.name,amount=ingredient.amount,temperature=index==1 and row[2] or prototypes.fluid[ingredient.name].default_temperature}
                local accepted=entity.set_fluid(port(entity,ingredient.name),fluid)
                check(row[1].."-native-input-capacity-"..index,near(accepted,ingredient.amount))
            end
        end
        local pole=assert(surface.create_entity{name="substation",position={x+7,-30},force="player"})
        local power=assert(surface.create_entity{name="electric-energy-interface",position={x+7,-36},force="player"})
        power.power_usage=0;power.power_production=5e6;power.electric_buffer_size=5e6
        f.recipes[#f.recipes+1]={entity=entity,recipe=recipe,id=row[1],temperature=row[2],pole=pole}
    end
    for i,row in ipairs{
        {"binary-turbine","energized-working-fluid","binary-working-fluid",250,0.55,1},
        {"binary-turbine","energized-working-fluid","binary-working-fluid",125,0.55,1},
        {"binary-turbine","energized-working-fluid","binary-working-fluid",187.5,0.55,1},
        {"condensing-turbine","steam","water",165,1,0.98},
        {"anomalous-converter","purified-anomalous-fluid","spent-anomalous-fluid",2000,0.55,1},
    } do
        local x=-100+(i-1)*45
        local entity=assert(surface.create_entity{name=prefix..row[1],position={x,25},force="player"})
        local input=row[2]=="steam" and "steam" or prefix..row[2]
        local output=row[3]=="water" and "water" or prefix..row[3]
        entity.set_fluid(1,{name=input,amount=100,temperature=row[4]})
        local pole=assert(surface.create_entity{name="substation",position={x+7,25},force="player"})
        local load=assert(surface.create_entity{name="electric-energy-interface",position={x+7,31},force="player"})
        load.power_production=0;load.power_usage=1e9;load.electric_buffer_size=1e9
        local energy=100*prototypes.fluid[input].heat_capacity*(row[4]-prototypes.fluid[input].default_temperature)*row[5]
        f.generators[#f.generators+1]={entity=entity,pole=pole,input=input,output=output,ratio=row[6],energy=energy,total=0,id=row[1].."-"..row[4]}
    end
    return f
end
function model.step(f,tick,check)
    for _,record in ipairs(f.generators) do record.total=record.total+record.entity.energy_generated_last_tick end
    local elapsed=tick-f.start
    if elapsed==30 then
        f.clones={}
        for _,record in ipairs(f.recipes) do
            local entity=record.entity
            check(record.id.."-clone-source-in-progress",entity.crafting_progress>0 and entity.products_finished==0,
                {progress=entity.crafting_progress,finished=entity.products_finished})
            local clone=assert(entity.clone{position={entity.position.x,entity.position.y+10}})
            check(record.id.."-clone-no-buffered-energy",clone.energy==0,clone.energy)
            check(record.id.."-clone-recipe-preserved",clone.get_recipe()==entity.get_recipe())
            clone.energy=clone.electric_buffer_size
            f.clones[#f.clones+1]={entity=clone,id=record.id}
            check(record.id.."-clone-craft-reset",clone.crafting_progress==0,clone.crafting_progress)
            for index=1,clone.fluids_count do
                check(record.id.."-clone-local-fluid-empty-"..index,clone.get_fluid(index)==nil,clone.get_fluid(index))
            end
        end
    elseif elapsed==300 then
        for _,record in ipairs(f.clones) do
            check(record.id.."-clone-no-free-products",record.entity.products_finished==0,record.entity.products_finished)
            for index=1,record.entity.fluids_count do
                check(record.id.."-clone-no-free-fluid-"..index,record.entity.get_fluid(index)==nil,record.entity.get_fluid(index))
            end
            record.entity.destroy{raise_destroy=true}
        end
        for _,record in ipairs(f.recipes) do
            local entity,recipe=record.entity,record.recipe
            check(record.id.."-native-complete-one-batch",entity.products_finished==1,{finished=entity.products_finished,energy=entity.energy,status=entity.status,disabled=entity.disabled_by_script,progress=entity.crafting_progress,recipe=entity.get_recipe() and entity.get_recipe().name})
            for _,product in ipairs(recipe.products) do
                if product.type=="fluid" then
                    local actual=entity.get_fluid(port(entity,product.name))
                    check(record.id.."-native-output-"..product.name,actual and near(actual.amount,product.amount) and near(actual.temperature,product.temperature or prototypes.fluid[product.name].default_temperature),actual)
                else
                    check(record.id.."-native-solid-residue",entity.get_inventory(defines.inventory.crafter_output).get_item_count(product.name)==product.amount)
                end
            end
            if record.id~="anomalous-purification" then
                local source=recipe.ingredients[1];local produced=recipe.products[#recipe.products]
                local input_heat=source.amount*prototypes.fluid[source.name].heat_capacity*(record.temperature-prototypes.fluid[source.name].default_temperature)
                local output_heat=produced.amount*prototypes.fluid[produced.name].heat_capacity*((produced.temperature or 25)-prototypes.fluid[produced.name].default_temperature)
                check(record.id.."-explicit-enthalpy-balance",near(output_heat,input_heat*(record.id=="anomalous-separation" and 1 or 0.8)),{input=input_heat,output=output_heat})
            end
        end
    elseif elapsed==660 then
        for _,record in ipairs(f.generators) do
            local remaining=record.entity.get_fluid(1);local output=record.entity.get_fluid(2)
            check(record.id.."-native-complete-conversion",not remaining or remaining.amount<0.001,remaining)
            check(record.id.."-native-spent-mass",output and output.name==record.output and near(output.amount,100*record.ratio),output)
            check(record.id.."-native-electrical-balance",near(record.total,record.energy),{actual=record.total,expected=record.energy})
            record.entity.set_fluid(1,{name=record.input,amount=100,temperature=record.entity.prototype.maximum_temperature})
            record.entity.set_fluid(2,{name=record.output,amount=record.entity.get_fluid_capacity(2),temperature=prototypes.fluid[record.output].default_temperature})
            record.blocked_total=record.total
        end
    elseif elapsed==780 then
        for _,record in ipairs(f.generators) do
            local remaining=record.entity.get_fluid(1)
            check(record.id.."-native-blocked-return-stops",remaining and near(remaining.amount,100) and near(record.total,record.blocked_total),{fluid=remaining,energy=record.total-record.blocked_total})
            record.entity.clear_fluid(2)
        end
    elseif elapsed==900 then
        for _,record in ipairs(f.generators) do
            local remaining=record.entity.get_fluid(1)
            check(record.id.."-native-return-unblock-restarts",not remaining or remaining.amount<99)
        end
        f.complete=true
    end
end
return model
