-- Private final-data presentation override. Gameplay, icons and units stay intact.
-- The caller supplies hash-bound crop settings and the complete five-organ list.
assert(#organs==5)
for _,asset in ipairs(organs) do
    local prototype=assert(data.raw["simple-entity-with-force"]["ei-mantle-bloom-"..asset.name])
    local existing=assert(prototype.animations[1].layers[1])
    assert(existing.frame_count==32 and existing.line_length==8 and existing.animation_speed==.12)
    assert(#prototype.animations[1].layers==(asset.passes.glow and 3 or 2), "Draft changed organ glow coverage")
    local body={filename=asset.passes.body,width=asset.frame_width,height=asset.frame_height,
        scale=asset.scale,shift=asset.shift,frame_count=32,line_length=8,animation_speed=existing.animation_speed}
    local shadow=table.deepcopy(body)
    shadow.filename=asset.passes.shadow;shadow.draw_as_shadow=true
    local layers={body,shadow}
    if asset.passes.glow then
        local glow=table.deepcopy(body)
        glow.filename=asset.passes.glow;glow.draw_as_glow=true;glow.blend_mode="additive"
        layers[#layers+1]=glow
    end
    prototype.picture=nil;prototype.pictures=nil
    prototype.animations={{layers=layers}}
    prototype.random_variation_on_create=false
end
log("ESIR_BLOOM_DRAFT "..candidate_sha256.." organs=5 frames=32")
