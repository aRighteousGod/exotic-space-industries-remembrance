local prototypes={
    {"soil-dust","dirt-7-dust-particle",37},{"sand-dust","sand-1-dust-particle",32},
    {"paving-dust","dirt-7-dust-particle",24},
    {"soil-grit","dirt-7-stone-particle-tiny",44},{"soil-chip","dirt-7-stone-particle-small",58},
    {"sand-grit","sand-1-stone-particle-tiny",40},{"sand-chip","stone-particle-small",48},
    {"paving-grit","refined-concrete-stone-particle-tiny",40},
    {"paving-chip","refined-concrete-stone-particle-small",53},
    {"metal-grit","steel-chest-metal-particle-small",38},
    {"droplet","shallow-water-droplet-particle",31},{"neutral","stone-particle-tiny",35},
}
return function(prefix,size)
    size=size or 1
    for _,row in ipairs(prototypes) do
        local name,base,life=row[1],row[2],row[3]
        -- Paving gets a neutral, low-opacity dust variant on base-only installations.
        local particle=table.deepcopy(assert(data.raw["optimized-particle"][base],base))
        particle.name=prefix..name
        particle.life_time=life
        particle.fade_away_duration=math.floor(life*.60)
        particle.regular_trigger_effect=nil
        particle.ended_in_water_trigger_effect=nil
        particle.ended_on_ground_trigger_effect=nil
        local scale=(name:find("dust",1,true) and 1.85 or (name:find("chip",1,true) and 1.38 or 1.55))*size
        local function resize(anim)
            if not anim then return end
            if anim.sheet then
                anim.sheet.scale=(anim.sheet.scale or 1)*scale
            else
                for _,part in ipairs(anim) do part.scale=(part.scale or 1)*scale end
            end
        end
        resize(particle.pictures)
        resize(particle.shadows)
        if name:find("dust",1,true) then
            particle.vertical_acceleration=-.0014*size
            particle.movement_modifier=.975
            if name=="paving-dust" then particle.pictures.sheet.tint={.65,.63,.59,.55} end
            if name=="soil-dust" then particle.pictures.sheet.tint={.79,.63,.43,.86} end
        else
            particle.vertical_acceleration=-.006*size
            particle.movement_modifier=.993
            particle.movement_modifier_when_on_ground=.56
        end
        data:extend({particle})
    end
end
