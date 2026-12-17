--==============================================================================
-- ESIR FILE MAP
-- owns: curated magazine contact bursts and target-only impact substitution
-- loaded_by: scripts/data-final-updates/bullet-visuals.lua
-- cadence: data stage only; native explosions own animation and expiry
--==============================================================================
-- blueprint: .codex/esir/blueprints/combat-doctrines.md#contract
-- blueprint-ref: .codex/esir/blueprints/combat-doctrines.md#magazine-impacts
local salvo = require("__salvo-projectile-effects__.lib.graphics")
local config = require("lib/bullet-impact-config")
local catalogue = require("lib/bullet-impact-assets")
local effects = {}

-- These visitors belong to the trigger unions of this presentation pass.
---@param value table|nil
---@return table[]
local function entries(value)
    return not value and {} or (value.type and {value} or value)
end

---@param burst data.ExplosionPrototype
---@param key string
local function remove_local_smoke(burst, key)
    local prefix = "ei-"..key.."-ammo-"
    local actions = entries(burst.created_effect)
    for ai=#actions,1,-1 do
        local action = actions[ai]
        if action.type=="direct" then
            local deliveries = entries(action.action_delivery)
            for di=#deliveries,1,-1 do
                local delivery = deliveries[di]
                if delivery.type=="instant" and delivery.target_effects then
                    local targets = entries(delivery.target_effects)
                    for ti=#targets,1,-1 do
                        local target = targets[ti]
                        if target.type=="create-trivial-smoke" and
                            (target.smoke_name==prefix.."smoke" or
                            string.sub(target.smoke_name or "",1,#prefix+13)==prefix.."impact-smoke-") then
                            table.remove(targets,ti)
                        end
                    end
                    -- Preserve non-smoke triggers, their ordering and all delivery gates.
                    delivery.target_effects = #targets>0 and (delivery.target_effects.type and targets[1] or targets) or nil
                    if not delivery.target_effects and not delivery.source_effects then table.remove(deliveries,di) end
                end
            end
            action.action_delivery = #deliveries>0 and (action.action_delivery.type and deliveries[1] or deliveries) or nil
            if not action.action_delivery then table.remove(actions,ai) end
        end
    end
    burst.created_effect = #actions>0 and (burst.created_effect.type and actions[1] or actions) or nil
end

---@param burst data.ExplosionPrototype
---@param family BulletImpactFamily
---@param preset BulletImpactPreset
local function dress(burst, family, preset)
    local _, definitions = salvo.definitions(family.key, {components={"impact"},
        impact_fidelity=preset.tier, impact_scale=preset.scale})
    burst.animations = definitions[1].animations
    burst.light=nil
    burst.sound=nil
    burst.smoke=nil
    burst.smoke_count=0
    burst.scale=1
    burst.scale_deviation=0
    burst.scale_initial_deviation=0
    burst.scale_animation_speed=false
    burst.fade_in_duration=0
    burst.fade_out_duration=0
    burst.scale_in_duration=0
    burst.scale_out_duration=0
    burst.scale_initial=1
    burst.scale_end=1
    burst.scale_increment_per_tick=0
    remove_local_smoke(burst,family.key)
end

---@class BulletImpactContext
---@field enabled boolean
---@field helpers data.ExplosionPrototype[]
---@field targets table<string, string>
---@field apply_delivery fun(delivery: table, family: table)
---@field apply_projectile fun(projectile: data.ProjectilePrototype, family: table)

---@return BulletImpactContext
function effects.build()
    local preset = config.resolve()
    local context = {enabled=preset.enabled, helpers={}, targets={}}
    for _, family in ipairs(catalogue) do
        local conventional = family.key=="firearm" or family.key=="piercing" or family.key=="uranium"
        local name = conventional and "ei-bullet-impact-"..family.key or "ei-"..family.key.."-ammo-impact-burst"
        local burst = data.raw.explosion[conventional and "explosion-hit" or name]
        if burst then
            if conventional then
                -- Stable private helpers never change the shared vanilla donor.
                burst=table.deepcopy(burst)
                burst.name=name
                burst.hidden=true
                context.helpers[#context.helpers+1]=burst
            end
            context.targets[family.key]=name
            if preset.enabled then dress(burst,family,preset) end
        end
    end

    function context.apply_delivery(delivery, family)
        local target = preset.enabled and context.targets[family.key]
        if not target or delivery.type~="instant" then return end
        -- Only the initial target burst is replaced. Source effects, nested/area
        -- payloads, activation triggers and unrecognized foreign bursts stay owned.
        for _, effect in ipairs(entries(delivery.target_effects)) do
            if (effect.type=="create-entity" or effect.type=="create-explosion") and effect.entity_name=="explosion-hit" then
                effect.entity_name=target
            end
        end
    end

    function context.apply_projectile(projectile, family)
        if not preset.enabled then return end
        for _, field in ipairs{"action", "final_action"} do
            for _, action in ipairs(entries(projectile[field])) do
                if action.type=="direct" then
                    for _, delivery in ipairs(entries(action.action_delivery)) do context.apply_delivery(delivery,family) end
                end
            end
        end
    end
    return context
end

return effects
