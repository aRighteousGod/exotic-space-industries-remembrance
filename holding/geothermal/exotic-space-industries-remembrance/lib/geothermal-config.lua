--==============================================================================
-- ESIR FILE MAP
-- owns: stage-safe geothermal catalogue, balance and bounded work presets
-- loaded_by: settings.lua, prototypes/geothermal.lua, geothermal runtime modules
-- cadence: settings, data and control load
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: none
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
-- Stage-safe catalogue. Heat is stored in joules, power in watts, depth in metres.
local config = {
    version=1, cell_size=512, maximum_radius=128, survey_radius=256,
    fluid_quantum=1/2^24, -- Native 2.1.24 FluidAmount fixed-point resolution.
    survey_ticks=3600, survey_fluid=120, commissioning_ticks=7200,
    reserve_seconds=1800, maximum_request=1.5, pair_budget=32, growth_budget=16,
    stress_warning=40, stress_activity=60, stress_trip=80, stress_rupture=100,
    rupture_delay=1800, stress_recovery=0.25, incident_radius=128,
    treatment_per_mw_minute=1, service_mwh=100, condition_derate=40, condition_trip=20,
    transfer_efficiency=0.8, binary_efficiency=0.55, heat_efficiency=0.9,
    condensation_return=0.98, contact_ticks=1800, rescue_ticks=10800,
    encasement_size_bands={1,2,3,5,9}, -- Presentation only; never changes collision or rescue timing.
    colony_tile_cap=32768, colony_organ_cap=64, colony_mobile_cap=96,
    root_radius=256, force_name="ei-mantle-bloom",
    sterilize_effect="ei-geothermal-sterilize",
    ground_impact_effect="ei-geothermal-sterilize-ground",
    -- The reviewed impact owns this radius; media enablement never changes it.
    purge_radius=3.5, purge_reference_radius=2.5,
    purge_reference_fluid_consumption=0.2, sterile_ticks=36000,
}
config.planets = {
    nauvis={heat=1, admission=0.62, resistance=1, treatment=1, growth=1, anomaly=0.12, depth=0},
    vulcanus={heat=1.75, admission=0.78, resistance=1.2, treatment=1.5, growth=0.8, anomaly=0.16, depth=-300},
    fulgora={heat=0.75, admission=0.40, resistance=1.5, treatment=1, growth=0.8, anomaly=0.10, depth=400},
    gleba={heat=0.80, admission=0.68, resistance=0.9, treatment=1.4, growth=1.5, anomaly=0.22, depth=0},
    aquilo={heat=0.60, admission=0.48, resistance=1.6, treatment=1, growth=0.6, anomaly=0.12, depth=700},
    gaia={heat=1.25, admission=0.64, resistance=1.2, treatment=1.2, growth=1.1, anomaly=0.45, depth=0},
}
config.layers = {
    {id="shallow", min=500, max=1500, power=6e6, temperature=180, resistance=1, service=1},
    {id="developed", min=2000, max=3000, power=24e6, temperature=330, resistance=1.5, service=1},
    {id="hot-rock", min=5000, max=7000, power=72e6, temperature=500, resistance=2, service=1},
    {id="intrusion", min=10000, max=13000, power=240e6, temperature=1100, resistance=3, service=2},
    {id="anomalous", min=18000, max=24000, power=720e6, temperature=2200, resistance=3, service=4},
}
config.rigs = {
    ["ei-geothermal-boring-rig"]={tier=1, reach=3000, seconds=60, fluid_rate=4.2, casing="basic", size=7},
    ["ei-geothermal-advanced-boring-rig"]={tier=2, reach=8000, seconds=30, fluid_rate=7, casing="reinforced", size=7},
    ["ei-geothermal-thermal-lance-rig"]={tier=3, reach=16000, seconds=20, fluid_rate=14, casing="refractory", size=9},
    ["ei-geothermal-abyssal-boring-rig"]={tier=4, reach=32000, seconds=15, fluid_rate=28, casing="abyssal", size=9},
}
config.subgroups={"exploration","construction","power","service","processing","deep","containment","biotechnology"}
config.age_times={
    ["steam-age"]=20, ["electricity-age"]=30, ["computer-age"]=45,
    ["advanced-computer-age"]=60, ["alien-computer-age"]=60,
    ["quantum-age"]=90, ["fusion-quantum-age"]=120, ["exotic-age"]=180,
}
-- Short prerequisite names resolve only within this catalogue; existing ESIR IDs remain literal.
config.technologies={
    {id="geophysical-surveying",age="steam-age",requires={"ei-deep-mining"},unlocks={"survey-station"}},
    {id="exploratory-boring",age="steam-age",requires={"geophysical-surveying"},unlocks={"boring-rig","basic-casing","cutting-head"}},
    {id="steam-extraction",age="electricity-age",requires={"exploratory-boring","ei-electricity-power"},unlocks={"production-wellhead","relief-stack","bore-cap"}},
    {id="reservoir-circulation",age="electricity-age",requires={"steam-extraction"},unlocks={"reinjection-wellhead","exchanger","brine-to-steam","vent-collector"}},
    {id="well-servicing",age="electricity-age",requires={"reservoir-circulation","ei-purifier"},unlocks={"service-skid","treatment-compound","service-pack"}},
    {id="reservoir-tomography",age="computer-age",requires={"well-servicing","ei-computer-core"},unlocks={}},
    {id="binary-thermal-conversion",age="computer-age",requires={"reservoir-tomography","ei-cooler"},unlocks={"binary-turbine","binary-working-fluid","binary-heating","low-temperature-binary-heating","condensing-turbine"}},
    {id="hydrothermal-mineral-recovery",age="computer-age",requires={"reservoir-tomography","ei-dirty-water-usage"},unlocks={"iron-recovery","copper-recovery","sulfur-recovery","gold-recovery"}},
    {id="enhanced-geothermal-systems",age="advanced-computer-age",requires={"reservoir-tomography","ei-advanced-deep-drill"},unlocks={"advanced-boring-rig","reinforced-casing","stimulation-pack"}},
    {id="sealed-circulation",age="advanced-computer-age",requires={"enhanced-geothermal-systems","ei-carbon-manipulation"},unlocks={"sealed-loop-head","sealed-working-fluid","sealed-to-steam"}},
    {id="subcrustal-thermobiology",age="alien-computer-age",requires={"reservoir-tomography","ei-cryodust"},unlocks={"sterilant","emergency-purge","sample-analysis"}},
    {id="thermal-intrusion-drilling",age="quantum-age",requires={"sealed-circulation","binary-thermal-conversion","ei-nano-factory","ei-clean-plating"},unlocks={"thermal-lance-rig","refractory-casing","thermal-carrier","intrusion-to-steam"}},
    {id="industrial-geothermal-heat",age="quantum-age",requires={"thermal-intrusion-drilling"},unlocks={"heat-export-head"}},
    {id="subcrustal-containment",age="quantum-age",requires={"subcrustal-thermobiology","ei-quantum-age"},unlocks={"containment-pylon","sterile-barrier","purge-turret","containment-membrane","rescue-tool"}},
    {id="deep-thermal-confinement",age="fusion-quantum-age",requires={"thermal-intrusion-drilling","subcrustal-containment","ei-fusion-reactor"},unlocks={"quench-assembly","deep-completion"}},
    {id="abyssal-tomography",age="exotic-age",requires={"deep-thermal-confinement","ei-exotic-age"},unlocks={}},
    {id="abyssal-access",age="exotic-age",requires={"abyssal-tomography"},unlocks={"abyssal-boring-rig","abyssal-casing"}},
    {id="anomalous-thermal-conversion",age="exotic-age",requires={"abyssal-access"},unlocks={"anomalous-separator","anomalous-converter","anomalous-separation","anomalous-purification","anomalous-carrier","residue-treatment"}},
    {id="contained-thermobiotic-cultivation",age="exotic-age",requires={"anomalous-thermal-conversion","subcrustal-containment"},unlocks={"cultivation-vessel","cultivation","biomass-sterilization"}},
    {id="industrial-assimilation-studies",age="exotic-age",requires={"contained-thermobiotic-cultivation"},unlocks={"imprint-gel","improved-membrane","imprinted-service-pack"}},
}
config.technology_by_id={}
for _, row in ipairs(config.technologies) do config.technology_by_id["ei-geothermal-"..row.id]=row end
-- Separate symbol layers keep the principal art reusable and family cues legible.
config.technology_symbols={
    "survey","boundary","circulation","circulation","circulation","survey","circulation","circulation",
    "boundary","circulation","biology","boundary","boundary","containment","containment","survey",
    "boundary","circulation","biology","mimic",
}
config.settings={
    {name="ei-geothermal-enabled",type="bool-setting",default_value=true},
    {name="ei-geothermal-geological-damage",type="bool-setting",default_value=true},
    {name="ei-geothermal-mantle-bloom",type="bool-setting",default_value=true},
    {name="ei-geothermal-maintenance-multiplier",type="double-setting",default_value=1,minimum_value=0,maximum_value=10},
    {name="ei-geothermal-yield-multiplier",type="double-setting",default_value=1,minimum_value=0.25,maximum_value=4},
    {name="ei-geothermal-reserve-multiplier",type="double-setting",default_value=1,minimum_value=0.25,maximum_value=4},
    {name="ei-geothermal-stress-multiplier",type="double-setting",default_value=1,minimum_value=0.25,maximum_value=4},
    {name="ei-geothermal-bloom-growth-multiplier",type="double-setting",default_value=1,minimum_value=0.25,maximum_value=4},
    {name="ei-geothermal-rescue-seconds",type="int-setting",default_value=180,minimum_value=30,maximum_value=600},
    {name="ei-geothermal-work-budget",type="string-setting",default_value="normal",allowed_values={"lean","normal","responsive"}},
    {name="ei-geothermal-effects",type="string-setting",default_value="normal",allowed_values={"off","reduced","normal"}},
}
config.work_budgets={lean={pairs=16,growth=4},normal={pairs=32,growth=8},responsive={pairs=32,growth=16}}
config.signals={"signal-T","signal-R","signal-C","signal-S","signal-H","signal-P","signal-M","signal-O","signal-A","signal-B"}

