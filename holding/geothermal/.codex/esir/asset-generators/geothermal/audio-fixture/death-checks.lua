-- Private native regression: review workers and real production registrations.
-- Contract: README.md#entity-presentation. No shipping source changes or renders.
local scenes=require("scenes")
local M={}
local pending={}
local checks={}

local function check(name,passed)
    checks[#checks+1]={name=name,passed=not not passed}
end

---@param tick uint
function M.begin(tick)
    local rows={}
    for _,row in ipairs(prototypes.mod_data["geothermal-audio-review-audit"].data.scenes) do rows[row.name]=row end
    local surface=game.planets.nauvis.surface
    local position={-256,-256}
    surface.request_to_generate_chunks({-208,-256},2);surface.force_generate_chunk_requests()
    local tiles={}
    for x=-264,-152 do for y=-264,-248 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
    local directions={defines.direction.north,defines.direction.east,defines.direction.south,defines.direction.west}
    for _,name in ipairs{"boring-rig","advanced-boring-rig","thermal-lance-rig","abyssal-boring-rig"} do
        local full="ei-geothermal-"..name
        for index,direction in ipairs(directions) do
            if name=="thermal-lance-rig" or index==1 then
                for _,removal in ipairs{"button","native-death","silent-destroy"} do
                    local label="review/"..name.."/"..direction.."/"..removal
                    local scene=scenes.create(assert(rows[full]),tick)
                    local worker=assert(scene.helpers[1]);scene.body.direction=direction;worker.direction=direction
                    local unrelated=assert(scene.surface.create_entity{name=full.."-worker",position={20,0},force="player"})
                    check(label.."/worker-present",worker.valid)
                    if index==2 then scenes.set_running(scene,false,tick) end
                    if removal=="button" then scenes.kill(scene)
                    elseif removal=="native-death" then
                        check(label.."/body-died",scene.body.die("player"))
                        -- This is the original failure: no production owner was
                        -- registered for the scene's directly created worker.
                        check(label.."/unregistered-worker-needs-scene-cleanup",worker.valid)
                    else check(label.."/body-destroyed",scene.body.destroy{raise_destroy=false}) end
                    scenes.tick(scene,tick)
                    check(label.."/worker-removed",not worker.valid and not scene.body.valid and not scene.running)
                    check(label.."/unrelated-preserved",unrelated.valid)
                    scenes.kill(scene);scenes.tick(scene,tick+1)
                    check(label.."/repeat-safe",unrelated.valid and #scene.helpers==0)
                end
                for _,removal in ipairs{"native-death","mine","raised-destroy","silent-destroy"} do
                    local label="production/"..name.."/"..direction.."/"..removal
                    local body=assert(surface.create_entity{name=full,position=position,direction=direction,force="player",raise_built=true})
                    local worker=assert(surface.find_entity(full.."-worker",position),"Production worker was not registered")
                    check(label.."/worker-present",worker.valid)
                    if removal=="native-death" then check(label.."/body-died",body.die("enemy"))
                    elseif removal=="mine" then
                        local inventory=game.create_inventory(10)
                        check(label.."/body-mined",body.mine{inventory=inventory})
                        check(label.."/item-returned",inventory.get_item_count(full)==1)
                        inventory.destroy()
                    else check(label.."/body-destroyed",body.destroy{raise_destroy=removal=="raised-destroy"}) end
                    if removal=="silent-destroy" then
                        pending[#pending+1]={label=label,worker=worker}
                    else check(label.."/worker-removed",not worker.valid) end
                end
                -- Silent removal is asynchronous; give the next case its own
                -- location so it cannot accidentally find the pending worker.
                position={position[1]+16,position[2]}
            end
        end
    end
end

---@return table[]
function M.finish()
    -- The native object-destroyed fallback is delivered after the removal tick.
    for _,row in ipairs(pending) do check(row.label.."/worker-removed",not row.worker.valid) end
    return checks
end

return M
