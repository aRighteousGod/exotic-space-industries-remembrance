local names = {"ei-exotic-magazine-body", "ei-exotic-magazine-driver", "ei-exotic-magazine-core"}
local payloads = {"compound", "corrosive", "cryo", "oxyfluoride", "morphium", "hexafluoride", "arc", "neutron"}
for _, payload in ipairs(payloads) do
    names[#names + 1] = "ei-magazine-payload-" .. payload
end
return {names = names, payloads = payloads}
