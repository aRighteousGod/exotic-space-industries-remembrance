-- Native objects with controlled legacy/paused/encased state isolate helper custody.
local geothermal=require("scripts/control/geothermal")
local config=require("lib/geothermal-config")
local scheduler=require("lib/runtime-scheduler")
local wells,geology=geothermal.wells,geothermal.geology
local prefix="ei-geothermal-"

---@param tick MapTick
---@param check function
return function(tick,check)
    local surface=game.planets.nauvis.surface
    surface.request_to_generate_chunks({1280,256},3);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{area={{1220,240},{1340,280}},type={"tree","simple-entity","resource"}}) do entity.destroy() end
    local tiles={};for x=1220,1340 do for y=240,280 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
    local records={};local kinds={};for kind in pairs(config.pump_helpers) do kinds[#kinds+1]=kind end;table.sort(kinds)
    local s=geology.state()
    local function legacy(record,energy)
        record.pump.destroy{raise_destroy=false}
        local entity=record.entity
        record.pump=assert(surface.create_entity{name=config.legacy_pump_helper,position=entity.position,
            force=entity.force,quality=entity.quality})
        record.pump.energy=energy
        return record.pump
    end
    for index,kind in ipairs(kinds) do
        local entity=assert(surface.create_entity{name=prefix..kind,position={1220+index*12,256},force="player",
            quality=prototypes.quality.rare and "rare" or "normal",raise_built=true})
        local record=assert(s.installations[entity.unit_number]);records[kind]=record;record.enabled=false
        check("power-owner-new-"..kind,record.pump.name==config.pump_helpers[kind])
        record.condition=73;record.commissioned=321;record.service_debt=0.125;record.treatment_debt=2.5
        local old=legacy(record,123456+index)
        wells.step(record,tick)
        check("power-legacy-retired-"..kind,not old.valid)
        check("power-energy-custody-"..kind,record.pump.energy==123456+index)
        check("power-owner-context-"..kind,record.pump.name==config.pump_helpers[kind]
            and record.pump.force==entity.force and record.pump.quality==entity.quality
            and record.pump.position.x==entity.position.x and record.pump.position.y==entity.position.y
            and not record.pump.destructible and not record.pump.minable_flag,
            {body=entity.position,helper=record.pump.position,body_quality=entity.quality.name,helper_quality=record.pump.quality.name})
        check("power-installation-custody-"..kind,s.installations[record.id]==record and record.condition==73
            and record.commissioned==321 and record.service_debt==0.125 and record.treatment_debt==2.5)
        local unit=record.pump.unit_number
        wells.step(record,tick)
        check("power-reconcile-once-"..kind,record.pump.unit_number==unit and record.pump.energy==123456+index)
    end

    local producer,receiver=records["production-wellhead"],records["reinjection-wellhead"]
    producer.pair=receiver.id;receiver.pair=producer.id
    scheduler.deadline_remove(s.queue,receiver.id)
    local old_producer,old_receiver=legacy(producer,234567),legacy(receiver,345678)
    local enabled=settings.global["ei-geothermal-enabled"].value
    settings.global["ei-geothermal-enabled"]={value=false}
    wells.step(producer,tick)
    check("power-paused-pair-migrates",not old_producer.valid and not old_receiver.valid
        and producer.pump.energy==234567 and receiver.pump.energy==345678
        and producer.pair==receiver.id and receiver.pair==producer.id)
    settings.global["ei-geothermal-enabled"]={value=enabled}

    -- Only the guard's valid cocoon handle is relevant here; this does not claim
    -- to exercise Bloom's independent native capture lifecycle.
    local sealed=records["sealed-loop-head"]
    local cocoon=assert(surface.create_entity{name="stone-wall",position={1280,275},force="player"})
    storage.ei.mantle_bloom.encasements[sealed.id]={cocoon=cocoon}
    local encased_old=legacy(sealed,456789)
    wells.step(sealed,tick)
    check("power-encased-guard-migrates",not encased_old.valid and sealed.pump.energy==456789 and sealed.state=="encased")
    storage.ei.mantle_bloom.encasements[sealed.id]=nil;cocoon.destroy()

    -- A legacy runtime capacity larger than the target must not silently clip
    -- energy. Native entities exercise rollback and retry without mocks.
    local old=legacy(sealed,0)
    old.electric_buffer_size=100000000;old.energy=75000000
    check("power-clipped-transfer-retains-original",not wells.prepare_power_helper(sealed)
        and sealed.pump==old and old.valid and old.energy==75000000
        and surface.count_entities_filtered{name=config.pump_helpers[sealed.kind],position=sealed.entity.position,radius=0.1}==0)
    old.energy=567890
    check("power-retry-preserves-energy",wells.prepare_power_helper(sealed) and not old.valid and sealed.pump.energy==567890)
    sealed.pump.destroy{raise_destroy=false}
    check("power-missing-helper-empty",wells.prepare_power_helper(sealed) and sealed.pump.energy==0)

    for kind,record in pairs(records) do
        local pump=record.pump
        record.entity.destroy{raise_destroy=true}
        check("power-removal-cleans-"..kind,not pump.valid and not s.installations[record.id])
    end
end
