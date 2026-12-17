-- Appended only to the managed private main-mod copy for native artwork review.
local arrival_review_owner=require("lib/arrival-effects")
local arrival_review_assets=require("lib/arrival-effects-manifest")
remote.add_interface("esir-arrival-review",{
    clear=function()
        local root=storage.ei and storage.ei.arrival_effects
        if root then for index in pairs(root.active) do arrival_review_owner.cancel(index) end end
        for _,actor in pairs(storage.arrival_review_actors or {}) do
            if actor.character.valid then actor.character.destroy() end
        end
        storage.arrival_review_actors={}
    end,
    start=function(surface,quantity,tick,spacing)
        arrival_review_owner.repair(tick)
        local root=storage.ei.arrival_effects
        local saved_rng=root.rng
        local rows={}
        for i=1,quantity do
            local variant=(i-1)%3+1
            local position=quantity==3 and {x=(i-2)*(spacing or 12),y=0}
                or {x=((i-1)%4-1.5)*3,y=(math.floor((i-1)/4)-1.5)*3}
            local character=assert(surface.create_entity{name="character",position=position,force="player"})
            local actor={index=40000+i,valid=true,character=character,surface=surface,position=character.position}
            storage.arrival_review_actors[actor.index]=actor
            local selected_seed
            for trial=1,1000 do
                local seed=1000+trial*9173
                if game.create_random_generator(seed)(1,3)==variant then selected_seed=seed;break end
            end
            assert(selected_seed,"Cannot select fixture branch")
            root.rng=game.create_random_generator(selected_seed)
            assert(arrival_review_owner.start(actor,tick))
            assert(root.active[actor.index].variant==variant)
            rows[#rows+1]={index=actor.index,variant=variant,position=actor.position,started=tick}
        end
        root.rng=saved_rng
        return rows
    end,
    -- Staged art can be checked while the real character walks away from its
    -- original position. Inspect every native target on the same tick.
    walkout=function(command)
        local rows={}
        for index,actor in pairs(storage.arrival_review_actors) do
            local character=actor.character
            assert(character.valid,"Walk-away actor lost its native character")
            if command~="measure" then
                character.walking_state={walking=command=="start",direction=defines.direction.east}
            end
            local record=assert(storage.ei.arrival_effects.active[index])
            local p=character.position
            local fixed=0
            local function inspect(handle)
                if handle and handle.valid then
                    local target=handle.target
                    assert(target.type=="position" and target.position.x==record.position.x
                        and target.position.y==record.position.y,"Arrival followed its moving character")
                    fixed=fixed+1
                end
            end
            for _,handle in pairs(record.handles) do inspect(handle) end
            inspect(record.light)
            rows[#rows+1]={index=index,position=p,origin=record.position,fixed_handles=fixed,
                displacement=((p.x-record.position.x)^2+(p.y-record.position.y)^2)^.5}
        end
        return rows
    end,
    -- Inspect the live animation objects on either side of each actual packed
    -- temporal split. The independent pixel clock qualifies the displayed tick.
    segment_checks=function(tick)
        local root=storage.ei.arrival_effects
        local results={}
        for index,record in pairs(root.active) do
            local elapsed=tick-record.started
            local layers=arrival_review_assets.variants[record.variant].layers
            for _,following in ipairs(layers) do
                if following.name:match("%-01$") and math.abs(elapsed-following.offset)<=1 then
                    local previous_name=following.name:gsub("01$","00")
                    local earlier=record.handles[previous_name]
                    local later=record.handles[following.name]
                    local before=elapsed<following.offset
                    assert((earlier and earlier.valid or false)==before,"Old arrival segment on wrong tick")
                    assert((later and later.valid or false)==not before,"New arrival segment on wrong tick")
                    local expected=following
                    if before then
                        for _,layer in ipairs(layers) do if layer.name==previous_name then expected=layer;break end end
                    end
                    local handle=before and earlier or later
                    local displayed=(tick+1+handle.animation_offset)%expected.frames
                    assert(handle.animation==expected.prototype and handle.animation_speed==1
                        and displayed==elapsed-expected.offset,"Wrong native segment identity or phase")
                    results[#results+1]={index=index,variant=record.variant,layer=following.name,
                        split=following.offset,elapsed=elapsed,prototype=handle.animation,cell=displayed}
                end
            end
        end
        return results
    end,
    snapshot=function(tick)
        local root=storage.ei.arrival_effects
        local records={};local handles=0
        for index,record in pairs(root and root.active or {}) do
            local r={index=index,variant=record.variant,started=record.started,elapsed=tick-record.started,handles={}}
            for name,handle in pairs(record.handles) do
                if handle.valid then
                    handles=handles+1;r.handles[name]={offset=handle.animation_offset,speed=handle.animation_speed}
                end
            end
            if record.light and record.light.valid then handles=handles+1 end
            records[#records+1]=r
        end
        return {records=records,handles=handles,due=arrival_review_owner.has_due(tick)}
    end,
})
