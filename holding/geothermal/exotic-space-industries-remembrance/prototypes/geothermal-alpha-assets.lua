--==============================================================================
-- ESIR FILE MAP
-- owns: generated alpha geothermal atlas dimensions and source roles
-- loaded_by: prototypes/geothermal-graphics.lua
-- cadence: data-final-fixes
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: integrate-alpha.py with alpha-assets.json
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
-- Generated alpha placeholders. Strict geometry/pipe/animation approval is deferred.
return {machines={
    {name="survey-station",kind="assembling-machine",stem="geothermal-survey-station",width=289,height=236,scale=0.41068840026855469,shift={0.37860336899757385,-0.46202445030212402},glow=true},
    {name="thermal-lance-rig",kind="assembling-machine",stem="geothermal-thermal-lance-rig",width=255,height=248,scale=1.4393348066430343,shift={1.0120322859208835,-0.85460504144430161},glow=true},
    {name="abyssal-boring-rig",kind="assembling-machine",stem="geothermal-abyssal-boring-rig",width=256,height=248,scale=1.4393348066430343,shift={1.0345218922746811,-0.85460504144430161},glow=true},
    {name="production-wellhead",kind="assembling-machine",stem="geothermal-production-wellhead",width=227,height=227,scale=0.5,shift={0.1796875,-0.1953125},glow=true},
    {name="reinjection-wellhead",kind="assembling-machine",stem="geothermal-reinjection-wellhead",width=240,height=227,scale=0.5,shift={0.28125,-0.1953125},glow=true},
    {name="sealed-loop-head",kind="assembling-machine",stem="geothermal-sealed-loop-head",width=227,height=227,scale=0.5,shift={0.1796875,-0.1953125},glow=true},
    {name="heat-export-head",kind="heat-pipe",stem="geothermal-heat-export-head",width=231,height=221,scale=0.5,shift={0.2578125,-0.1796875},glow=true},
    {name="exchanger",kind="assembling-machine",stem="geothermal-exchanger",width=352,height=327,scale=0.54428627930189433,shift={0.39120576324823658,-0.19560288162411829},glow=true},
    {name="binary-turbine",kind="generator",stem="geothermal-binary-turbine",width=374,height=291,scale=0.66523876315669017,shift={0.41577422697293137,-0.42616858264725466},glow=true},
    {name="condensing-turbine",kind="generator",stem="geothermal-condensing-turbine",width=352,height=280,scale=0.5,shift={0.3125,-0.453125},glow=true},
    {name="service-skid",kind="assembling-machine",stem="geothermal-service-skid",width=226,height=228,scale=0.5,shift={0.171875,-0.1875},glow=true},
    {name="relief-stack",kind="assembling-machine",stem="geothermal-relief-stack",width=235,height=206,scale=0.5,shift={0.3203125,-0.53125},glow=true},
    {name="vent-collector",kind="assembling-machine",stem="geothermal-vent-collector",width=298,height=285,scale=0.5,shift={0.734375,-0.6484375},glow=true},
    {name="containment-pylon",kind="assembling-machine",stem="geothermal-containment-pylon",width=167,height=143,scale=0.5,shift={0.3046875,-0.3828125},glow=true},
    {name="quench-assembly",kind="assembling-machine",stem="geothermal-quench-assembly",width=309,height=287,scale=0.625,shift={0.400390625,-0.205078125},glow=true},
    {name="anomalous-separator",kind="assembling-machine",stem="geothermal-anomalous-separator",width=373,height=364,scale=0.66762724989338929,shift={0.26079189448960516,-0.18777016403251573},glow=true},
    {name="anomalous-converter",kind="generator",stem="geothermal-anomalous-converter",width=372,height=364,scale=0.66762724989338929,shift={0.27122357026918936,-0.18777016403251573},glow=true},
    {name="cultivation-vessel",kind="assembling-machine",stem="geothermal-cultivation-vessel",width=406,height=329,scale=0.50037668081033648,shift={0.69583632175187426,-0.79747533504147383},glow=true},
},wall={
    ["single"]={stem="geothermal-sterile-barrier-single",width=120,height=96,scale=0.375,shift={0.1875,-0.24609375},glow=true},
    ["straight_horizontal"]={stem="geothermal-sterile-barrier-straight-horizontal",width=139,height=96,scale=0.375,shift={0.240234375,-0.24609375},glow=true},
    ["straight_vertical"]={stem="geothermal-sterile-barrier-straight-vertical",width=120,height=141,scale=0.375,shift={0.1875,-0.263671875},glow=true},
    ["ending_left"]={stem="geothermal-sterile-barrier-ending-left",width=134,height=96,scale=0.375,shift={0.26953125,-0.24609375},glow=true},
    ["ending_right"]={stem="geothermal-sterile-barrier-ending-right",width=125,height=96,scale=0.375,shift={0.158203125,-0.24609375},glow=true},
},rigs={
    {name="advanced-boring-rig",body={width=620,height=604,scale=0.49991040274037013,shift={1.2497760068509254,-1.1404206062514692}},motion={width=228,height=147,scale=0.49991040274037013,shift={0,-0.97638750535228536}}},
}}
