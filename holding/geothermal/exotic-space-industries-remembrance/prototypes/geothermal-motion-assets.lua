--==============================================================================
-- ESIR FILE MAP
-- owns: generated geothermal motion atlas dimensions and native presentation modes
-- loaded_by: prototypes/geothermal-graphics.lua
-- cadence: data-final-fixes
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: integrate-machinery-motion.py with motion-assets.json
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
return {
    {name="survey-station",kind="assembling-machine",mode="native",base={width=239,height=196,scale=0.49945952716745839,shift={0.37459464537559384,-0.46043925160750071},glow=false},motion={width=168,height=109,scale=0.49945952716745839,shift={0.24192570847173767,-0.20290543291177998},glow=true}},
    {name="thermal-lance-rig",kind="assembling-machine",mode="worker",base={width=717,height=695,scale=0.49995890162905943,shift={1.0233533767719811,-0.86711622001290001},glow=false},motion={width=599,height=513,scale=0.49995890162905943,shift={0.58588933784655406,-1.8670340232710188},glow=true}},
}
