local esir="exotic-space-industries-remembrance"
local fixture="esir-qc-native-tests"
local function call(method,owner,...) return remote.call("parallax-radar",method,owner,...) end
local function count(surface,prefix)
    return surface.count_entities_filtered{name={prefix.."-sweeping-radar-visual-1",prefix.."-sweeping-radar-visual-2"}}
end
return {poll=function(tick)
    if not storage.parallax_started then
        local surface=game.create_surface("parallax-budget",{})
        surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
        assert(settings.global["ei-max_updates_per_tick-runtime"].value==1,"fixture entity allowance")
        storage.parallax_started=tick
        storage.parallax_surface=surface
        for i=1,3 do
            for row,prefix in ipairs{"ei","qc-parallax"} do
                local radar=assert(surface.create_entity{name=prefix.."-sweeping-radar",position={8*i,row*8},force="player",raise_built=true})
                if row==1 then storage.parallax_entity=radar end
            end
        end
    end
    local age=tick-storage.parallax_started
    local surface=storage.parallax_surface
    if age==0 then
        assert(call("step",fixture,tick,1));assert(not call("step",fixture,tick,1))
        assert(count(surface,"qc-parallax")==1)
    elseif age==1 then
        assert(count(surface,"qc-parallax")==1,"external fleet advanced without a call")
        assert(count(surface,"ei")==1,"ESIR exceeded its distinct entity limit")
    elseif age==2 or age==3 then call("step",fixture,tick,1)
    elseif age>=4 then
        return {complete=true,checks={
            {name="existing-esir-id",passed=call("get_registration",esir).chassis[1].name=="ei-sweeping-radar"},
            {name="fleet-isolation",passed=call("get_settings",fixture,storage.parallax_entity)==nil},
            {name="independent-rotations",passed=count(surface,"ei")==3 and count(surface,"qc-parallax")==3},
            {name="circuit-report",passed=type(call("get_report",esir,storage.parallax_entity))=="table"},
            {name="inert-direct-placement",passed=prototypes.item["qc-parallax-phased-array-radar"].place_result.name=="qc-parallax-phased-array-radar"}}}
    end
end}
