-- Native placement regression with controlled protection callbacks. The actual
-- root destination and resource ledgers are observed through production owners.
local bloom = require("scripts/control/mantle-bloom")
local geothermal = require("scripts/control/geothermal")
local incidents = require("scripts/control/geothermal-incidents")
local prefix = "ei-geothermal-"

---@param surface LuaSurface
---@param tick MapTick
---@param check fun(name:string, passed:boolean, detail:any)
return function(surface, tick, check)
    local origin = {x=352, y=352}
    surface.request_to_generate_chunks(origin, 2)
    surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{
        area={{320,320},{384,384}}, type={"tree","simple-entity","resource","cliff"},
    }) do entity.destroy() end
    local tiles = {}
    for x=320,384 do
        for y=320,384 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end
    end
    surface.set_tiles(tiles)
    local rig = assert(surface.create_entity{
        name=prefix.."abyssal-boring-rig",position=origin,force="player",raise_built=true,
    })
    origin = rig.position
    local candidate = surface.find_non_colliding_position("ei-mantle-bloom-root", origin, 16, 1)
    check("root-origin-is-occupied", not surface.can_place_entity{name="ei-mantle-bloom-root",position=origin})
    check("nearby-native-root-position-exists", candidate~=nil)
    local original_owners = bloom.qc.get_owners()
    local protected_calls = 0
    bloom.configure{protected_site=function(_, position)
        local protected = math.abs(position.x-origin.x)>0.01 or math.abs(position.y-origin.y)>0.01
        if protected then protected_calls=protected_calls+1 end
        return protected
    end}
    local initial_colonies = table_size(bloom.state().colonies)
    local released = bloom.release(surface, origin, game.forces.player, tick, 24e6)
    check("actual-root-destination-respects-protection", released==nil and protected_calls>0)
    check("rejected-root-has-no-colony-or-entity", table_size(bloom.state().colonies)==initial_colonies
        and surface.count_entities_filtered{name="ei-mantle-bloom-root",position=origin,radius=20}==0)

    local state = geothermal.geology.state()
    local installation = state.installations[rig.unit_number]
    local bore = state.bores[installation.bore_id]
    local field = assert(geothermal.geology.candidate(surface, 0, 0, true))
    field.id="qc-protected-biological-seal"
    field.position=origin
    field.last_tick=tick
    field.geological_limit=25000
    field.absolute_limit=32000
    field.biological_seal=20800
    state.fields[field.id]=field
    local previous=state.fields[installation.field_id]
    if previous then previous.wells[installation.id]=nil end
    bore.field_id=field.id
    installation.field_id=field.id
    field.wells[installation.id]=true
    bore.depth=20900
    bore.casing=4
    bore.deep_completion=true
    local reserve=field.reserve
    incidents.penetrated(installation,bore,field,tick)
    check("failed-release-retains-unopened-biological-seal", not bore.biological_opened)
    check("failed-release-restores-seed-heat", field.reserve==reserve)
    check("failed-release-still-closes-damaged-bore", bore.damaged and not installation.enabled)
    bore.damaged=false
    installation.enabled=true
    geothermal.wells.step(installation,tick)
    check("reopened-bore-rechecks-blocked-breach", bore.damaged and not installation.enabled and not bore.biological_opened)
    bloom.configure(original_owners)
    bore.damaged=false
    installation.enabled=true
    geothermal.wells.step(installation,tick)
    local resumed_colony=bloom.nearby_colony(surface,origin)
    check("uncontained-restart-releases-on-valid-ground", bore.biological_opened and resumed_colony~=nil
        and table_size(bloom.state().colonies)==initial_colonies+1)
    if resumed_colony then
        for id in pairs(resumed_colony.roots) do
            local member=bloom.state().members[id]
            if member and member.entity.valid then member.entity.die(game.forces.player) end
        end
        resumed_colony.lost_biomass=resumed_colony.lost_biomass+resumed_colony.stock
        resumed_colony.biomass=resumed_colony.biomass-resumed_colony.stock
        resumed_colony.stock=0
    end

    local colony=assert(bloom.release(surface,{x=328,y=328},game.forces.player,tick,1e9))
    colony.stock=colony.stock+1000
    colony.seed_biomass=colony.seed_biomass+1000
    colony.biomass=colony.biomass+1000
    local blocked={x=376,y=376}
    bloom.configure{protected_site=function(_,position)
        return math.abs(position.x-blocked.x)<1 and math.abs(position.y-blocked.y)<1
    end}
    for _,kind in ipairs{"root","node","siphon","brood-loom","furnace","scavenger"} do
        local stock,heat=colony.stock,colony.heat
        local body=bloom.qc.spawn(colony,kind,blocked,16,tick)
        check("protected-destination-rejects-"..kind, body==nil and colony.stock==stock and colony.heat==heat)
    end
    bloom.configure{sterile=function(_,position,observed_tick)
        return observed_tick==tick and math.abs(position.x-blocked.x)<1 and math.abs(position.y-blocked.y)<1
    end}
    check("sterile-destination-rejects-secondary-root", not bloom.qc.spawn(colony,"root",blocked,256,tick))
    bloom.configure(original_owners)
    for id in pairs(colony.roots) do
        local member=bloom.state().members[id]
        if member and member.entity.valid then member.entity.die(game.forces.player) end
    end
    colony.lost_biomass=colony.lost_biomass+colony.stock
    colony.biomass=colony.biomass-colony.stock
    colony.stock=0
    rig.destroy{raise_destroy=true}
end
