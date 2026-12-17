-- Private native direction/anchor comparison. Gameplay actions are exact copies.
local donor=data.raw["fluid-turret"]["ei-geothermal-purge-turret"]
local stream_donor=data.raw.stream["ei-geothermal-sterilant-stream"]
local trace=require("__esir-qc-native-tests__.fixture-config").parameters.foam_orientation_trace
local modes={
    {rotate=false,correct_rotation=false,rotate_shift=false},
    {rotate=true,correct_rotation=false,rotate_shift=true},
    {rotate=true,correct_rotation=true,rotate_shift=true}}
for index,mode in ipairs(modes) do
    local body=table.deepcopy(donor)
    local stream=table.deepcopy(stream_donor)
    body.name="esir-qc-purge-oriented-"..index
    stream.name=body.name.."-stream"
    for _,role in ipairs{"initial","recurring"} do
        local action=role=="initial" and stream.initial_action or stream.action
        assert(#action==3 and action[3].type=="direct")
        local effect=action[3].action_delivery.target_effects[1]
        assert(effect.type=="create-explosion")
        local explosion=table.deepcopy(data.raw.explosion[effect.entity_name])
        explosion.name=body.name.."-"..role
        explosion.rotate=mode.rotate;explosion.correct_rotation=mode.correct_rotation
        -- Fix the first complete variant across modes; native random variation
        -- selection must not masquerade as a rotation difference in this probe.
        explosion.animations={explosion.animations[1]}
        explosion.animations[1].rotate_shift=mode.rotate_shift
        if trace then
            explosion.animations={{layers={explosion.animations[1],
                {filename="__esir-qc-native-tests__/graphics/qc/purge-axis.png",width=512,height=512,
                    line_length=8,frame_count=32,animation_speed=.75,scale=.5,shift={0,0},rotate_shift=true}}}}
        end
        explosion.created_effect={type="direct",action_delivery={type="instant",target_effects={
            {type="script",effect_id=explosion.name}}}}
        effect.entity_name=explosion.name;effect.trigger_created_entity=true
        if trace then
            action[3].action_delivery.target_effects[#action[3].action_delivery.target_effects+1]={
                type="script",effect_id="esir-qc-purge-arrival-"..index.."-"..role}
        end
        data:extend{explosion}
    end
    body.attack_parameters.ammo_type.action.action_delivery.stream=stream.name
    log("ESIR_PURGE_ORIENTATION "..serpent.line({index=index,mode=mode,
        stream=stream,attack=body.attack_parameters},{comment=false,sortkeys=true}))
    data:extend{body,stream}
end
