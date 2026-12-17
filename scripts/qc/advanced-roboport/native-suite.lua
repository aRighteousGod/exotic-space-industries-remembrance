local support = require("__esir-qc-native-tests__.support")
local modes = require("lib/advanced-roboport-modes")
local owner = require("scripts/control/advanced-roboport")
local checks = {}
local function check(label, condition)
    assert(condition, label)
    checks[#checks+1] = {name=label, passed=true}
end
local function make(surface, name, x, y, quality)
    return assert(surface.create_entity{name=name, position={x,y}, force="player", quality=quality})
end
local function powered(surface, mode, x, y)
    local e = make(surface, modes.list[mode].name, x, y)
    e.energy = e.electric_buffer_size
    return e
end
local function pad(s,x,y,r)
    local tiles={}
    for i=x-r,x+r do for j=y-r,y+r do tiles[#tiles+1]={name="grass-1",position={i,j}} end end
    s.set_tiles(tiles)
end
local function jobs(q)
    local s=q.surface
    for _,x in ipairs({600,1100,1600}) do
        s.request_to_generate_chunks({x+50,0},3)
    end
    s.force_generate_chunk_requests()
    for _,x in ipairs({600,1100}) do
        pad(s,x,0,12)
        pad(s,x+100,0,8)
    end
    q.dispatch=powered(s,5,600,0)
    q.builder=powered(s,4,1100,0)
    game.forces.player.worker_robots_speed_modifier=4
    for _,e in ipairs({q.dispatch,q.builder}) do
        local robots=e.get_inventory(defines.inventory.roboport_robot)
        robots.insert{name="ei-advanced-logistic-bot",count=8}
        robots.insert{name="ei-advanced-construction-bot",count=8}
        local provider=make(s,"passive-provider-chest",e.position.x+7,0)
        provider.insert{name="iron-plate",count=80}
        provider.insert{name=modes.item,count=1}
        local ghost=assert(s.create_entity{name="entity-ghost",inner_name=modes.list[7].name,
            force="player",position={e.position.x+100,0},expires=false})
        if e==q.dispatch then q.dispatch_ghost=ghost else q.build_ghost=ghost end
    end
    q.requester=make(s,"requester-chest",700,7)
    local section=q.requester.get_logistic_sections().get_section(1)
    section.set_slot(1,{value={name="iron-plate",quality="normal",comparator="="},min=10})
    q.charger=powered(s,6,1600,0)
    for i=1,36 do
        local angle=i*2*math.pi/36
        local bot=make(s,"ei-advanced-logistic-bot",1600+6*math.cos(angle),6*math.sin(angle))
        bot.energy=0
    end
    q.old_energy=q.rows[7].energy
    q.peak=0
    for _,pair in ipairs({q.district,q.campus}) do
        local a,b=pair[1],pair[2]
        local mid=(a.position.x+b.position.x)/2
        pad(s,math.floor(mid),math.floor(a.position.y),3)
        for _,e in ipairs(pair) do
            e.get_inventory(defines.inventory.roboport_robot).insert{name="ei-advanced-construction-bot",count=3}
            local supply=make(s,"passive-provider-chest",e.position.x+7,e.position.y)
            supply.insert{name="transport-belt",count=10}
            if e==q.district[1] then
                supply.insert{name="iron-plate",count=20}
                e.get_inventory(defines.inventory.roboport_robot).insert{name="ei-advanced-logistic-bot",count=5}
            end
        end
        pair.ghost=assert(s.create_entity{name="entity-ghost",inner_name="transport-belt",force="player",
            position={mid,a.position.y},expires=false})
    end
    q.cross_request=make(s,"requester-chest",q.district[2].position.x+8,q.district[2].position.y+2)
    q.cross_request.get_logistic_sections().get_section(1).set_slot(1,
        {value={name="iron-plate",quality="normal",comparator="="},min=5})
    q.refill=powered(s,7,144,-96)
    make(s,"substation",152,-96)
    local supply=make(s,"electric-energy-interface",156,-96)
    supply.power_production=60e6
    q.refill.energy=0
end
local function setup()
    local s = game.create_surface("advanced-roboport-qc", {autoplace_settings={
        entity={treat_missing_as_default=false}, tile={treat_missing_as_default=false}, decorative={treat_missing_as_default=false}}})
    s.request_to_generate_chunks({0,0}, 14)
    s.force_generate_chunk_requests()
    local state = {surface=s, rows={}, start=game.tick}
    storage.advanced_port_qc = state
    for index, role in ipairs(modes.list) do state.rows[index] = powered(s,index,16*index,-96) end
    local bag = game.create_inventory(2)
    bag[1].set_stack{name="blueprint-book",count=1}
    local book = bag[1].get_inventory(defines.inventory.item_main)
    assert(book.insert{name="blueprint",count=1} == 1, "add book page")
    book[1].create_blueprint{surface=s, force="player", area={{8,-103},{120,-89}}}
    check("book export/import", bag[2].import_stack(bag[1].export_stack()) == 0)
    local bp = bag[2].get_inventory(defines.inventory.item_main)[1]
    local names = {}
    for _, entry in pairs(bp.get_blueprint_entities()) do names[entry.name]=true end
    local ghosts = bp.build_blueprint{surface=s,force="player",position={32,-180},skip_fog_of_war=true}
    check("seven ghosts", #ghosts == 7)
    for _, ghost in pairs(ghosts) do
        local name = ghost.ghost_name
        check("serialized "..name, names[name] and modes.by_name[name])
        local _, body = ghost.revive()
        check("rebuilt "..name, body and body.name == name)
    end
    state.book = bag
    local wire_id = defines.wire_connector_id.circuit_red
    local anchor = make(s,"constant-combinator",-200,6)
    local player=game.connected_players[1]
    if player then player.teleport({-207,0},s) end
    for _, base in ipairs(modes.list) do
        for _, selected in ipairs(modes.list) do
            local source = make(s,selected.name,-230,0)
            local old = make(s,base.name,-200,0,"rare")
            old.backer_name = "QC"
            old.health = 777
            old.energy = 12345678
            old.get_inventory(defines.inventory.roboport_robot)[2].set_stack{name="construction-robot",count=4,quality="uncommon"}
            local materials = old.get_inventory(defines.inventory.roboport_material)
            materials[3].set_stack{name="repair-pack",count=2}
            materials[3].durability = 29
            source.get_or_create_control_behavior().read_robot_stats=true
            local request = assert(source.get_logistic_sections(),"roboport request sections")
            local section = request.sections_count > 0 and request.get_section(1) or request.add_section()
            section.set_slot(1,{value={name="logistic-robot",quality="normal",comparator="="},min=3})
            local peer = anchor.get_wire_connector(wire_id,true)
            assert(old.get_wire_connector(wire_id,true).connect_to(peer))
            old.copy_settings(source)
            local pasted_name = old.backer_name
            local dest
            if player then
                local position=old.position
                script.get_event_handler(defines.events.on_entity_settings_pasted){
                    source=source,destination=old,player_index=player.index,tick=game.tick}
                dest=old.valid and old or s.find_entities_filtered{position=position,name=selected.name}[1]
            else dest=owner.switch(old,source.name) end
            assert(dest,"switch "..base.key.." to "..selected.key)
            local request_after = dest.get_logistic_sections().get_section(1)
            local saved = dest.get_inventory(defines.inventory.roboport_robot)[2]
            local pack = dest.get_inventory(defines.inventory.roboport_material)[3]
            check(base.key.."/"..selected.key, dest.name == selected.name and dest.health == 777 and
                dest.energy == 12345678 and dest.quality.name == "rare" and dest.backer_name == pasted_name
                and saved.count == 4 and saved.quality.name == "uncommon" and pack.count==2 and pack.durability==29
                and dest.get_wire_connector(wire_id,false).is_connected_to(peer)
                and dest.get_control_behavior().read_robot_stats and request_after and request_after.get_slot(1).min==3)
            dest.destroy()
            source.destroy()
        end
    end
    if player then
        local e=make(s,modes.item,-200,0,"rare")
        player.opened=e
        local function button(name)
            local body=player.gui.relative[owner.gui].body
            return name=="apply" and body.apply or body.choices[name]
        end
        local function click(name)
            script.get_event_handler(defines.events.on_gui_click){element=button(name),player_index=player.index,
                tick=game.tick,button=defines.mouse_button_type.left}
        end
        check("native open builds rare mode panel",button("freight").toggled)
        click("campus")
        local viewer=storage.ei_port_viewers[player.index]
        check("preview is private and source remains Freight", #viewer.preview==2 and viewer.preview[1].players[1]==player and e.valid)
        local first_line=viewer.preview[1]
        player.opened=nil
        check("cancel removes preview",not first_line.valid and e.valid)
        player.opened=e
        click("campus"); click("apply")
        local changed=player.opened
        check("apply retains viewer and updates quality",changed.name==modes.list[2].name and changed.quality.name=="rare" and button("campus").toggled)
        check("quality charging readout",player.gui.relative[owner.gui].body.actual.caption[5]==string.format("%g",12*changed.quality.logistic_cell_charging_energy_multiplier))
        player.opened=nil
        local position=changed.position
        for step=1,#modes.list do
            player.update_selected_entity(position)
            assert(player.selected==changed,"hover current mode")
            script.get_event_handler(modes.input){player_index=player.index,tick=game.tick}
            local expected=modes.list[(step+1)%#modes.list+1]
            changed=s.find_entities_filtered{name=expected.name,position=position}[1]
            check("cycle input selects "..expected.key,changed and changed.valid)
        end
        changed.order_deconstruction("player")
        check("planned deconstruction refuses switch intact",not owner.switch(changed,modes.item) and changed.valid)
        changed.destroy()
    end
    state.district = {powered(s,1,-350,280),powered(s,1,-222,280)}
    state.campus = {powered(s,2,0,290),powered(s,2,192,290)}
    state.edge = {powered(s,1,-350,-300),powered(s,1,-238,-300)}
    state.outside = {powered(s,1,380,-400),powered(s,1,493,-400)}
    jobs(state)
end

remote.add_interface("esir-native-tests",{step=function(tick)
    local q = storage.advanced_port_qc
    if support.phase()=="reload" then
        check("reloaded book",q.book[2].get_inventory(defines.inventory.item_main)[1].get_blueprint_entity_count()==7)
        for i, role in ipairs(modes.list) do check("reloaded "..role.key,q.rows[i].name==role.name) end
        return {complete=true,checks=checks}
    end
    if not q then setup(); return {complete=false} end
    local age=tick-q.start
    if age==1 then q.old_energy=q.rows[7].energy end
    if age==2 then check("outpost idle draw",math.abs(q.old_energy-q.rows[7].energy-8e5/60)<1) end
    if age==15 then q.refill_start=q.refill.energy end
    if age==16 then
        local mw=(q.refill.energy-q.refill_start)*60/1e6
        check("under-load Outpost net refill MW "..mw,mw>14 and mw<=16.001)
    end
    local charging=q.charger.logistic_cell.charging_robot_count
    q.peak=math.max(q.peak,charging)
    if charging==24 and not q.switched_busy then
        q.charger=assert(owner.switch(q.charger,modes.list[1].name))
        q.switched_busy=true
    end
    for _,e in ipairs({q.dispatch,q.builder,q.charger}) do e.energy=e.electric_buffer_size end
    if age == 3 then
        for _, case in ipairs({{q.district,{-286,280}},{q.campus,{96,290}}}) do
            local a,b=case[1][1].logistic_cell,case[1][2].logistic_cell
            check("separate networks "..case[2][1], a.transmitting and b.transmitting and a.logistic_network ~= b.logistic_network)
            check("shared construction strip "..case[2][1], a.is_in_construction_range(case[2]) and b.is_in_construction_range(case[2])
                and not a.is_in_logistic_range(case[2]) and not b.is_in_logistic_range(case[2]))
        end
        local e,f=q.edge[1].logistic_cell,q.edge[2].logistic_cell
        local a,b=q.outside[1].logistic_cell,q.outside[2].logistic_cell
        check("touch links",e.is_neighbour_with(f) and e.logistic_network==f.logistic_network)
        check("outside splits",not a.is_neighbour_with(b) and a.logistic_network~=b.logistic_network)
    elseif age == 6 then
        check("outpost input",math.abs(q.rows[7].get_electric_input_flow_limit()*60-16e6)<1)
    elseif not q.joined and age>=300 and (not q.district.ghost.valid and not q.campus.ghost.valid or age==1700) then
        check("both independent districts build along the seam",not q.district.ghost.valid and not q.campus.ghost.valid)
        check("supply cannot cross separate districts",q.cross_request.get_item_count("iron-plate")==0)
        for i=1,2 do q.district[i]=assert(owner.switch(q.district[i],modes.item)) end
        q.joined=true
    elseif age>20 and ((q.joined and q.cross_request.get_item_count("iron-plate")>=5 and
        not q.build_ghost.valid and q.requester.get_item_count("iron-plate")>=10 and q.switched_busy) or age==3500) then
        check("freight rejoins",q.district[1].logistic_cell.is_neighbour_with(q.district[2].logistic_cell))
        check("delivery after merging",q.cross_request.get_item_count("iron-plate")>=5)
        check("dispatch delivers at 100",q.requester.get_item_count("iron-plate")>=10)
        check("dispatch leaves outside construction ghost",q.dispatch_ghost.valid)
        check("robot built Outpost from common item",not q.build_ghost.valid and q.surface.find_entity(modes.list[7].name,{1200,0})~=nil)
        check("all 24 pads occupied during live switch; peak "..q.peak,q.switched_busy)
        return {complete=true,checks=checks}
    end
    return {complete=false}
end})
