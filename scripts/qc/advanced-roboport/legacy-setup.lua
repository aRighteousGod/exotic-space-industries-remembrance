-- Private helper for a map made with the pre-mode port and an old blueprint.
script.on_init(function()
    if remote.interfaces.freeplay then remote.call("freeplay","set_skip_intro",true) end
    local s=game.create_surface("Roboport review",{autoplace_settings={entity={treat_missing_as_default=false}}})
    s.request_to_generate_chunks({0,35},4); s.force_generate_chunk_requests()
    local floor={}
    for x=-48,48 do for y=-12,88 do floor[#floor+1]={name="refined-concrete",position={x,y}} end end
    s.set_tiles(floor)
    s.daytime=0;s.freeze_daytime=true
    local function old(x)
        local e=assert(s.create_entity{name="ei-advanced-port",position={x,0},force="player"})
        e.energy=e.electric_buffer_size
        return e
    end
    local a,b=old(-8),old(8)
    a.backer_name="Legacy Freight"
    a.get_inventory(defines.inventory.roboport_robot).insert{name="construction-robot",count=3,quality="rare"}
    local book=game.create_inventory(1)
    book[1].set_stack{name="blueprint",count=1}
    book[1].create_blueprint{surface=s,force="player",area=a.bounding_box}
    storage.legacy={a=a,b=b,blueprint=book,unit=a.unit_number}
    assert(not prototypes.entity["ei-advanced-port-district"])
end)
