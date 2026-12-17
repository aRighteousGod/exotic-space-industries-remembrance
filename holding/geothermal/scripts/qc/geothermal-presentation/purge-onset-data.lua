-- Private onset witness. Default mode isolates the spine with a UV witness.
-- Aperture mode compares native starting scale and uniformly scaled spine art.
local donor=data.raw["fluid-turret"]["ei-geothermal-purge-turret"]
local parameters=require("__esir-qc-native-tests__.fixture-config").parameters
local nozzle,endpoint=parameters.foam_nozzle_probe,parameters.foam_endpoint_probe
local methods=parameters.foam_endpoint_methods
for variant=1,(nozzle or endpoint) and 5 or 2 do
    local body=table.deepcopy(donor)
    local stream=table.deepcopy(data.raw.stream["ei-geothermal-sterilant-stream"])
    body.name="esir-qc-purge-onset-"..variant
    stream.name=body.name.."-stream"
    if methods then
        if variant==2 or variant==3 then stream.particle_fade_out_duration=2 end
        if variant==3 then stream.particle_end_alpha=0 end
        if variant>=4 then
            -- Private feasibility test: gameplay still lands at the native target.
            -- The separate visible stream has no damage/sterilization/splash actions.
            local visual=table.deepcopy(stream)
            visual.name=stream.name.."-visual"
            visual.initial_action=nil
            visual.action={type="direct",action_delivery={type="instant",target_effects={
                {type="script",effect_id="esir-qc-purge-endpoint-visual"}}}}
            visual.particle_spawn_timeout=0
            data:extend{visual}
            stream.spine_animation.tint={r=0,g=0,b=0,a=0}
            stream.particle.tint={r=0,g=0,b=0,a=0}
        end
    elseif endpoint then
        -- This witness changes transparency only; native aim/actions/muzzle are identical.
        if variant>1 then
            stream.particle_end_alpha=0
            stream.particle_fade_out_threshold=({.9,.75,.5,.25})[variant-1]
        end
    elseif nozzle then
        if variant==2 then stream.particle_start_scale=.05 end
        if variant==3 then stream.particle_start_scale=0 end
        if variant>=4 then
            local factor=variant==4 and .5 or .375
            stream.spine_animation.scale=stream.spine_animation.scale*factor
            stream.spine_animation.shift={stream.spine_animation.shift[1]*factor,
                stream.spine_animation.shift[2]*factor}
        end
    else stream.particle=nil end
    if not nozzle and not endpoint and variant==2 then
        stream.spine_animation.filename="__esir-qc-native-tests__/graphics/spine-uv-probe.png"
    end
    body.attack_parameters.ammo_type.action.action_delivery.stream=stream.name
    body.attack_parameters.ammo_type.action.action_delivery.source_effects={
        {type="script",effect_id="esir-qc-purge-onset-launch"}}
    log("ESIR_PURGE_ONSET "..serpent.line({variant=variant,stream=stream,attack=body.attack_parameters},
        {comment=false,sortkeys=true}))
    data:extend{body,stream}
end
