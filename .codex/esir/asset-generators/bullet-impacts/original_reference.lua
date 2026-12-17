-- Offline source extraction only; this does not run Factorio or validate prototypes.
local repo, engine, output, cold_source = arg[1], arg[2], arg[3], arg[4]
package.preload.util = function()
    return {by_pixel = function(x, y) return {x / 32, y / 32} end}
end
table.deepcopy = function(value)
    if type(value) ~= "table" then return value end
    local copy = {}
    for k, v in pairs(value) do copy[table.deepcopy(k)] = table.deepcopy(v) end
    return copy
end
local animations = dofile(engine .. "/data/base/prototypes/entity/explosion-animations.lua")
ei_graphics_3_path = "__exotic-space-industries-remembrance-graphics-3__/"
data = {raw = {explosion = {
    ["explosion-hit"] = {type = "explosion", name = "explosion-hit", animations = animations.hit_explosion(),
        smoke = "smoke-fast", smoke_count = 1, smoke_slow_down_factor = 1},
    ["explosion-gunshot"] = {type = "explosion", name = "explosion-gunshot", animations = animations.gunshot()},
    ["big-explosion"] = {type = "explosion", name = "big-explosion", animations = animations.big_explosion()},
}}}
function data:extend(prototypes)
    for _, prototype in ipairs(prototypes) do
        self.raw[prototype.type] = self.raw[prototype.type] or {}
        self.raw[prototype.type][prototype.name] = prototype
    end
end
-- Cold Biters owns cryo's original donor. Sound is not displayed and the ESIR
-- factory explicitly removes it; use the actual donor's animation source.
assert(cold_source, "Retained Cold Biters explosion source required")
package.preload["__base__/prototypes/entity/sounds.lua"] = function()
    return {small_explosion={}, medium_explosion={}, large_explosion=function() return {} end}
end
settings = {startup={["cb-DamageScaler"]={value=1}}}
util = require("util")
dofile(cold_source)
settings.startup["ei-bullet-lingering-style"] = {value="original"}
dofile(repo .. "/exotic-space-industries-remembrance/prototypes/computer-age/exotic-magazine-effects.lua")
local rows = {}
for _, key in ipairs({"firearm", "corrosive", "morphium", "piercing", "uranium", "compound", "cryo", "oxyfluoride", "hexafluoride", "arc", "neutron"}) do
    local conventional = key=="firearm" or key=="piercing" or key=="uranium"
    local name = conventional and "explosion-hit" or "ei-" .. key .. "-ammo-impact-burst"
    local burst = assert(data.raw.explosion[name])
    local smokes = {}
    for _, effect in ipairs(burst.created_effect and burst.created_effect.action_delivery.target_effects or {}) do
        if effect.type == "create-trivial-smoke" then
            smokes[#smokes + 1] = {trigger = effect, prototype = assert(data.raw["trivial-smoke"][effect.smoke_name])}
        end
    end
    rows[#rows + 1] = {key = key, burst = burst, smokes = smokes}
end
local function json(value)
    local kind = type(value)
    if kind == "string" then
        return '"' .. value:gsub('\\', '\\\\'):gsub('"', '\\"'):gsub('\n', '\\n') .. '"'
    elseif kind == "number" or kind == "boolean" then return tostring(value)
    elseif kind == "nil" then return "null" end
    assert(kind == "table")
    local parts = {}
    if #value > 0 then
        for _, item in ipairs(value) do parts[#parts + 1] = json(item) end
        return "[" .. table.concat(parts, ",") .. "]"
    end
    local keys = {}
    for key in pairs(value) do keys[#keys + 1] = key end
    table.sort(keys)
    for _, key in ipairs(keys) do parts[#parts + 1] = json(key) .. ":" .. json(value[key]) end
    return "{" .. table.concat(parts, ",") .. "}"
end
local file = assert(io.open(output, "wb"))
file:write(json({families = rows, evidence = "offline source extraction; not engine final data"}), "\n")
file:close()
