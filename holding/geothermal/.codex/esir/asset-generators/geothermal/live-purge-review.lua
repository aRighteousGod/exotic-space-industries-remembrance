-- Private inspection helper. Storage owns one turret/target and the live view.
-- The sole tick handler replenishes the fixture and observes real native damage;
-- it does not choose impact animations or create cosmetic explosions itself.
local config=require("purge-live-config")

---@class PurgeLiveReview
---@field surface LuaSurface
---@field turret LuaEntity
---@field target LuaEntity
---@field firing boolean
---@field damage number
---@field started uint

script.on_event(defines.events.on_tick,function(event)
    local player=game.players[1]
    if not player then return end
    ---@type PurgeLiveReview
    local s=storage.purge_live_review
    if not s then
        local surface=game.create_surface("purge-foam-inspection",{width=96,height=96,
            autoplace_settings={entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        local tiles={}
        for x=-40,40 do for y=-40,40 do tiles[#tiles+1]={name="grass-1",position={x,y}} end end
        surface.set_tiles(tiles)
        surface.daytime=0;surface.freeze_daytime=true
        local turret=assert(surface.create_entity{name="ei-geothermal-purge-turret",
            position={0,.5},direction=defines.direction.northeast,force=player.force})
        local target=assert(surface.create_entity{name="ei-mantle-bloom-root",force="enemy",
            position={turret.position.x+6.4,turret.position.y-6.4},snap_to_grid=false})
        turret.insert_fluid{name="ei-geothermal-sterilant",amount=100}
        storage.purge_live_review={surface=surface,turret=turret,target=target,
            firing=true,damage=0,started=event.tick}
        s=storage.purge_live_review
        player.set_controller{type=defines.controllers.god}
        player.teleport({3.2,-2.7},surface)
        player.zoom=1.6
        player.force.chart(surface,{{-32,-32},{32,32}})
        player.game_view_settings.show_entity_info=false
        local panel=player.gui.top.add{type="frame",name="purge_live_panel",direction="horizontal"}
        panel.add{type="label",caption="Purge foam: all 3 variations | Firing"}
        panel.add{type="button",name="purge_live_toggle",caption="Fire / Stop"}
        game.speed=1;game.tick_paused=false
        log("ESIR_PURGE_LIVE_READY all three impact variations enabled")
    end
    if not (s.turret.valid and s.target.valid) then return end
    s.damage=s.damage+math.max(0,s.target.max_health-s.target.health)
    s.target.health=s.target.max_health
    if s.firing then s.turret.insert_fluid{name="ei-geothermal-sterilant",amount=100} end
    if event.tick%60==0 then
        local audit=prototypes.mod_data["purge-live-audit"].data
        helpers.write_file("purge-live-status.json",helpers.table_to_json{
            run_id=config.run_id,tick=event.tick,started=s.started,
            firing=s.firing,damage=s.damage,variants=audit.variants,
            sustained_variants=audit.sustained_variants,oriented=audit.oriented,
            sustained_probability=audit.sustained_probability,sustained_opacity=audit.sustained_opacity,
            spine_shift=audit.spine_shift,spine_scale=audit.spine_scale,
            turret_valid=s.turret.valid,target_valid=s.target.valid,
            surface=s.surface.name},false)
    end
end)

script.on_event(defines.events.on_gui_click,function(event)
    if not event.element.valid or event.element.name~="purge_live_toggle" then return end
    local s=storage.purge_live_review
    if not s or not s.turret.valid then return end
    s.firing=not s.firing;s.turret.active=s.firing
    if not s.firing then s.turret.clear_fluid_inside() end
    event.element.parent.children[1].caption="Purge foam: all 3 variations | "..(s.firing and "Firing" or "Stopped")
end)
