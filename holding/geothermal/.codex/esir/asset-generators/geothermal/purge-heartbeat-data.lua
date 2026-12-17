-- Private native lifecycle witness. No shipping prototypes are changed.
local donor=data.raw["fluid-turret"]["ei-geothermal-purge-turret"]
local original=data.raw.stream["ei-geothermal-sterilant-stream"]
local handles=require("__esir-qc-native-tests__.fixture-config").parameters.stream_handles
for variant=1,handles and 1 or 4 do
    local body,stream=table.deepcopy(donor),table.deepcopy(original)
    body.name="esir-qc-purge-heartbeat-"..variant
    stream.name=body.name.."-damage"
    if handles then stream.created_effect={type="direct",action_delivery={type="instant",target_effects={
        {type="script",effect_id="purge-heartbeat-"..variant.."-created"}}}} end
    stream.action[#stream.action+1]={type="direct",action_delivery={type="instant",target_effects={
        {type="script",effect_id="purge-heartbeat-"..variant.."-damage"}}}}
    local pulse=table.deepcopy(stream)
    pulse.name=body.name.."-pulse"
    pulse.particle_horizontal_speed=1024
    pulse.particle_horizontal_speed_deviation=0
    pulse.spine_animation={filename="__core__/graphics/empty.png",size=1,frame_count=1}
    pulse.particle=nil;pulse.shadow=nil;pulse.smoke_sources=nil
    pulse.initial_action=nil
    pulse.action={type="direct",action_delivery={type="instant",target_effects={
        {type="script",effect_id="purge-heartbeat-"..variant.."-pulse"}}}}
    local main=body.attack_parameters.ammo_type.action
    main.action_delivery.stream=stream.name
    main.action_delivery.source_effects={{type="script",effect_id="purge-heartbeat-"..variant.."-start"}}
    local extra={type="stream",stream=pulse.name,source_offset=table.deepcopy(main.action_delivery.source_offset)}
    if variant==2 then main.action_delivery={main.action_delivery,extra}
    elseif variant==3 then body.attack_parameters.ammo_type.action={main,{type="direct",action_delivery=extra}}
    elseif variant==4 then body.attack_parameters.ammo_type.action={{type="direct",action_delivery=extra},main} end
    data:extend{body,stream,pulse}
end
