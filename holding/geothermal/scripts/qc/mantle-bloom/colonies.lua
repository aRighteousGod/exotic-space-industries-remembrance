-- Controlled native colony probes complement the real 30/180-second rescue fixture.
-- Explicit fixture biomass is seed mass, never presented as earned industrial food.
local bloom=require("scripts/control/mantle-bloom")
local config=require("lib/geothermal-config")
local scheduler=require("lib/runtime-scheduler")
return function(surface,tick,check,conservation)
    surface.request_to_generate_chunks({128,128},3);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{area={{64,64},{192,192}},type={"tree","simple-entity","resource"}}) do entity.destroy() end
    local tiles={};for x=64,192 do for y=64,192 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
    local s=bloom.state();local colony=assert(bloom.release(surface,{x=128,y=128},game.forces.player,tick,1e9))
    local root_id=next(colony.roots);local root=s.members[root_id].entity
    local function seed(amount)
        local delta=amount-colony.biomass
        colony.stock=colony.stock+delta;colony.seed_biomass=colony.seed_biomass+delta;colony.biomass=amount
        colony.stage=config.bloom_stage(amount);colony.heat=1e9
    end
    seed(127);bloom.qc.organ_step(colony,tick)
    check("stage-one-no-brood",colony.mobile_count==0)
    seed(128);bloom.qc.organ_step(colony,tick)
    check("stage-two-brood-spends-mass",colony.mobile_count==1 and colony.stock==56)
    conservation(colony,"stage-two")
    seed(20000);colony.stage=3
    for i=1,200 do bloom.qc.grow(colony,tick+i) end
    local roots=0;for _ in pairs(colony.roots) do roots=roots+1 end
    check("stage-three-connected-secondary-root",roots>=2,roots)
    check("growth-occupied-order-bounded",#colony.cell_order==colony.occupied and colony.occupied<=200)
    conservation(colony,"stage-three")
    colony.stage=4
    for i=201,400 do bloom.qc.grow(colony,tick+i) end
    local kinds={};for id in pairs(colony.organs) do kinds[s.members[id].kind]=true end
    check("stage-four-three-fixed-imitation-organs",kinds.siphon and kinds["brood-loom"] and kinds.furnace,kinds)
    conservation(colony,"stage-four")

    -- Fill exact native membership caps through the same paid admission path.
    for i=1,128 do
        local position={x=68+(i%16)*7,y=68+math.floor(i/16)*7}
        bloom.qc.spawn(colony,"node",position,16,tick)
    end
    check("stationary-organ-cap-64",colony.organ_count==64,colony.organ_count)
    local before=colony.stock
    check("organ-cap-rejects-without-debit",not bloom.qc.spawn(colony,"node",{x=190,y=190},16,tick) and colony.stock==before)
    for i=1,160 do bloom.qc.spawn(colony,"scavenger",{x=65+(i%24)*5,y=165+math.floor(i/24)*3},8,tick) end
    check("mobile-cap-96",colony.mobile_count==96,colony.mobile_count)
    before=colony.stock
    check("mobile-cap-rejects-without-debit",not bloom.qc.spawn(colony,"scavenger",{x=190,y=190},8,tick) and colony.stock==before)
    conservation(colony,"caps")

    local member=s.members[root_id];local mass=member.mass;local total=colony.biomass
    colony.organ_cursor=0;colony.saturated=true;bloom.qc.organ_step(colony,tick)
    check("cap-investment-redistributes-existing-mass",member.mass>mass and colony.biomass==total)
    conservation(colony,"cap-investment")

    local siphon
    for id in pairs(colony.organs) do if s.members[id].kind=="siphon" then siphon=s.members[id].entity;break end end
    if siphon then
        local pos={x=siphon.position.x+7,y=siphon.position.y}
        local pipe=surface.create_entity{name="storage-tank",position=pos,force="player"}
        if pipe then
            pipe.set_fluid(1,{name="steam",amount=100,temperature=500})
            colony.heat=0;local energy=prototypes.fluid.steam.heat_capacity*(500-25)
            bloom.qc.feed(colony,siphon.position,tick,true)
            local remaining=pipe.get_fluid(1)
            check("siphon-debits-real-local-enthalpy",remaining and remaining.amount<100 and math.abs(colony.heat-(100-remaining.amount)*energy)<1)
            check("siphon-range-does-not-encase-at-seven-tiles",not s.encasements[pipe.unit_number])
            pipe.destroy()
        else check("siphon-native-tank-fixture",false) end
    end

    local key=colony.cell_order[2];local cell=colony.cells[key];local count=colony.occupied
    cell.entity.die(game.forces.player)
    check("reclaimed-ground-removes-dense-membership",colony.occupied==count-1 and #colony.cell_order==colony.occupied and not colony.cells[key])
    for index,owned in ipairs(colony.cell_order) do check("live-cell-index-"..index,colony.cells[owned].index==index) end
    conservation(colony,"reclaimed")
    -- Repeated connectivity work is bounded to one candidate/member per visit.
    for _=1,5000 do if not colony.connectivity then break end;bloom.qc.connectivity_step(colony,tick) end
    check("connectivity-walk-terminates",not colony.connectivity)
    root.die(game.forces.player)
    check("secondary-root-survives-primary-loss",next(colony.roots)~=nil)
    for _=1,5000 do if not colony.connectivity then break end;bloom.qc.connectivity_step(colony,tick) end
    check("connected-secondary-colony-survives",colony.occupied>0 and not colony.connectivity)
    conservation(colony,"secondary-root")
    local ids={};for id in pairs(colony.roots) do ids[#ids+1]=id end
    for _,id in ipairs(ids) do s.members[id].entity.die(game.forces.player) end
    for _=1,5000 do if not colony.connectivity then break end;bloom.qc.connectivity_step(colony,tick) end
    check("rootless-ground-reclaims",colony.occupied==0 and #colony.cell_order==0)
    before=colony.stock;colony.heat=1e9;colony.next_starve=0
    bloom.qc.step(colony,tick+600)
    check("rootless-stock-starves-with-heat",colony.stock<before)
    local detached=true;for id in pairs(colony.organs) do detached=detached and s.members[id].detached end
    check("rootless-organs-detach",detached)
    conservation(colony,"rootless")

    -- A queued candidate disconnected by reclamation must not seed an island.
    local isolated={x=190,y=190,key="190:190",root=ids[1]}
    scheduler.queue_push_unique(colony.frontier,isolated.key,isolated)
    before=colony.stock;bloom.qc.grow(colony,tick+601)
    check("orphan-frontier-cannot-create-mass",colony.stock==before and colony.occupied==0)
    check("industrial-material-value-capped",bloom.material_value(assert(surface.create_entity{name="ei-geothermal-abyssal-boring-rig",position={184,112},force="player"}))==64)
end
