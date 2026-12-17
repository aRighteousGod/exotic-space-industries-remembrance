-- Resolve Factorio's cross-mod require syntax in offline Lua fixtures.
local prefix = "__salvo-projectile-effects__."
-- Honor staged candidate tables supplied by the art generators as well.
for _, name in ipairs{"bullet-visual-assets","bullet-impact-assets"} do
    if package.loaded["lib/"..name] then
        package.loaded[prefix.."lib."..name] = package.loaded["lib/"..name]
    end
end
table.insert(package.searchers, 2, function(module)
    if module:sub(1,#prefix) == prefix then
        local path = module:sub(#prefix+1):gsub("%.","/")
        return assert(loadfile("../salvo-projectile-effects/salvo-projectile-effects/"..path..".lua"))
    end
end)
