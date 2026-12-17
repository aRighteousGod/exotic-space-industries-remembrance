-- Private native driver. Server and both graphical clients run the same checks.
local modes=require("__exotic-space-industries-remembrance__/lib/advanced-roboport-modes")
local config=require("port-review-config")
local function save(name, data)
    local json=helpers.table_to_json(data)
    helpers.write_file(config.folder.."/"..name..".json",json,false,0)
    for _,p in pairs(game.connected_players) do
        helpers.write_file(config.folder.."/"..name..".json",json,false,p.index)
    end
end
local function snap(p,s,pos,name,zoom,gui)
    game.take_screenshot{player=p,surface=s,position=pos,resolution={1280,720},zoom=zoom,
        path=config.folder.."/"..name..".png",show_gui=gui or false,show_entity_info=false,
        force_render=true,allow_in_replay=false}
end
local function mark_players(s)
    for _,p in ipairs(game.connected_players) do
        p.set_controller{type=defines.controllers.god}
        p.teleport({0,8},s);p.zoom=0.9;p.opened=nil;p.clear_cursor()
    end
end
script.on_event(defines.events.on_tick,function(event)
    local q=storage.legacy
    if not q or #game.connected_players<config.peers then return end
    local p=game.connected_players[1]
    local s=game.surfaces["Roboport review"]
    if not q.phase then
        assert(q.a.unit_number==q.unit and q.a.backer_name=="Legacy Freight")
        assert(q.a.logistic_cell.logistic_radius==115 and q.a.logistic_cell.construction_radius==115)
        assert(q.a.get_inventory(defines.inventory.roboport_robot).get_item_count{name="construction-robot",quality="rare"}==3)
        assert(q.blueprint[1].get_blueprint_entities()[1].name==modes.item)
        assert(prototypes.item[modes.item].place_result.name==modes.list[1].name)
        mark_players(s)
        for i,role in ipairs(modes.list) do
            local x=-21+14*((i-1)%4)
            local y=51+15*math.floor((i-1)/4)
            local e=s.create_entity{name=role.name,position={x,y},force=p.force}
            e.energy=e.electric_buffer_size
        end
        q.phase="day";q.due=event.tick+30
    elseif q.phase=="day" and event.tick>=q.due then
        snap(p,s,{0,58},"day",0.63)
        q.phase="night";q.due=event.tick+20
    elseif q.phase=="night" and event.tick>=q.due then
        s.daytime=0.5;snap(p,s,{0,58},"night",0.63)
        q.phase="viewers";q.due=event.tick+20
    elseif q.phase=="viewers" and event.tick>=q.due then
        s.daytime=0
        for _,viewer in ipairs(game.connected_players) do viewer.opened=q.a end
        q.phase="selector";q.due=event.tick+90
    elseif q.phase=="selector" and event.tick>=q.due then
        snap(p,s,p.position,"selector",0.9,true)
        q.phase="switch";q.due=event.tick+90
    elseif q.phase=="switch" and event.tick>=q.due then
        remote.call("ei-roboport-review","switch_with_viewers",q.a)
        q.phase="input";q.due=event.tick+15
    elseif q.phase=="input" and event.tick>=q.due then
        local a=game.connected_players[1].opened
        assert(a.name==modes.list[2].name)
        for _,viewer in ipairs(game.connected_players) do assert(viewer.opened==a) end
        q.a=a
        mark_players(s)
        snap(p,s,p.position,"controls",0.9,true)
        save("ready",{passed=true,tick=event.tick,players=#game.connected_players,legacy=true,shared_mode=a.name,
            position=p.position,resolution=p.display_resolution})
        q.phase="physical"
    elseif q.phase=="physical" and not q.copied and p.entity_copy_source==q.a then
        q.copied=true
        save("copy",{passed=true,from=q.a.name})
    elseif q.phase=="physical" and q.pasted and q.cycled then
        local e=s.find_entities_filtered{name=modes.list[3].name,position=q.destination_position}[1]
        assert(e,"cycle must advance pasted Campus to Freight")
        save("physical",{passed=true,tick=event.tick,paste=q.pasted,cycle=q.cycled,to=e.name})
        q.phase="complete"
    end
end)
script.on_event(defines.events.on_pre_entity_settings_pasted,function(e)
    local q=storage.legacy
    if q and q.phase=="physical" and e.source==q.a and e.destination==q.b then
        q.destination_position=e.destination.position
        q.pasted=true
        save("paste",{passed=true,from=e.source.name,to=e.destination.name})
    end
end)
script.on_event("ei-cycle-advanced-roboport",function(e)
    local q=storage.legacy
    if q and q.phase=="physical" and q.pasted then q.cycled=true end
end)
script.on_event(defines.events.on_selected_entity_changed,function(e)
    local q=storage.legacy
    if q and q.phase=="physical" then
        local p=game.get_player(e.player_index)
        save("hover",{player=p.index,name=p.selected and p.selected.name or "",tick=e.tick})
    end
end)
