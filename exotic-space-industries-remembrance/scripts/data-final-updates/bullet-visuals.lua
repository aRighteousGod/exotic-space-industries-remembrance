--==============================================================================
-- ESIR FILE MAP
-- owns: curated magazine flight graphics, contact impacts, residue and instant tracers
-- loaded_by: data-final-fixes.lua, after ballistic conversion and before spider probes
-- cadence: data stage only; native effects own playback and expiry
--==============================================================================
-- blueprint: .codex/esir/blueprints/combat-doctrines.md#contract
-- blueprint-ref: .codex/esir/blueprints/combat-doctrines.md#magazine-presentation
local salvo = require("__salvo-projectile-effects__.lib.graphics")
local visual = require("lib/bullet-visual-config").resolve()
local catalogue = require("lib/bullet-visual-assets")
-- blueprint-ref: .codex/esir/blueprints/combat-doctrines.md#magazine-impacts
local impact = require("lib/bullet-impact-effects").build()
local helpers = impact.helpers

-- These visitors follow trigger unions; they are intentionally local to this pass.
---@param value table|nil
---@return table[]
local function entries(value)
    return not value and {} or (value.type and {value} or value)
end

local external_trails = {}
for _, color in ipairs{"basic", "piercing", "blue", "cyan", "green", "magenta", "olive",
    "orange", "purple", "red", "teal", "white", "yellow"} do
    for _,suffix in ipairs{"","-faint"} do
        local name="bullet-beam-"..color..suffix
        local prototype=data.raw.explosion[name]
        if prototype and prototype.beam and not prototype.created_effect and not prototype.explosion_effect then
            external_trails[name]=true
        end
    end
end

---@param value table
local function remove_external_trails(value)
    for index=#value,1,-1 do
        local effect = value[index]
        if type(effect)=="table" and (effect.type=="create-explosion" or effect.type=="create-entity")
            and external_trails[effect.entity_name] then table.remove(value,index) end
    end
    for key, child in pairs(value) do
        if type(child)=="table" then
            if (child.type=="create-explosion" or child.type=="create-entity")
                and external_trails[child.entity_name] then value[key]=nil
            else remove_external_trails(child) end
        end
    end
end

---@param projectile data.ProjectilePrototype
---@param fx table
local function dress(projectile, fx)
    projectile.animation = table.deepcopy(fx.flight.animation)
    projectile.rotatable = fx.flight.rotatable
    if visual.residue and fx.residue then
        projectile.smoke = projectile.smoke or {}
        projectile.smoke[#projectile.smoke+1] = table.deepcopy(fx.residue)
    end
    if mods["bullet-trails"] then
        if projectile.action then remove_external_trails(projectile.action) end
        if projectile.final_action then remove_external_trails(projectile.final_action) end
    end
end

for _, family in ipairs(catalogue) do
    -- All private helper names survive changes of the startup preset and existing saves.
    local fx, definitions = salvo.definitions(family.key, {components={"flight","tracer","residue"},
        body_scale=visual.body_scale, effect_scale=visual.effect_scale}, {
        tracer="ei-bullet-tracer-"..family.key, residue="ei-bullet-residue-"..family.key})
    local tracer = fx.tracer.entity_name
    for _, prototype in ipairs(definitions) do helpers[#helpers+1] = prototype end
    local ammo=data.raw.ammo[family.ammo]
    if ammo and ammo.ammo_type then
        local kinds=ammo.ammo_type[1] and ammo.ammo_type or {ammo.ammo_type}
        for branch,kind in ipairs(kinds) do
            for ai,action in ipairs(entries(kind.action)) do
                if action.type=="direct" then
                    for di,delivery in ipairs(entries(action.action_delivery)) do
                        local owned="ei-ballistic-divergence-"..family.ammo.."-"..branch.."-"..ai.."-"..di
                        local projectile=delivery.type=="projectile" and data.raw.projectile[delivery.projectile]
                        local saved=data.raw.projectile[owned]
                        if saved and visual.enabled then dress(saved,fx) end
                        if saved then impact.apply_projectile(saved,family) end
                        if projectile and delivery.projectile~=owned then
                            -- A private clone protects unrelated consumers of a shared foreign projectile.
                            local copy=table.deepcopy(projectile)
                            copy.name="ei-bullet-visual-"..family.key.."-"..branch.."-"..ai.."-"..di
                            copy.hidden=true
                            if visual.enabled then dress(copy,fx) end
                            impact.apply_projectile(copy,family)
                            if visual.enabled or impact.enabled then delivery.projectile=copy.name end
                            helpers[#helpers+1]=copy
                        elseif saved then
                            -- Keep clone identities across the native trajectory toggle as well.
                            local copy=table.deepcopy(saved)
                            copy.name="ei-bullet-visual-"..family.key.."-"..branch.."-"..ai.."-"..di
                            helpers[#helpers+1]=copy
                        end
                        impact.apply_delivery(delivery,family)
                        if visual.enabled and delivery.type=="instant" and delivery.target_effects then
                            local effects=entries(delivery.target_effects)
                            if mods["bullet-trails"] then remove_external_trails(effects) end
                            effects[#effects+1]={type="create-explosion",entity_name=tracer,
                                only_when_visible=true,show_in_tooltip=false,trigger_created_entity=false}
                            delivery.target_effects=effects
                        end
                    end
                end
            end
        end
    end
end
data:extend(helpers)
