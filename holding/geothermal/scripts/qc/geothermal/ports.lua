-- Native local-buffer migration and actual connected-pipe probes. Supplied fluid
-- is explicit fixture stock, not reservoir production or free power evidence.
local wells=require("scripts/control/geothermal-wells")
local geology=require("scripts/control/geothermal-geology")
local prefix="ei-geothermal-"
local model={}
local function near(a,b) return math.abs(a-b)<math.max(0.001,math.abs(b)*1e-6) end
function model.begin(surface,tick,check)
    surface.request_to_generate_chunks({140,220},2);surface.force_generate_chunk_requests()
    for _,e in ipairs(surface.find_entities_filtered{area={{110,200},{175,250}}}) do if e.type~="character" then e.destroy{raise_destroy=true} end end
    local tiles={};for x=110,175 do for y=200,250 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end;surface.set_tiles(tiles)
    local f={start=tick,probes={}}
    for index,kind in ipairs{"production-wellhead","sealed-loop-head","vent-collector","quench-assembly"} do
        local entity=assert(surface.create_entity{name=prefix..kind,position={112+index*12,220},force="player",raise_built=true})
        local record=assert(geology.state().installations[entity.unit_number]);record.enabled=false
        local output=wells.output_index(entity)
        local connections=output and entity.get_fluid_box_pipe_connections(output)
        check("native-exposed-outlet-"..kind,connections and #connections==1,{storage=output,connections=connections})
        local position=assert(connections[1]).target_position
        local pipe=assert(surface.create_entity{name="pipe",position=position,force="player"})
        local fluid=kind=="quench-assembly" and "steam" or prefix.."hot-brine"
        entity.set_fluid(output,{name=fluid,amount=20,temperature=165})
        f.probes[#f.probes+1]={record=record,pipe=pipe,output=output,fluid=fluid}
    end
    local entity=assert(surface.create_entity{name=prefix.."production-wellhead",position={140,240},force="player",raise_built=true})
    local record=assert(geology.state().installations[entity.unit_number]);record.enabled=false
    local out=record.output_index
    check("native-head-actual-storage-order",out==3 and #entity.get_fluid_box_pipe_connections(2)==0)
    record.treatment_debt=7.25;record.service_debt=0.75;record.pump.energy=12345
    local bore,field=wells.context(record)
    if not field then
        for x=20,40 do field=field or geology.candidate(surface,x,20) end
        assert(field);field.id="native-port-migration";field.position=entity.position;field.last_tick=tick
        geology.state().fields[field.id]=field;record.field_id=field.id;bore.field_id=field.id;field.wells[record.id]=true
    end
    local reserve=field.reserve;local underground=field.fluid
    entity.set_fluid(2,{name=prefix.."hot-brine",amount=120,temperature=300})
    entity.set_fluid(out,{name=prefix.."hot-brine",amount=100,temperature=150})
    record.fluid_port_version=nil
    check("native-legacy-fluid-transfer",wells.prepare_fluid_ports(record))
    local fluid=entity.get_fluid(out)
    check("native-legacy-fluid-mass-and-enthalpy",fluid and near(fluid.amount,220) and near(fluid.amount*(fluid.temperature-25),120*275+100*125) and not entity.get_fluid(2))
    check("native-legacy-no-ledger-recharge",record.treatment_debt==7.25 and record.service_debt==0.75 and record.pump.energy==12345 and field.reserve==reserve and field.fluid==underground)
    local capacity=entity.get_fluid_capacity(out)
    entity.set_fluid(2,{name=prefix.."hot-brine",amount=3,temperature=300})
    entity.set_fluid(out,{name=prefix.."hot-brine",amount=capacity-0.5,temperature=200});record.fluid_port_version=nil
    check("native-legacy-partial-blocks-production",not wells.prepare_fluid_ports(record) and record.state=="legacy-output-blocked")
    check("native-legacy-partial-preserves-stock",near(entity.get_fluid(2).amount,2.5) and near(entity.get_fluid(out).amount,capacity))
    local first=entity.get_fluid(out)
    check("native-legacy-partial-mixed-heat",near(first.amount*(first.temperature-25),(capacity-0.5)*175+0.5*275))
    entity.clear_fluid(out)
    check("native-legacy-retry-after-drain",wells.prepare_fluid_ports(record) and near(entity.get_fluid(out).amount,2.5))
    check("native-legacy-idempotent",wells.prepare_fluid_ports(record) and near(entity.get_fluid(out).amount,2.5))
    entity.set_fluid(2,{name=prefix.."hot-brine",amount=5,temperature=300})
    entity.set_fluid(out,{name="water",amount=100,temperature=15});record.fluid_port_version=nil
    check("native-legacy-incompatible-keeps-both",not wells.prepare_fluid_ports(record) and entity.get_fluid(out).name=="water" and entity.get_fluid(out).amount==100 and entity.get_fluid(2).amount==5)
    entity.set_fluid(out,{name="steam",amount=100,temperature=165})
    record.enabled=true;record.route="steam";record.commissioned=7200;record.last_tick=tick-60
    record.pump.energy=1e7;bore.depth=field.layers[1].depth;entity.set_fluid(1,{name="water",amount=1000})
    wells.step(record,tick)
    check("native-legacy-blocks-normal-enabled-production",record.output==0 and record.rated==0 and record.state=="legacy-output-blocked"
        and entity.get_fluid(1).amount==1000 and entity.get_fluid(2).amount==5)
    entity.clear_fluid(1);entity.clear_fluid(2);entity.clear_fluid(out)
    entity.set_recipe(prefix.."service-stock")
    check("native-origin-recipe-change-accepted",entity.get_recipe() and entity.get_recipe().name==prefix.."service-stock")
    local resolved=wells.output_index(entity)
    local ready=wells.prepare_fluid_ports(record)
    check("native-origin-recipe-revalidates-storage",record.output_index==resolved and (resolved~=nil or not ready and record.state=="invalid-fluid-layout"))
    entity.set_recipe(nil)
    check("native-origin-cleared-recipe-recovers",wells.prepare_fluid_ports(record) and record.output_index==3)
    entity.destroy{raise_destroy=true}
    local skid=assert(surface.create_entity{name=prefix.."service-skid",position={160,240},force="player",raise_built=true})
    local sterilant
    for index=1,skid.fluids_count do local filter=skid.get_fluid_filter(index)
        if filter and filter.name==prefix.."sterilant" then sterilant=index end
    end
    assert(sterilant,"Skid native sterilant input missing")
    local connector=skid.get_fluid_box_pipe_connections(sterilant)[1]
    local pipe=assert(surface.create_entity{name="pipe",position=connector.target_position,force="player"})
    pipe.add_fluid_segment_fluid(1,{name=prefix.."treatment-compound",amount=50,temperature=25})
    local port=wells.fluid_port(skid,sterilant)
    check("native-port-rejects-wrong-input-filter",not port.fluid and wells.port_take(port,10)==0
        and wells.port_write(port,prefix.."treatment-compound",10,25)==0 and pipe.get_fluid_segment_fluid(1).amount==50)
    pipe.clear_fluid(1);pipe.add_fluid_segment_fluid(1,{name=prefix.."sterilant",amount=50,temperature=25})
    port=wells.fluid_port(skid,sterilant)
    local removed=wells.port_take(port,10);local refunded=wells.port_write(port,prefix.."sterilant",removed,25)
    check("native-port-refund-captured-filtered-source",removed==10 and refunded==10 and pipe.get_fluid_segment_fluid(1).amount==50)
    pipe.destroy();skid.destroy{raise_destroy=true}
    return f
end
function model.step(f,tick,check)
    if f.complete or tick-f.start<120 then return end
    for _,probe in ipairs(f.probes) do
        local fluid=probe.pipe.get_fluid_segment_fluid(1)
        check("native-real-pipe-delivery-"..probe.record.kind,fluid and fluid.name==probe.fluid and fluid.amount>0,fluid)
        probe.record.entity.destroy{raise_destroy=true};probe.pipe.destroy()
    end
    f.complete=true
end
return model


