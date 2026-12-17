-- Exercise complete and partial layer catalogues without changing scene assets.
-- The graphical fixture separately loads the actual reviewed atlases in engine.
return function(check)
    local registrar=require("__exotic-space-industries-remembrance__/prototypes/mantle-bloom-ground")
    local bodies=data.raw["simple-entity-with-force"]
    local helpers=data.raw["simple-entity-with-owner"]
    local original,contact=bodies["ei-mantle-bloom-cocoon"],helpers["ei-mantle-bloom-contact"]
    local assets={encasement={ground={width=64,height=64,columns=4,count=16,
        scale=0.5,shift={0.25,-0.5},body="ground.png",shadow="ground-shadow.png"},upper={}}}
    for _,size in ipairs{2,3,5,9} do
        local band={width=64,height=64,columns=8,scale=0.5,shift={0.25,-0.5},cycle=32,stages={}}
        for stage=1,4 do band.stages[stage]={body=size.."-"..stage..".png",shadow=size.."-"..stage.."-shadow.png"} end
        assets.encasement.upper[size]=band
    end
    local function reset()
        bodies[original.name]=table.deepcopy(original)
        helpers[contact.name]=table.deepcopy(contact)
    end
    reset();registrar.apply(assets,"fixture/")
    local full=bodies[original.name]
    check("ground-complete-native-variation-count",#full.animations==20 and #full.lower_pictures==20
        and #helpers[contact.name].pictures==5 and not full.pictures and not full.picture)
    check("ground-preserves-gameplay-properties",full.max_health==original.max_health
        and full.collision_box[1][1]==original.collision_box[1][1]
        and full.collision_box[2][2]==original.collision_box[2][2]
        and full.selection_box[1][1]==original.selection_box[1][1]
        and full.selection_box[2][2]==original.selection_box[2][2])
    for index=1,20 do
        local upper=full.animations[index].layers
        check("ground-upper-full-cycle-"..index,upper[1].frame_count==32 and upper[2].draw_as_shadow
            and upper[1].animation_speed==0.1 and upper[1].line_length==8)
    end
    for stage=1,4 do
        for _,field in ipairs{"animations","lower_pictures"} do
            local small,large=full[field][stage].layers,full[field][stage+4].layers
            for pass=1,2 do
                check("ground-one-tile-registration-"..field.."-"..stage.."-"..pass,
                    small[pass].filename==large[pass].filename and small[pass].x==large[pass].x and small[pass].y==large[pass].y
                    and small[pass].scale==large[pass].scale/2 and small[pass].shift[1]==large[pass].shift[1]/2
                    and small[pass].shift[2]==large[pass].shift[2]/2)
            end
        end
    end
    for band=1,5 do
        local expected=full.lower_pictures[(band-1)*4+1].layers[1]
        local actual=helpers[contact.name].pictures[band].layers[1]
        check("ground-contact-first-stage-"..band,actual.filename==expected.filename and actual.x==expected.x
            and actual.y==expected.y and actual.scale==expected.scale and actual.shift[1]==expected.shift[1])
    end
    local partial=table.deepcopy(assets);partial.encasement.upper={[3]=partial.encasement.upper[3]}
    reset();registrar.apply(partial,"fixture/",true)
    local pilot=bodies[original.name]
    for index=1,20 do
        check("ground-partial-pilot-"..index,index>=9 and index<=12 and pilot.animations[index].layers~=nil
            or (index<9 or index>12) and pilot.animations[index].filename=="__core__/graphics/empty.png")
    end
    check("ground-shipping-rejects-missing-bands",not pcall(registrar.apply,partial,"fixture/"))
    partial.encasement.upper[3].cycle=1;partial.encasement.upper[3].columns=4
    reset();registrar.apply(partial,"fixture/",true)
    for stage=1,4 do
        local leaf=bodies[original.name].animations[stage+8].layers[1]
        check("ground-static-shared-atlas-offset-"..stage,leaf.x==(stage-1)*64 and leaf.frame_count==1)
    end
    partial.encasement.upper[3].cycle=nil
    check("ground-pilot-rejects-missing-cycle",not pcall(registrar.apply,partial,"fixture/",true))
    bodies[original.name]=original;helpers[contact.name]=contact
end
