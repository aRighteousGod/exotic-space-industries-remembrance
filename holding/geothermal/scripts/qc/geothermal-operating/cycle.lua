-- Continuation of the native Nauvis journey: operator changes and real loads.
-- Blackout uses disabled native generators and finite steam storage, allowing
-- the shipped pumping buffer to run down without writing its energy directly.
local model={}
local prefix="ei-geothermal-"
local phases={{"overdrive",120},{"blocked-output",120},{"return-recovery",120},
    {"blackout",600},{"restart",180},{"service-starvation",120},{"service-recovery",240},{"late-overdrive",120},{"closed-recovery",180}}
function model.begin(f,tick)
    f.phase="cycle";f.complete=false;f.cycle_index=0;f.cycle_tick=tick;f.measurements.operating_cases={}
end
local function enter(f,tick,make,pipe,inlet)
    f.cycle_index=f.cycle_index+1
    local name=phases[f.cycle_index][1]
    f.cycle_tick=tick;f.cycle_name=name
    f.discarded_treatment=0;f.discarded_packs=0;f.discarded_grid_j=0
    if name=="overdrive" or name=="late-overdrive" then f.record.permitted=1.5;f.record.request=1.5
    elseif name=="blocked-output" then
        f.record.request=1
        for _,generator in ipairs(f.generators) do generator.disabled_by_script=true end
    elseif name=="return-recovery" then for _,generator in ipairs(f.generators) do generator.disabled_by_script=false end
    elseif name=="blackout" then
        for _,generator in ipairs(f.generators) do generator.disabled_by_script=true end
        local x,y=f.x-41,f.y+2;pipe(x,y)
        for py=f.y+3,f.y+44 do pipe(x,py) end
        for px=f.x-40,f.x-22 do pipe(px,f.y+2) end
        f.blackout_tanks={}
        local steam=prototypes.fluid.steam
        local stock=f.steam_feed.get_fluid_segment_fluid(1)
        local free=f.steam_feed.get_fluid_segment_capacity(1)-(stock and stock.amount or 0)
        local needed=f.record.pump.energy/0.02/(steam.heat_capacity*(165-steam.default_temperature))*1.05+1000
        f.blackout_room_required=needed;f.blackout_room_prepared=free
        for _,dy in ipairs{35,41} do
            if free>=needed then break end
            for px=f.x-40,f.x+32 do pipe(px,f.y+dy+3) end
            for dx=-35,31,6 do
                if free>=needed then break end
                local tank=make("storage-tank",f.x+dx,f.y+dy);f.blackout_tanks[#f.blackout_tanks+1]=tank
                local target=inlet(tank,1,{x=f.x+dx,y=f.y+dy+5})
                for py=target.y,f.y+dy+2 do pipe(target.x,py) end
                free=free+tank.get_fluid_capacity(1)
            end
        end
        f.blackout_room_prepared=free
        assert(free>=needed,"Blackout test needs enough finite native steam storage for the real pump buffer")
        -- External startup grid remains zero, as throughout the baseline.
    elseif name=="restart" then
        for _,generator in ipairs(f.generators) do generator.disabled_by_script=false end
        f.power.power_production=10e6
    elseif name=="service-starvation" then
        local removed=f.skid.remove_fluid(1,1e9)
        f.discarded_treatment=removed and removed.amount or 0
        f.discarded_packs=f.skid.get_inventory(defines.inventory.crafter_input).remove{name=prefix.."service-pack",count=10000}
    elseif name=="service-recovery" then
        f.skid.set_fluid(1,{name=prefix.."treatment-compound",amount=1000})
        f.imports[prefix.."treatment-compound"]=f.imports[prefix.."treatment-compound"]+1000
        local added=f.skid.get_inventory(defines.inventory.crafter_input).insert{name=prefix.."service-pack",count=10}
        f.imports[prefix.."service-pack"]=f.imports[prefix.."service-pack"]+added
    elseif name=="closed-recovery" then f.record.enabled=false end
end
function model.step(f,tick,check,snapshot,feed,make,pipe,inlet)
    feed(f.water_feed,1,"water",1000,15)
    f.thermal_j=f.thermal_j+f.record.output
    if f.cycle_index==0 then enter(f,tick,make,pipe,inlet);f.case_start=snapshot(tick) end
    local elapsed=(tick-f.cycle_tick)/60
    if f.cycle_name=="restart" and elapsed==15 then f.power.power_production=0;f.discarded_grid_j=f.power.energy;f.power.energy=0 end
    if f.cycle_name=="blackout" and elapsed==1 then
        local fluid=f.steam_feed.get_fluid_segment_fluid(1)
        local free=f.steam_feed.get_fluid_segment_capacity(1)-(fluid and fluid.amount or 0)
        local steam=prototypes.fluid.steam
        check("blackout-native-connected-storage-room",free>=f.record.pump.energy/0.02/(steam.heat_capacity*(165-steam.default_temperature)),free)
    end
    if elapsed<phases[f.cycle_index][2] then return {complete=false} end
    local start,finish=f.case_start,snapshot(tick)
    finish.seconds=elapsed;finish.thermal_w=(finish.thermal_j-start.thermal_j)/elapsed
    finish.gross_w=(finish.generator_j-start.generator_j)/elapsed
    finish.reserve_change_j=finish.reserve_j-start.reserve_j
    finish.treatment_consumed=start.treatment_stock-finish.treatment_stock
    finish.service_consumed=start.service_stock-finish.service_stock
    finish.pumping_w=(finish.electricity[prefix.."pump-buffer"].consumption-start.electricity[prefix.."pump-buffer"].consumption)/elapsed
    local processing=0
    for _,name in ipairs{"exchanger","service-skid"} do
        processing=processing+finish.electricity[prefix..name].consumption-start.electricity[prefix..name].consumption
    end
    finish.processing_w=processing/elapsed
    finish.net_w=finish.gross_w-finish.pumping_w-finish.processing_w
    finish.external_grid_j=finish.electricity["electric-energy-interface"].production-start.electricity["electric-energy-interface"].production
    finish.discarded_grid_j=f.discarded_grid_j
    finish.discarded_treatment=f.discarded_treatment;finish.discarded_packs=f.discarded_packs
    f.measurements.operating_cases[f.cycle_name]={start=start,finish=finish}
    local name=f.cycle_name
    if name=="overdrive" then
        check("operation-native-150-percent",finish.thermal_w>f.field.sustainable*1.45,finish)
        check("operation-overdrive-draws-reserve",finish.reserve_change_j<0,finish.reserve_change_j)
        local normal=f.measurements.direct_steam.operating_treatment_consumed/f.measurements.direct_steam.operating_thermal_w/300
        local intensity=finish.treatment_consumed/(finish.thermal_w*elapsed)/normal
        check("operation-overdrive-service-intensity",intensity>10.5 and intensity<11.1,intensity)
    elseif name=="blocked-output" then
        check("operation-blocked-native-output-stops",f.record.output==0 and f.record.state=="output-blocked",finish)
        check("operation-blockage-recovers-drawn-reserve",finish.reserve_j>start.reserve_j,finish)
    elseif name=="return-recovery" then check("operation-native-output-restarts",f.record.output>0 and f.record.state=="operating",finish)
    elseif name=="blackout" then
        check("operation-real-blackout-trips",f.record.state=="no-pumping-power" and f.record.output==0,finish)
        check("operation-blackout-no-rupture",not f.bore.lost and not f.bore.damaged and f.field.damage==0)
    elseif name=="restart" then check("operation-blackout-recovery",f.record.output>0 and f.record.state=="operating",finish)
    elseif name=="service-starvation" then check("operation-native-service-starvation",f.record.starved and f.record.condition<start.condition,finish)
    elseif name=="service-recovery" then check("operation-native-service-recovery",not f.record.starved and f.record.condition>start.condition,finish)
    elseif name=="late-overdrive" then check("operation-recovery-starts-with-real-deficit",finish.reserve_j<f.field.reserve_capacity-1,finish)
    elseif name=="closed-recovery" then
        local expected=math.min(f.field.reserve_capacity,start.reserve_j+f.field.sustainable*elapsed)
        check("operation-closed-field-recovers",f.record.output==0 and start.reserve_j<f.field.reserve_capacity-1
            and finish.reserve_j>start.reserve_j and math.abs(finish.reserve_j-expected)<1,finish)
        check("operation-controlled-no-rupture",f.field.damage==0 and not f.bore.lost)
    end
    if f.cycle_index==#phases then
        helpers.write_file("geothermal-operating-cycle.json",helpers.table_to_json(f.measurements),false)
        return {complete=true,checks=f.native_checks,metrics={measurements=f.measurements,construction=f.construction}}
    end
    enter(f,tick,make,pipe,inlet);f.case_start=snapshot(tick)
    return {complete=false}
end
return model
