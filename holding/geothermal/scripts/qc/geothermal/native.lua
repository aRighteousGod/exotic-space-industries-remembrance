local support=require("support")
local checks={}
local fixture={}
local function check(name,passed,detail) checks[#checks+1]={name=name,passed=not not passed,detail=detail} end
return {poll=function(tick)
    local runtime=remote.call("esir-geothermal-native","step",tick)
    if support.phase()~="candidate" or support.config.checkpoint then return runtime end
    if not fixture.start then
        fixture.start=tick
        for _,row in ipairs(prototypes.mod_data["esir-qc-geothermal"].data.checks) do checks[#checks+1]=row end
        local surface=game.create_surface("geothermal-native",{width=64,height=64})
        surface.request_to_generate_chunks({0,0},1);surface.force_generate_chunk_requests();fixture.surface=surface
        local tiles={};for x=-15,15 do for y=-15,15 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        surface.set_tiles(tiles)
        fixture.generator=assert(surface.create_entity{name="ei-geothermal-binary-turbine",position={0,0},force="player"})
        local pole=assert(surface.create_entity{name="substation",position={4,0},force="player"})
        local load=assert(surface.create_entity{name="electric-energy-interface",position={4,4},force="player"})
        load.power_production=0;load.power_usage=30e6;load.electric_buffer_size=30e6;fixture.load=load
        fixture.generator.set_fluid(1,{name="ei-geothermal-energized-working-fluid",amount=100,temperature=250})
        fixture.initial=fixture.generator.get_fluid(1).amount
        fixture.heat=assert(surface.create_entity{name="ei-geothermal-heat-export-head",position={-5,0},force="player"})
        fixture.heat.temperature=100
        check("native-heat-buffer-write",math.abs(fixture.heat.temperature-100)<0.001)
        check("quality-profile-loaded",prototypes.entity["ei-geothermal-boring-rig-worker"]~=nil)
    elseif tick-fixture.start==120 then
        local input=fixture.generator.get_fluid(1);local output=fixture.generator.get_fluid(2)
        local remaining=input and input.amount or 0
        check("native-binary-generation-consumed",remaining<fixture.initial,remaining)
        check("native-binary-spent-fluid",output and output.name=="ei-geothermal-binary-working-fluid")
        check("native-binary-mass",output and math.abs((output.amount+remaining)-fixture.initial)<0.001,output and output.amount)
        check("native-binary-return-temperature",output and math.abs(output.temperature-25)<0.001)
    end
    if runtime.complete then
        for _,row in ipairs(runtime.checks) do checks[#checks+1]=row end
        return {complete=true,checks=checks}
    end
    return {complete=false}
end}
