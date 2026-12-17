--==============================================================================
-- ESIR FILE MAP
-- owns: generated Mantle Bloom atlas dimensions and presentation roles
-- loaded_by: prototypes/mantle-bloom-graphics.lua
-- cadence: data stage
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: integrate-bloom.py with bloom-assets.json
--==============================================================================
-- blueprint: .codex/esir/blueprints/mantle-bloom.md#contract
return {organs={
    {name="root",width=329,height=253,scale=0.49997429073457622,shift={0.19530245731819385,-0.36716861975820442},speed=0.12,glow=true},
    {name="node",width=157,height=110,scale=0.50056336703172799,shift={0.33631601222444218,-0.250281683515864},speed=0.12,glow=true},
    {name="siphon",width=228,height=220,scale=0.50041989125368147,shift={0.66462016807129565,-0.72717265447800583},speed=0.12,glow=false},
    {name="brood-loom",width=419,height=266,scale=0.49965345635376873,shift={0.89000771913015053,-1.0851848505183415},speed=0.12,glow=false},
    {name="furnace",width=318,height=234,scale=0.49968079725496756,shift={0.60117845919738289,-0.77294373325377796},speed=0.12,glow=true},
},units={
    {name="scavenger",move={width=146,height=107,scale=0.25043478260869567,shift={0.0078260869565217397,-0.01173913043478261},glow=true},attack={width=134,height=98,scale=0.25043478260869567,shift={0,0},glow=true}},
    {name="carrier",move={width=163,height=131,scale=0.49952401739776803,shift={0.078050627718401253,-0.15610125543680251},glow=false},attack={width=158,height=129,scale=0.50079392401563261,shift={0.093898860752931107,-0.17997281644311797},glow=false}},
}}
