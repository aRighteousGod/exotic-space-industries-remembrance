-- Private contact witness: production custody and gameplay, isolated visual layers.
local config=require("__exotic-space-industries-remembrance__/lib/geothermal-config")
local reanchor=require("__esir-qc-native-tests__.fixture-config").parameters.foam_contact_reanchor
local donor=data.raw["fluid-turret"]["ei-geothermal-purge-turret"]
local original_profile=data.raw["mod-data"][config.purge_foam_profile_prefix..donor.name]
assert(original_profile and original_profile.data.pullback==.75)
for variant=1,5 do
    local body=table.deepcopy(donor)
    body.name="esir-qc-purge-contact-"..variant
    local native=table.deepcopy(data.raw.stream[original_profile.data.stream])
    native.name=body.name.."-native"
    local visual=table.deepcopy(data.raw.stream[original_profile.data.visual])
    visual.name=body.name.."-visual"
    if reanchor then
        if variant==2 or variant==5 then visual.spine_animation.shift[1]=0 end
        if variant>=3 then visual.particle_fade_out_duration=1 end
        if variant>=4 then visual.particle_end_alpha=0 end
    else
        if variant==2 then visual.particle=nil end
        if variant==3 then visual.spine_animation={filename="__core__/graphics/empty.png",size=1,frame_count=1} end
    end
    visual.action={type="direct",action_delivery={type="instant",target_effects={
        {type="script",effect_id="esir-qc-purge-contact-landed"}}}}
    local profile=table.deepcopy(original_profile)
    profile.name=config.purge_foam_profile_prefix..body.name
    profile.data.stream=native.name;profile.data.visual=visual.name
    profile.data.pullback=.75+(not reanchor and (variant==4 and .375 or variant==5 and .75 or 0) or 0)
    local delivery=body.attack_parameters.ammo_type.action.action_delivery
    delivery.stream=native.name
    delivery.source_effects[#delivery.source_effects+1]={type="script",effect_id="esir-qc-purge-contact-start"}
    data:extend{body,native,visual,profile}
end
