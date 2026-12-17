-- Private audio audition clones. Contract: README.md#contract.
-- This file runs after the selected ESIR pack. The remaster changes samples;
-- the reimagined candidate also uses the selected reduced-overlap sound profile.
-- All other attack and presentation fields inherit.
local original = assert(data.raw["ammo-turret"]["ei-gatling-turret"])
local baseline = assert(data.raw["ammo-turret"]["gun-turret"])
local audit = {original=table.deepcopy(original.attack_parameters), vanilla=table.deepcopy(baseline.attack_parameters),
    presentation={}}
for _, spec in ipairs({{name="remaster",title="Minigun: remastered original"},
                      {name="reimagined",title="Minigun: reimagined stereo"}}) do
    ---@type data.AmmoTurretPrototype
    local clone = table.deepcopy(original)
    clone.name = "audio-review-"..spec.name
    clone.localised_name = {"",spec.title}
    clone.minable = nil
    clone.next_upgrade = nil
    clone.attack_parameters.sound.variations = {}
    local count = spec.name == "reimagined" and 4 or 1
    for i=1,count do
        local filename = spec.name == "reimagined" and ("reimagined-"..i..".ogg") or "remaster.ogg"
        clone.attack_parameters.sound.variations[i] = {
            filename="__esir-qc-native-tests__/audio/"..filename,
            volume=spec.name == "reimagined" and 0.56 or original.attack_parameters.sound.variations[1].volume,
        }
    end
    if spec.name == "reimagined" then
        clone.attack_parameters.sound.aggregation = {
            max_count=6, priority="newest", remove=true,
            count_already_playing=true, progress_threshold=1,
        }
    end
    audit[spec.name] = table.deepcopy(clone.attack_parameters)
    -- Full prototype comparison excludes only the intentional private identity and audio.
    local parity = table.deepcopy(clone)
    for _,key in ipairs({"name","localised_name","minable","next_upgrade","attack_parameters"}) do
        parity[key] = table.deepcopy(original[key])
    end
    audit.presentation[spec.name] = {inherited=serpent.line(parity,{sortkeys=true})==serpent.line(original,{sortkeys=true}),
        preparing_sound=table.deepcopy(clone.preparing_sound),folding_sound=table.deepcopy(clone.folding_sound)}
    data:extend({clone})
end
local target = table.deepcopy(data.raw.wall["stone-wall"])
target.name = "audio-review-target"
target.max_health = 1000000000
-- Let the native turret wake and reacquire after folding, without a script
-- repeatedly assigning a non-military wall target during the attack.
target.is_military_target = true
target.minable = nil
target.next_upgrade = nil
target.damaged_trigger_effect = nil
data:extend({target, {type="mod-data",name="audio-review-audit",data=audit}})
