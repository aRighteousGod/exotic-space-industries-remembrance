local components = require("components")

local function poll()
    local checks = {}
    local function check(name, passed)
        checks[#checks + 1] = {name = name, passed = passed}
    end

    check("salvo-library-loaded", script.active_mods["salvo-projectile-effects"] ~= nil)
    check("salvo-standalone-guide-absent", remote.interfaces["salvo-projectile-effects"] == nil)
    for _, module in ipairs({"ballistics", "lighting"}) do
        local toggle = "salvo-" .. module
        check(toggle .. "-suppressed", prototypes.mod_setting[toggle].hidden
            and prototypes.mod_setting[toggle .. "-preset"].hidden and not settings.startup[toggle].value)
    end

    local belt = assert(game.surfaces[1].create_entity{name = "transport-belt", position = {0.5, 0.5}, force = "player"})
    local lane = belt.get_transport_line(1)
    for _, name in ipairs(components.names) do
        local recipe = prototypes.recipe[name]
        local product = recipe and recipe.products[1]
        check(name .. "-product", product and product.name == name and product.amount == 1)
        check(name .. "-belt", lane.insert_at_back{name = name, count = 1} and lane.get_item_count(name) == 1)
        lane.clear()
    end
    belt.destroy()

    for _, payload in ipairs(components.payloads) do
        local ammo = "ei-" .. payload .. "-ammo"
        local standalone = "salvo-" .. payload .. "-magazine"
        check(standalone .. "-absent", not prototypes.item[standalone]
            and not prototypes.recipe[standalone] and not prototypes.technology[standalone])
        local recipe = assert(prototypes.recipe[ammo], ammo)
        local ingredients = {}
        for _, ingredient in ipairs(recipe.ingredients) do
            ingredients[ingredient.name] = ingredient.amount
        end
        check(ammo .. "-assembly", #recipe.ingredients == 2
            and ingredients["ei-exotic-magazine-core"] == 1
            and ingredients["ei-magazine-payload-" .. payload] == 1
            and recipe.products[1].name == ammo and recipe.products[1].amount == 1)
    end
    return {complete = true, checks = checks}
end

return {poll = poll}
