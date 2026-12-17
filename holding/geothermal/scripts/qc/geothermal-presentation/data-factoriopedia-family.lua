-- Append only private observer calls; preserve authored init/update and mods.
local rows=data.raw["mod-data"]["esir-qc-geothermal-presentation"].data.scenes
assert(#rows==31)
local selected={}
for _,row in ipairs(rows) do
    if row.name~="ei-geothermal-purge-turret" then
        local scene=assert(data.raw[row.kind][row.name].factoriopedia_simulation)
        selected[#selected+1]={name=row.name,kind=row.kind,mods=table.deepcopy(scene.mods or {}),
            init=scene.init,update=scene.update,init_update_count=scene.init_update_count}
        scene.mods=table.deepcopy(scene.mods or {})
        for _,name in ipairs(scene.mods) do assert(name~="esir-qc-native-tests") end
        scene.mods[#scene.mods+1]="esir-qc-native-tests"
        local function probe(phase)
            return string.format('remote.call("esir-factoriopedia-family","probe",%q,%q)',row.name,phase)
        end
        local function guarded(code,phase)
            return 'local esir_ok,esir_error=xpcall(function()\n'..code..
                '\nend,debug.traceback)\nif not esir_ok then\n'..
                string.format('remote.call("esir-factoriopedia-family","failure",%q,%q,esir_error)',row.name,phase)..
                '\nerror(esir_error,0)\nend'
        end
        scene.init=guarded(scene.init.."\n"..probe("init"),"init")
        scene.update=guarded(probe("before").."\n"..(scene.update or "").."\n"..probe("after"),"update")
    end
end
assert(#selected==30)
data:extend{{type="mod-data",name="esir-qc-factoriopedia-family",data={scenes=selected}}}
