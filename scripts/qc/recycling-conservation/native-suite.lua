local E = require("expected")
local checks, jobs, metrics = {}, {}, {}
local force, surface, recycler, reactor, witness, seeded_reactor
local recovered, last_output, queued = 0, 0, 0
local function check(label, ok, detail)
    assert(ok, label.." "..tostring(detail or ""))
    checks[#checks+1] = {name=label, passed=true}
end
local function near(a,b) return math.abs(a-b) < 0.00001 end

local function mean(p)
    local width = p.shared_probability
    local amount = (p.amount or (p.amount_min+p.amount_max)/2) + (p.extra_count_fraction or 0)
    return amount * (p.independent_probability or 1) * (width and (width.max-width.min) or 1)
end

local function start()
    surface = game.create_surface("conservation-qc", {width=256,height=128})
    surface.request_to_generate_chunks({0,0},4)
    surface.force_generate_chunk_requests()
    for _,entity in pairs(surface.find_entities()) do entity.destroy() end
    local tiles = {}
    for x=-100,100 do for y=-22,22 do tiles[#tiles+1]={name="lab-dark-1",position={x,y}} end end
    surface.set_tiles(tiles)
    force = game.create_force("conservation-qc")
    force.technologies.recycling.researched = true
    local function create(name,x,y)
        return assert(surface.create_entity{name=name,position={x,y},force=force})
    end
    for item, amounts in pairs(E.reverses) do
        local name = item.."-recycling"
        local recipe = prototypes.recipe[name]
        check(name.."-unlock",force.recipes[name].enabled)
        check(name.."-input",#recipe.ingredients==1 and recipe.ingredients[1].name==item and recipe.ingredients[1].amount==1)
        check(name.."-outputs",#recipe.products==table_size(amounts))
        for _,p in ipairs(recipe.products) do
            check(name.."-"..p.name, amounts[p.name] and near(mean(p),amounts[p.name]),mean(p))
        end
    end
    for index,row in ipairs(E.routes) do
        local name,item,target,cap,threshold = table.unpack(row)
        local recipe = prototypes.recipe[name]
        check(name.."-cap", near(recipe.maximum_productivity,cap),recipe.maximum_productivity)
        local consumed, produced
        for _,v in ipairs(recipe.ingredients) do if v.name == target then consumed=v.amount end end
        for _,v in ipairs(recipe.products) do if v.name == item then produced=mean(v) end end
        local base = produced * E.reverses[item][target]
        check(name.."-threshold",near(consumed/base-1,threshold),consumed/base-1)
        check(name.."-zero",base<=consumed+0.00001)
        check(name.."-break-even",near(base*(1+threshold),consumed))
        check(name.."-above-threshold",base*(1+threshold+0.01)>consumed)
        force.recipes[name].enabled = true
        force.recipes[name].productivity_bonus = 5 -- stress even routes with no real research
        local machine = create("esir-qc-conservation-plant",-90+index*10,10)
        machine.set_recipe(name)
        check(name.."-selected",machine.get_recipe() and machine.get_recipe().name==name)
        jobs[#jobs+1] = {name=name,item=item,machine=machine,produced=produced,cap=cap,fed=0,count=0}
    end
    -- Same rig, no recipe research. Compare a real module load with one transmitting beacon.
    force.recipes["ei-insulated-wire"].enabled=true
    witness=create("esir-qc-conservation-plant",-70,-10)
    witness.set_recipe("ei-insulated-wire")
    local quality=script.active_mods.quality and "legendary" or "normal"
    check("four-quality-scaled-modules",witness.get_module_inventory().insert{name="ei-productivity-module-6",quality=quality,count=4}==4)
    local beacon=create("esir-qc-conservation-beacon",-64,-10)
    check("eight-beacon-modules",beacon.get_module_inventory().insert{name="ei-productivity-module-6",count=8}==8)
    metrics.quality=quality
    metrics.module_multiplier=prototypes.quality[quality].module_productivity_multiplier
    local control_bonus=0.5+4*0.16*metrics.module_multiplier+8*0.16
    jobs[#jobs+1]={name="ei-insulated-wire",item="ei-insulated-wire",machine=witness,produced=1,
        cap=math.min(3,control_bonus),fed=0,count=0}
    -- Four normal tier-six modules in the shipping reactor, independent of research or beacons.
    local plain=game.create_force("conservation-reactor")
    plain.recipes["ei-bio-electronic-parts"].enabled=true
    reactor=assert(surface.create_entity{name="ei-bio-reactor",position={65,-10},force=plain})
    reactor.set_recipe("ei-bio-electronic-parts")
    check("shipping-reactor-four-modules",reactor.get_module_inventory().insert{name="ei-productivity-module-6",count=4}==4)
    assert(reactor.get_fuel_inventory().insert{name="ei-bio-matter",count=10}==10)
    for _,p in ipairs(prototypes.recipe["ei-bio-electronic-parts"].ingredients) do
        assert(reactor.get_inventory(defines.inventory.crafter_input).insert{name=p.name,count=p.amount}==p.amount)
    end
    recycler=create("recycler",85,-10)
end

local function feed(job)
    local r=prototypes.recipe[job.name]
    for _,p in ipairs(r.ingredients) do
        if p.type=="item" then
            assert(job.machine.get_inventory(defines.inventory.crafter_input).insert{name=p.name,count=p.amount}==p.amount,job.name.."/"..p.name)
        else
            assert(near(job.machine.insert_fluid{name=p.name,amount=p.amount,temperature=prototypes.fluid[p.name].default_temperature},p.amount),job.name.."/"..p.name)
        end
    end
    job.fed=job.fed+1
end

---@param tick uint
---@return EsirNativeResult
local function poll(tick)
    if not surface then start() end
    if not seeded_reactor and reactor.crafting_progress>0 then
        -- Starting at 38%, the full 64% module bonus should yield a second batch.
        reactor.bonus_progress=0.38
        seeded_reactor=true
    end
    local done=true
    for _,job in ipairs(jobs) do
        local out=job.machine.get_output_inventory()
        job.count=job.count+out.get_item_count(job.item)
        out.clear()
        local input=job.machine.get_inventory(defines.inventory.crafter_input)
        if job.fed<5 and input.is_empty() and tick>=90 then feed(job) end
        if job.fed<5 or not input.is_empty() or job.machine.crafting_progress>0 or job.machine.products_finished<5 then done=false end
    end
    recycler.energy=1e9
    if done and queued==0 and reactor.products_finished>=1 then
        for _,job in ipairs(jobs) do
            local expected=job.produced*(5+math.floor(5*job.cap+1e-8))
            check(job.name.."-native-output",job.count==expected,job.count.." vs "..expected)
            metrics[job.name]={crafts=5,items=job.count,supplied_bonus=job.machine.productivity_bonus}
            if job.name=="ei-rocket-parts-odd-plating" then
                queued=job.produced*5 -- Recycle the same five base batches within the test deadline.
                assert(recycler.get_inventory(defines.inventory.crafter_input).insert{name=job.item,count=queued}==queued)
            end
        end
        check("ordinary-wire-ceiling",near(prototypes.recipe["ei-insulated-wire"].maximum_productivity,3))
        metrics.control_bonus=witness.productivity_bonus
        check("beacon-plus-modules-plus-native",near(metrics.control_bonus,0.5+4*0.16*metrics.module_multiplier+8*0.16),metrics.control_bonus)
        check("reactor-module-supply",near(reactor.productivity_bonus,0.64),reactor.productivity_bonus)
        check("reactor-module-output",seeded_reactor and reactor.get_output_inventory().get_item_count("ei-electronic-parts")==10
            and near(reactor.bonus_progress,0.02),reactor.bonus_progress)
        metrics.reactor_bonus=reactor.productivity_bonus
        metrics.reactor_progress=reactor.bonus_progress
        check("shipping-recycler-zero-bonus",near(recycler.productivity_bonus,0))
    end
    if queued>0 then
        local out=recycler.get_output_inventory()
        local gained=out.get_item_count("rocket-fuel")
        out.clear()
        for _,stack in ipairs(surface.find_entities_filtered{type="item-entity",position=recycler.position,radius=5}) do
            if stack.stack.name=="rocket-fuel" then gained=gained+stack.stack.count end
            stack.destroy()
        end
        recovered=recovered+gained
        if gained>0 or recycler.products_finished<queued then last_output=tick end
        if recycler.products_finished==queued and tick-last_output>60 then
            check("native-odd-parts-fuel-return",recovered==5*queued,recovered)
            metrics.recycled_parts,metrics.recovered_fuel=queued,recovered
            return {complete=true,checks=checks,metrics=metrics}
        end
    end
    return {complete=false}
end
return {poll=poll}
