--==============================================================================
-- ESIR FILE MAP
-- owns: curated magazine flight graphics, native residue and instant tracer fallback
-- loaded_by: data-final-fixes.lua, after ballistic conversion and before spider probes
-- cadence: data stage only; native effects own playback and expiry
--==============================================================================
-- blueprint: .codex/esir/blueprints/combat-doctrines.md#contract
-- blueprint-ref: .codex/esir/blueprints/combat-doctrines.md#magazine-presentation
local visual = require("lib/bullet-visual-config").resolve()
local catalogue = require("lib/bullet-visual-assets")
local helpers = {}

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

---@param family table
---@param kind string
---@return table
local function animation(family, kind)
    local layers = {}
    -- Effects draw first so the opaque body covers any overlap at its rear.
    local sources = {}
    for _, layer in ipairs(family[kind]) do sources[#sources+1]={sprite=layer, body=false} end
    if kind=="flight" then
        for _, layer in ipairs(family.body) do sources[#sources+1]={sprite=layer, body=true} end
    end
    for _, source in ipairs(sources) do
        local layer=source.sprite
        local sprite = table.deepcopy(layer)
        sprite.scale=(sprite.scale or 1)*(source.body and visual.body_scale or visual.effect_scale)
        sprite.priority="high"
        if kind=="flight" and not source.body and family.flight_body_anchor then
            -- Move the straight wake with the resized body's rear; its own size stays independent.
            sprite.shift={0,family.flight_body_anchor*(visual.body_scale-visual.effect_scale)}
        end
        if kind=="flight" or kind=="tracer" then
            -- Preserve the shared padded origin when core and wake rotate.
            sprite.flags={"no-crop"}
            sprite.rotate_shift=true
        end
        layers[#layers+1]=sprite
    end
    return {layers=layers}
end

---@param projectile data.ProjectilePrototype
---@param family table
local function dress(projectile, family)
    projectile.animation=animation(family,"flight")
    projectile.rotatable=true
    -- Existing impact behavior, shadows and lights keep their original owner.
    if visual.residue and family.residue then
        projectile.smoke=projectile.smoke or {}
        projectile.smoke[#projectile.smoke+1]={name="ei-bullet-residue-"..family.key,
            frequency=visual.frequency,position={0,0},deviation={0,0},
            starting_vertical_speed=0,starting_frame=0,starting_frame_deviation=0}
    end
    if mods["bullet-trails"] then
        if projectile.action then remove_external_trails(projectile.action) end
        if projectile.final_action then remove_external_trails(projectile.final_action) end
    end
end

for _, family in ipairs(catalogue) do
    local tracer="ei-bullet-tracer-"..family.key
    helpers[#helpers+1]={type="explosion",name=tracer,flags={"not-on-map","placeable-off-grid"},hidden=true,
        beam=true,rotate=true,correct_rotation=true,height=1,animations=animation(family,"tracer")}
    if family.residue then
        helpers[#helpers+1]={type="trivial-smoke",name="ei-bullet-residue-"..family.key,
            animation=animation(family,"residue"),duration=visual.duration,fade_away_duration=10,
            color={1,1,1,1},start_scale=1,end_scale=1,spread_duration=0,
            affected_by_wind=false,movement_slow_down_factor=0,cyclic=false,
            show_when_smoke_off=false}
    end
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
                        if saved and visual.enabled then dress(saved,family) end
                        if projectile and delivery.projectile~=owned then
                            -- A private clone protects unrelated consumers of a shared foreign projectile.
                            local copy=table.deepcopy(projectile)
                            copy.name="ei-bullet-visual-"..family.key.."-"..branch.."-"..ai.."-"..di
                            copy.hidden=true
                            if visual.enabled then dress(copy,family);delivery.projectile=copy.name end
                            helpers[#helpers+1]=copy
                        elseif saved then
                            -- Keep clone identities across the native trajectory toggle as well.
                            local copy=table.deepcopy(saved)
                            copy.name="ei-bullet-visual-"..family.key.."-"..branch.."-"..ai.."-"..di
                            helpers[#helpers+1]=copy
                        end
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
