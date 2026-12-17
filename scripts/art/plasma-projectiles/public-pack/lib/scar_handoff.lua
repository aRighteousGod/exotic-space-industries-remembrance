-- Start the visible animation on the same engine update for projectiles and direct callers.
-- A projectile can create an explosion after the engine has already advanced explosions for that tick.
return function(cold, handoff, cooling)
    local name = cooling.name
    cooling.name = name .. "-cooling"
    local begin = {
        type = "delayed-active-trigger", name = name .. "-begin", delay = 1,
        action = {type = "direct", action_delivery = {type = "instant", source_effects = {
            {type = "create-entity", entity_name = cooling.name}
        }}}
    }
    local entry = {
        type = "explosion", name = name, flags = {"not-on-map"}, hidden = true, height = 0,
        animations = {{filename = "__core__/graphics/empty.png", width = 1, height = 1}},
        created_effect = {type = "direct", action_delivery = {type = "delayed", delayed_trigger = begin.name}}
    }
    return {
        prototypes = {cold, handoff, entry, begin, cooling},
        on_impact = {type = "create-entity", entity_name = name, check_buildability = true}
    }
end
