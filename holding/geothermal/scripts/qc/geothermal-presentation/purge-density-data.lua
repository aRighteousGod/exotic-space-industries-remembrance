-- Private matched-age opacity comparison on the selected visual layer.
local parameters=require("__esir-qc-native-tests__.fixture-config").parameters
local packet,landing=parameters.foam_packet_probe,parameters.foam_landing_probe
local donor=data.raw["fluid-turret"]["ei-geothermal-purge-turret"]
local stream_donor=data.raw.stream["ei-geothermal-sterilant-stream"]
local opacities=landing and {1,0,1,.18,.09} or packet and {1,.25,0} or {.2,.35}
local recurring={.35,.35,0,.06,.03}
for index,opacity in ipairs(opacities) do
    local body=table.deepcopy(donor)
    local stream=table.deepcopy(stream_donor)
    body.name="esir-qc-purge-density-"..index
    stream.name=body.name.."-stream"
    if landing then
        for _,role in ipairs{"initial","recurring"} do
            local first=role=="initial"
            local action=first and stream.initial_action or stream.action
            local effect=action[3].action_delivery.target_effects[1]
            local explosion=table.deepcopy(data.raw.explosion[effect.entity_name])
            explosion.name=body.name.."-"..role
            local alpha=first and opacity or recurring[index]
            for _,animation in ipairs(explosion.animations) do
                animation.tint={r=alpha,g=alpha,b=alpha,a=alpha}
            end
            explosion.created_effect={type="direct",action_delivery={type="instant",target_effects={
                {type="script",effect_id="esir-qc-purge-landing-"..index.."-"..role}}}}
            effect.entity_name=explosion.name
            -- Native trigger probabilities must be positive. Remove only the
            -- appended cosmetic action when this comparison disables a layer.
            if alpha==0 then table.remove(action,3) end
            data:extend{explosion}
        end
        local delivery=body.attack_parameters.ammo_type.action.action_delivery
        local effects=delivery.source_effects or {}
        if effects.type then effects={effects} end
        effects[#effects+1]={type="script",effect_id="esir-qc-purge-landing-"..index.."-launch"}
        delivery.source_effects=effects
    elseif packet then
        if opacity==0 then stream.particle=nil
        else stream.particle.tint={r=opacity,g=opacity,b=opacity,a=opacity} end
    else
        stream.spine_animation.tint={r=opacity,g=opacity,b=opacity,a=opacity}
    end
    body.attack_parameters.ammo_type.action.action_delivery.stream=stream.name
    -- Bind the complete resolved input in the retained engine log, including
    -- defaults inherited from other mods before this private final-fixes file.
    log("ESIR_PURGE_DENSITY "..serpent.line({index=index,opacity=opacity,recurring_opacity=landing and recurring[index],
        layer=landing and "landing" or packet and "particle" or "spine",
        stream=stream,attack=body.attack_parameters},{comment=false,sortkeys=true}))
    data:extend{body,stream}
end
