local config=require("__exotic-space-industries-remembrance__/lib/geothermal-config")
local checks,observed={},{}
local start,completed,lab,age_flags
local supplied={}
local function check(name,passed,detail) checks[#checks+1]={name=name,passed=not not passed,detail=detail} end
script.on_event(defines.events.on_research_finished,function(event)
    if config.technology_by_id[event.research.name] then observed[event.research.name]={by_script=event.by_script,tick=event.tick} end
end)
return {poll=function(tick)
    local force=game.forces.player;local technology=force.technologies["ei-geothermal-geophysical-surveying"]
    if not start then
        start=tick
        for _,row in ipairs(prototypes.mod_data["esir-qc-geothermal"].data.checks) do checks[#checks+1]=row end
        local visited={}
        local function prepare(tech)
            if visited[tech.name] then return end;visited[tech.name]=true
            for _,parent in pairs(tech.prerequisites) do prepare(parent);parent.researched=true end
        end
        prepare(technology)
        local surface=game.surfaces[1];surface.request_to_generate_chunks({32,32},1);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{25,25},{40,40}},type={"tree","simple-entity","resource"}}) do entity.destroy() end
        local tiles={};for x=25,40 do for y=25,40 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end;surface.set_tiles(tiles)
        lab=assert(surface.create_entity{name="esir-qc-geothermal-lab",position={32,32},force=force})
        local inventory=lab.get_inventory(defines.inventory.lab_input)
        for _,ingredient in ipairs(technology.research_unit_ingredients) do supplied[ingredient.name]=inventory.insert{name=ingredient.name,count=200} end
        check("native-survey-research-queued",force.add_research(technology.name))
    elseif not completed and not technology.researched then
        for _,ingredient in ipairs(technology.research_unit_ingredients) do
            supplied[ingredient.name]=supplied[ingredient.name]+lab.get_inventory(defines.inventory.lab_input).insert{name=ingredient.name,count=200}
        end
    elseif not completed and technology.researched then
        completed=tick
        check("native-lab-completed-geothermal-research",observed[technology.name] and observed[technology.name].by_script==false)
        check("native-survey-unlock-enabled",force.recipes["ei-geothermal-survey-station"].enabled)
        for _,ingredient in ipairs(technology.research_unit_ingredients) do
            local remaining=lab.get_inventory(defines.inventory.lab_input).get_item_count(ingredient.name)
            check("native-lab-consumed-real-science-"..ingredient.name,supplied[ingredient.name]>remaining,{supplied=supplied[ingredient.name],remaining=remaining})
        end
        age_flags={}
        for name,tech in pairs(force.technologies) do if name:match("^ei%-.*age$") or name:match("%-dummy$") then age_flags[name]=tech.researched end end
        for _,row in ipairs(config.technologies) do
            local tech=force.technologies["ei-geothermal-"..row.id]
            if not tech.researched then tech.researched=true end
        end
    elseif completed and tick-completed>=120 then
        for _,row in ipairs(config.technologies) do
            local name="ei-geothermal-"..row.id
            if name~=technology.name then check("scripted-completion-"..name,observed[name] and observed[name].by_script==true) end
            for _,id in ipairs(row.unlocks) do check("scripted-unlock-"..id,force.recipes["ei-geothermal-"..id].enabled) end
        end
        for name,reached in pairs(age_flags) do check("branch-does-not-grant-age-"..name,force.technologies[name].researched==reached) end
        local price=game.difficulty_settings.technology_price_multiplier
        check("shared-native-price-multiplier",price>0 and (not settings.startup["ei-no-tech-scaling"].value or price==1),price)
        return {complete=true,checks=checks,metrics={research_completed_tick=completed-start,multiplier=price}}
    end
    return {complete=false}
end}