-- Hidden consumers have per-owner identities in native electricity statistics.
-- Keep the old identity for saved helpers and historical aggregate totals.
config.legacy_pump_helper="ei-geothermal-pump-buffer"
---@type table<string,string> Installation kind to private electric-energy-interface name.
config.pump_helpers={}
for _,kind in ipairs{"production-wellhead","reinjection-wellhead","sealed-loop-head","heat-export-head",
    "relief-stack","vent-collector","containment-pylon","sterile-barrier","quench-assembly"} do
    config.pump_helpers[kind]="ei-geothermal-"..kind.."-pump-buffer"
end

-- Public bodies only. Monitoring native processors must never register them as
-- scripted wells (which would disable recipes and create underground helpers).
config.public_entities={}
config.roles={}
for role,names in pairs{
    exploration={"survey-station","boring-rig","advanced-boring-rig","thermal-lance-rig","abyssal-boring-rig"},
    wells={"production-wellhead","reinjection-wellhead","sealed-loop-head","heat-export-head"},
    conversion={"exchanger","binary-turbine","condensing-turbine","anomalous-separator","anomalous-converter"},
    service={"service-skid","relief-stack","vent-collector","quench-assembly"},
    containment={"containment-pylon","sterile-barrier","purge-turret"},
    biotechnology={"cultivation-vessel"},
} do
    for _,name in ipairs(names) do
        config.roles["ei-geothermal-"..name]=role
        config.public_entities[#config.public_entities+1]="ei-geothermal-"..name
    end
end
table.sort(config.public_entities)
config.producers={["production-wellhead"]=true,["sealed-loop-head"]=true,["heat-export-head"]=true}
config.routine_control={["reinjection-wellhead"]=true,["cultivation-vessel"]=true}
for kind in pairs(config.producers) do config.routine_control[kind]=true end
for name in pairs(config.rigs) do config.routine_control[name:sub(15)]=true end

---@param ratio number
---@return number
function config.upkeep(ratio) return 1+40*math.max(0,ratio-1)^2 end
---@param distance number
---@return number
function config.spacing(distance) return 0.5+0.5*math.min(1,math.max(0,(distance-24)/24)) end
---@param biomass number
---@return integer
function config.bloom_stage(biomass)
    if biomass>=2048 then return 4 elseif biomass>=512 then return 3 elseif biomass>=128 then return 2 end
    return 1
end
return config
