-- Native A/B isolation: the same combat owner, with only the presentation changed.
return function(check)
    local registrar=require("__foam-cannon-library__.lib.presentation")
    local donor=require("purge-source")
    local stream_donor=require("purge-stream-source")
    local config=require("__exotic-space-industries-remembrance__/lib/geothermal-config")
    check("purge-area-scaled-consumption",math.abs(donor.attack_parameters.fluid_consumption
        -config.purge_reference_fluid_consumption*(config.purge_radius/config.purge_reference_radius)^2)<1e-9)
    check("purge-shared-radius-and-pre-damage-treatment",stream_donor.action[1].radius==config.purge_radius
        and stream_donor.action[1].force=="enemy"
        and stream_donor.action[1].ignore_collision_condition==true
        and stream_donor.action[1].action_delivery.target_effects[1].effect_id==config.sterilize_effect
        and stream_donor.action[1].action_delivery.target_effects[2].damage.amount==3
        and stream_donor.action[2].type=="direct"
        and stream_donor.action[2].action_delivery.target_effects[1].effect_id==config.ground_impact_effect,
        {config_radius=config.purge_radius,damage_radius=stream_donor.action[1].radius,
            reference_radius=config.purge_reference_radius,fluid_consumption=donor.attack_parameters.fluid_consumption})
    local contract={attack=table.deepcopy(donor.attack_parameters),attacking_speed=donor.attacking_speed,
        action=table.deepcopy(stream_donor.action),initial_action=table.deepcopy(stream_donor.initial_action),
        spine_animation=table.deepcopy(stream_donor.spine_animation),particle=table.deepcopy(stream_donor.particle)}
    for _,field in ipairs{"particle_spawn_interval","particle_spawn_timeout","particle_buffer_size",
        "particle_horizontal_speed","particle_horizontal_speed_deviation","particle_vertical_acceleration",
        "particle_loop_frame_count","particle_loop_exit_threshold","particle_fade_out_threshold",
        "particle_start_scale","particle_start_alpha","particle_end_alpha"} do contract[field]=stream_donor[field] end
    check("purge-resolved-native-contract",stream_donor.particle_loop_frame_count==3,contract)
    check("purge-baseline-captured-before-presentation",donor.attacking_speed==1
        and donor.muzzle_animation~=nil and donor.not_enough_fuel_indicator_picture~=nil)
    local root="__esir-qc-native-tests__/graphics/"
    local function part(mask)
        return {width=1,height=1,columns=16,scale=1,shift={0,0},body="purge-clock.png",
            shadow="purge-clock.png",mask=mask and "purge-clock.png" or nil}
    end
    local asset={base=part(),idle=part(true),motion=part(true),muzzle={center={0,-1.45*.85/math.sqrt(2)},length=1.44*.85}}
    local function equal(a,b)
        if type(a)~=type(b) then return false end
        if type(a)~="table" then return a==b end
        for k,v in pairs(a) do if not equal(v,b[k]) then return false end end
        for k in pairs(b) do if a[k]==nil then return false end end
        return true
    end
    for _,name in ipairs{"baseline","control","clock","muzzle","static","static-mask","static-muzzle"} do
        local turret=table.deepcopy(donor)
        local stream=table.deepcopy(stream_donor)
        stream.name="esir-qc-purge-stream-"..name
        turret.attack_parameters.ammo_type.action.action_delivery.stream=stream.name
        turret.name="esir-qc-purge-"..name;turret.hidden=true;turret.hidden_in_factoriopedia=true
        turret.minable=nil;turret.factoriopedia_simulation=nil
        local replacement=name=="static" or name=="static-mask" or name=="static-muzzle"
        local decorated=name=="clock" or name=="muzzle" or replacement
        local selected=asset
        if replacement then
            selected=table.deepcopy(asset);selected.motion=nil;selected.direction_count=64;selected.inlet_layout="centered"
            selected.work_light={size=24,intensity=.6,color={1,.98,.92}}
            selected.idle.mask=name=="static-mask" and selected.idle.mask or nil
            selected.head_shifts={};selected.muzzle={center={},length=1.059553623199463}
            for index,direction in ipairs{"north","north_east","east","south_east","south","south_west","west","north_west"} do
                local angle=(index-1)*math.pi/4
                local x,y=-.0786*math.sin(angle),.0556*math.cos(angle)
                selected.head_shifts[direction]={x,y}
                selected.muzzle.center[direction]={x,y-1.0752}
            end
        end
        if decorated then registrar.apply(turret,selected,root,name=="muzzle" or name=="static-muzzle") end
        if replacement then
            check("purge-"..name.."-neutral-native-work-light",equal(turret.muzzle_light,selected.work_light)
                and turret.muzzle_animation.filename=="__core__/graphics/empty.png"
                and #turret.attacking_muzzle_animation_shift.rotations==64
                and equal(turret.attacking_muzzle_animation_shift.direction_shift,selected.head_shifts))
        end
        if decorated then
            local foam={spine=part(),particle=part(),splash=part()}
            if replacement then
                foam.additional_splashes={part(),part(),part()}
                for index,variant in ipairs(foam.additional_splashes) do variant.shift={index/8,0} end
            end
            local original_foam=table.deepcopy(foam)
            registrar.apply_stream(stream,foam,root,"esir-qc-purge-splash-"..name)
            check("purge-"..name.."-first-landing-exactly-once",#stream.initial_action==3 and #stream.action==3
                and equal(stream.initial_action[1],stream_donor.action[1])
                and equal(stream.initial_action[2],stream_donor.action[2])
                and equal(stream.action[1],stream_donor.action[1]) and equal(stream.action[2],stream_donor.action[2]))
            check("purge-"..name.."-every-landing-has-cosmetic",(stream.action[3].action_delivery.target_effects[1].probability or 1)==1)
            for _,landing in ipairs{{stream.initial_action[3],"esir-qc-purge-splash-"..name,"initial"},
                    {stream.action[3],"esir-qc-purge-splash-"..name.."-sustained","sustained"}} do
                local action,expected,role=landing[1],landing[2],landing[3]
                local effects=action.action_delivery.target_effects
                check("purge-"..name.."-one-cosmetic-creation-"..role,action.type=="direct"
                    and action.action_delivery.type=="instant" and #effects==1
                    and effects[1].type=="create-explosion" and effects[1].entity_name==expected
                    and (effects[1].probability or 1)==1)
            end
            local effect=data.raw.explosion["esir-qc-purge-splash-"..name]
            local sustained=data.raw.explosion["esir-qc-purge-splash-"..name.."-sustained"]
            check("purge-"..name.."-grounded-landings",effect.height==0 and sustained.height==0
                and effect.render_layer=="lower-object-above-shadow" and sustained.render_layer=="lower-object-above-shadow")
            local variants=replacement and 4 or 1
            check("purge-"..name.."-complete-landing-variant-inventory",#effect.animations==variants
                and #sustained.animations==variants and effect.rotate==false and sustained.rotate==false
                and not effect.scale_increment_per_tick and not effect.scale_deviation and not effect.scale_initial_deviation
                and not sustained.scale_increment_per_tick and not sustained.scale_deviation and not sustained.scale_initial_deviation
                and equal(foam,original_foam))
            for index=1,variants do
                local normal,soft=effect.animations[index],sustained.animations[index]
                local source=index==1 and foam.splash or foam.additional_splashes[index-1]
                check("purge-"..name.."-landing-variant-"..index,normal.frame_count==32
                    and soft.frame_count==32 and normal.animation_speed==.75 and soft.animation_speed==.75
                    and equal(normal.shift,source.shift) and equal(soft.shift,source.shift)
                    and normal.scale==source.scale and soft.scale==source.scale and normal.tint==nil
                    and soft.tint.a==.06 and soft.tint.r==.06 and soft.tint.g==.06 and soft.tint.b==.06)
            end
            check("purge-"..name.."-cosmetic-splash-only",not effect.created_effect and not effect.explosion_effect and not effect.sound
                and not effect.light and not effect.smoke and not effect.collision_box)
            check("purge-"..name.."-sustained-cosmetic-only",not sustained.created_effect and not sustained.explosion_effect and not sustained.sound
                and not sustained.light and not sustained.smoke and not sustained.collision_box
                and sustained.animations[1].tint.a==.06 and sustained.animations[1].tint.r==.06
                and effect.animations[1].animation_speed==.75)
            check("purge-"..name.."-packet-follows-travel",stream.oriented_particle==true)
            check("purge-"..name.."-spine-compositing-budget",stream.spine_animation.tint.a==.35
                and stream.spine_animation.tint.r==.35 and stream.spine_animation.tint.g==.35
                and stream.spine_animation.tint.b==.35 and not stream.spine_animation.draw_as_glow
                and stream.particle.tint==nil and effect.animations[1].tint==nil)
            for _,field in ipairs{"particle_spawn_interval","particle_spawn_timeout","particle_buffer_size",
                "particle_horizontal_speed","particle_horizontal_speed_deviation","particle_vertical_acceleration",
                "particle_loop_frame_count","particle_loop_exit_threshold","particle_fade_out_threshold"} do
                check("purge-"..name.."-preserves-stream-"..field,equal(stream[field],stream_donor[field]))
            end
        end
        data:extend{stream}
        for _,field in ipairs{"collision_box","selection_box","tile_width","tile_height","flags","fluid_buffer_size","fluid_buffer_input_flow",
            "activation_buffer_ratio","turret_base_has_direction","rotation_speed","prepare_range",
            "preparing_speed","folding_speed","ending_attack_speed","fluid_box","circuit_connector"} do
            local expected=donor[field]
            if replacement and field=="collision_box" then expected={{-1.7,-1.7},{1.7,1.7}} end
            if replacement and field=="selection_box" then expected={{-2,-2},{2,2}} end
            if replacement and field=="tile_width" then expected=4 end
            if replacement and field=="tile_height" then expected=3 end
            if replacement and field=="fluid_box" then
                expected=table.deepcopy(expected)
                expected.pipe_connections[1].position={-1.5,0};expected.pipe_connections[1].alt_position={-2,0}
                expected.pipe_connections[1].alt_direction=defines.direction.west
                expected.pipe_connections[2].position={1.5,0};expected.pipe_connections[2].alt_position={2,0}
                expected.pipe_connections[2].alt_direction=defines.direction.east
                for _,variant in ipairs{{"pipe_picture",""},{"pipe_picture_frozen","_frozen"}} do
                    local pictures={}
                    for facing,offset in pairs{north={0,1},east={-1,0},south={0,-1},west={1,0}} do
                        local axis=(facing=="north" or facing=="south") and "straight_vertical" or "straight_horizontal"
                        local source=data.raw.pipe.pipe.pictures[axis..variant[2]]
                        if source then
                            local sprite=table.deepcopy(source)
                            for _,leaf in ipairs(sprite.layers or {sprite}) do
                                local shift=leaf.shift or {0,0}
                                leaf.shift={(shift.x or shift[1])+offset[1],(shift.y or shift[2])+offset[2]}
                            end
                            pictures[facing]=sprite
                        end
                    end
                    expected[variant[1]]=next(pictures) and pictures or nil
                end
                expected.always_draw_covers=true;expected.draw_only_when_connected=true
                local vanilla=data.raw["fluid-turret"]["flamethrower-turret"].fluid_box
                for _,field_name in ipairs{"pipe_covers","pipe_covers_frozen"} do
                    expected[field_name]=vanilla[field_name] and table.deepcopy(vanilla[field_name]) or nil
                    if expected[field_name] then
                        for facing,offset in pairs{north={0,1},east={-.5,0},south={0,-1},west={.5,0}} do
                            local sprite=expected[field_name][facing]
                            if sprite then for _,leaf in ipairs(sprite.layers or {sprite}) do
                                local shift=leaf.shift or {0,0}
                                leaf.shift={(shift.x or shift[1])+offset[1],(shift.y or shift[2])+offset[2]}
                            end end
                        end
                    end
                    check("purge-"..name.."-foundation-aligned-vanilla-"..field_name,equal(turret.fluid_box[field_name],expected[field_name]))
                end
                check("purge-"..name.."-conditional-exterior-pipes",turret.fluid_box.pipe_picture
                    and turret.fluid_box.always_draw_covers and turret.fluid_box.draw_only_when_connected)
                check("purge-"..name.."-native-tall-mode",turret.tall==true)
            end
            check("purge-"..name.."-preserves-"..field,equal(turret[field],expected))
        end
        for _,field in ipairs{"range","min_range","turn_range","cooldown","fluid_consumption","fluids"} do
            check("purge-"..name.."-preserves-attack-"..field,equal(turret.attack_parameters[field],donor.attack_parameters[field]))
        end
        if name=="clock" then
            local expected=table.deepcopy(donor.attack_parameters)
            expected.ammo_type.action.action_delivery.stream=stream.name
            check("purge-clock-isolates-muzzle",equal(turret.attack_parameters,expected))
            check("purge-clock-preserves-attack-duration",turret.attacking_speed==donor.attacking_speed)
            check("purge-idle-stateless-cycle",turret.folded_animation_is_stateless
                and turret.folded_speed==1/32 and turret.folded_speed_secondary==1/32)
            for _,direction in ipairs{"north","north_east","east","south_east","south","south_west","west","north_west"} do
                local leaf=turret.graphics_set.base_visualisation.animation[direction].layers[1]
                check("purge-chassis-static-"..direction,leaf.frame_count==1 and not leaf.direction_count)
            end
            for _,state in ipairs{"folded","preparing","prepared","attacking","ending_attack","folding"} do
                local leaves=turret[state.."_animation"].layers
                for index,leaf in ipairs(leaves) do
                    check("purge-"..state.."-head-leaf-"..index,leaf.direction_count==16
                        and leaf.frame_count==(state=="folded" and 32 or 1) and leaf.counterclockwise==false)
                end
                check("purge-"..state.."-neutral-ownership",leaves[3].apply_runtime_tint and leaves[3].flags[1]=="mask")
            end
            check("purge-no-donor-lamps-or-muzzle",not turret.muzzle_animation and not turret.muzzle_light
                and not turret.not_enough_fuel_indicator_picture and not turret.enough_fuel_indicator_picture
                and not turret.attacking_muzzle_animation_shift)
        end
        if replacement then
            for _,field in ipairs{"attacking_speed","folded_speed","folded_speed_secondary","folded_animation_is_stateless",
                "preparing_speed","folding_speed","ending_attack_speed"} do
                check("purge-"..name.."-native-clock-"..field,equal(turret[field],donor[field]))
            end
            for direction,shift in pairs(selected.head_shifts) do
                for _,state in ipairs{"folded","preparing","prepared","attacking","ending_attack","folding"} do
                    local leaves=turret[state.."_animation"][direction].layers
                    check("purge-"..name.."-layers-"..direction.."-"..state,#leaves==(selected.idle.mask and 3 or 2))
                    for index,leaf in ipairs(leaves) do
                        check("purge-"..name.."-static64-"..direction.."-"..state.."-"..index,
                            leaf.direction_count==64 and leaf.frame_count==1 and leaf.counterclockwise==false
                            and equal(leaf.shift,shift))
                    end
                    check("purge-"..name.."-optional-trim-"..direction.."-"..state,
                        not selected.idle.mask or leaves[3].apply_runtime_tint and leaves[3].flags[1]=="mask")
                end
            end
            local expected=table.deepcopy(donor.attack_parameters)
            expected.ammo_type.action.action_delivery.stream=stream.name
            if name=="static-muzzle" then
                expected.gun_center_shift=selected.head_shifts;expected.gun_barrel_length=0
                local positions=turret.attack_parameters.projectile_creation_parameters
                check("purge-static-muzzle-256-native-samples",positions and #positions==256)
                local sorted=positions and #positions==256
                for index,position in ipairs(positions or {}) do
                    sorted=sorted and position[1]>=0 and position[1]<1
                        and (index==1 or position[1]>positions[index-1][1])
                end
                check("purge-static-muzzle-sorted-sample-orientations",sorted)
                if positions and #positions==256 then
                    check("purge-static-muzzle-north-anchor",math.abs(positions[1][2][1])<1e-9
                        and math.abs(positions[1][2][2]+1.0752+selected.muzzle.length/math.sqrt(2))<1e-9)
                    check("purge-static-muzzle-east-anchor",math.abs(positions[65][1]-.25)<1e-9
                        and math.abs(positions[65][2][1]-selected.muzzle.length)<1e-9
                        and math.abs(positions[65][2][2]+1.0752)<1e-9)
                    local oblique=positions[26][2]
                    local expected_oblique={selected.muzzle.length/math.sqrt(2),-1.0752-selected.muzzle.length/2}
                    -- Deterministic engine trigonometry can differ from the
                    -- equivalent diagonal expression below. Keep sub-pixel
                    -- precision without requiring bit-identical identities.
                    check("purge-static-muzzle-oblique-anchor",math.abs(oblique[1]-expected_oblique[1])<1e-6
                        and math.abs(oblique[2]-expected_oblique[2])<1e-6,
                        {actual=oblique,expected=expected_oblique,tolerance_tiles=1e-6})
                end
                expected.projectile_creation_parameters=table.deepcopy(positions)
                expected.ammo_type.action.action_delivery.source_offset={0,0}
            end
            check("purge-"..name.."-only-declared-muzzle-changes",equal(turret.attack_parameters,expected))
        end
        data:extend{turret}
    end
    local target=table.deepcopy(data.raw["simple-entity-with-force"]["ei-mantle-bloom-root"])
    target.name="esir-qc-purge-target";target.max_health=1000000;target.resistances={}
    target.factoriopedia_simulation=nil;target.hidden=true;target.hidden_in_factoriopedia=true
    target.minable=nil;target.loot=nil;target.dying_trigger_effect=nil
    data:extend{target}
end
