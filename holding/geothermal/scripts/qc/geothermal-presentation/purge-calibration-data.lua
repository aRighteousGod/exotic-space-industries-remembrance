-- Private controlled comparison; this never changes the shipping prototypes.
local donor=data.raw["fluid-turret"]["ei-geothermal-purge-turret"]
local composition=require("__esir-qc-native-tests__.fixture-config").parameters.foam_composition_probe
local structure=require("__esir-qc-native-tests__.fixture-config").parameters.foam_structure_probe
local origin=require("__esir-qc-native-tests__.fixture-config").parameters.muzzle_origin_probe
local facings={"north","north_east","east","south_east","south","south_west","west","north_west"}
if origin then
    for index=1,6 do for facing=0,7 do
        local body=table.deepcopy(donor)
        if index<=4 then
            local measured=require("__esir-qc-native-tests__.fixture-config").parameters.muzzle
            body.attack_parameters.gun_center_shift=table.deepcopy(measured.center)
            body.attack_parameters.gun_barrel_length=measured.length
            body.attack_parameters.projectile_creation_parameters=nil
        end
        local stream=table.deepcopy(data.raw.stream["ei-geothermal-sterilant-stream"])
        body.name="esir-qc-purge-calibration-"..index.."-"..facing
        stream.name=body.name.."-stream"
        if index~=5 then
        stream.spine_animation={filename="__esir-qc-native-tests__/graphics/spine-probe.png",
            width=32,height=8,line_length=16,frame_count=32,animation_speed=1,scale=.5}
        stream.particle={filename="__esir-qc-native-tests__/graphics/muzzle-probe.png",
            width=16,height=8,line_length=16,frame_count=32,animation_speed=1,scale=1}
        stream.oriented_particle=false
        end
        if index>1 and index<=4 then
            local attack=body.attack_parameters
            local center=attack.gun_center_shift[facings[facing+1]]
            local length=attack.gun_barrel_length
            local height=0
            for _,direction in ipairs(facings) do height=height+attack.gun_center_shift[direction][2]/8 end
            local positions,points={},{}
            for aim=0,63 do
                local yaw=aim*2*math.pi/64
                points[aim+1]={math.sin(yaw)*length+(index<=3 and center[1] or 0),
                    -math.cos(yaw)*length/math.sqrt(2)+(index<=3 and center[2] or height)}
            end
            if index==3 then
                positions[1]={0,points[1]}
                for aim=1,64 do
                    local boundary=(aim-.5)/64
                    positions[#positions+1]={boundary-1e-7,points[aim]}
                    positions[#positions+1]={boundary+1e-7,points[aim%64+1]}
                end
            else
                for aim=0,63 do positions[#positions+1]={aim/64,points[aim+1]} end
            end
            attack.gun_barrel_length=0
            attack.projectile_creation_parameters=positions
            if index<=3 then attack.gun_center_shift={0,0} end
            if index>=4 then
                for _,direction in ipairs(facings) do
                    attack.gun_center_shift[direction][2]=attack.gun_center_shift[direction][2]-height
                end
            end
        end
        body.attack_parameters.ammo_type.action.action_delivery.stream=stream.name
        body.attack_parameters.ammo_type.action.action_delivery.source_effects={
            {type="script",effect_id="esir-qc-purge-launch"}}
        stream.created_effect={type="direct",action_delivery={type="instant",target_effects={
            {type="script",effect_id="esir-qc-purge-created"}}}}
        data:extend{body,stream}
    end end
    return
end
-- Baseline, stronger connected body, and packet-free witnesses. All Color
-- channels are premultiplied. Transport, damage and cadence are unchanged.
local balances={{.2,1},{.55,.15},{1,.15},{.55,0},{1,0},{.8,.35}}
for index=1,6 do
    local body=table.deepcopy(donor)
    local stream=table.deepcopy(data.raw.stream["ei-geothermal-sterilant-stream"])
    body.name="esir-qc-purge-calibration-"..index
    stream.name=body.name.."-stream"
    if structure then
        -- The exact native width/stretch relationship is undocumented. Keep
        -- transport and damage identical while isolating presentation controls.
        if index==3 then stream.spine_animation=nil
        elseif index>=2 then stream.particle=nil end
        if index==4 then stream.width=1 end
        if index==5 then stream.width=2 end
        if index==6 then
            stream.spine_animation.scale=stream.spine_animation.scale*2
            for axis=1,2 do stream.spine_animation.shift[axis]=stream.spine_animation.shift[axis]*2 end
        end
    elseif composition then
        local spine,packet=balances[index][1],balances[index][2]
        stream.spine_animation.tint={r=spine,g=spine,b=spine,a=spine}
        if packet==0 then stream.particle=nil
        else stream.particle.tint={r=packet,g=packet,b=packet,a=packet} end
    else
    if index==2 then stream.particle=nil end
    if index==3 then stream.spine_animation=nil end
    if index==4 then
        stream.spine_animation={filename="__esir-qc-native-tests__/graphics/spine-probe.png",
            width=32,height=8,line_length=16,frame_count=32,animation_speed=1,scale=.5}
        stream.particle={filename="__esir-qc-native-tests__/graphics/muzzle-probe.png",
            width=16,height=8,line_length=16,frame_count=32,animation_speed=1,scale=1}
        stream.oriented_particle=false
    end
    if index==5 then stream.spine_animation.shift={0,0} end
    if index==6 then stream.spine_animation.shift[2]=stream.spine_animation.shift[2]+.15 end
    end
    body.attack_parameters.ammo_type.action.action_delivery.stream=stream.name
    data:extend{body,stream}
end
