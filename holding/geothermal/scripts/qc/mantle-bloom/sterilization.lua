-- Native land API plus isolated deadline-owner probes; synthetic time advances
-- below exercise only sterile cleanup, never colony simulation or combat clocks.
local bloom=require("scripts/control/mantle-bloom")
local config=require("lib/geothermal-config")
local scheduler=require("lib/runtime-scheduler")
local terrain=require("scripts/control/terrain-evolution")
local vat=require("scripts/control/auric-inoculation-vat")

return function(surface,tick,check)
    local s=bloom.state()
    local saved_ledger,saved_queue=s.sterilized,s.sterile_queue
    local saved_pending,saved_pending_queue=s.pending_ground,s.pending_ground_queue
    local saved_owners=bloom.qc.get_owners()
    s.sterilized={};s.sterile_queue=scheduler.ensure_deadline_queue()
    s.pending_ground={};s.pending_ground_queue=scheduler.ensure_deadline_queue()
    surface.request_to_generate_chunks({-1024,-1024},1);surface.force_generate_chunk_requests()
    local tiles={}
    for x=-1032,-1016 do for y=-1032,-1016 do
        tiles[#tiles+1]={name="refined-concrete",position={x,y}}
    end end
    surface.set_tiles(tiles)
    surface.set_hidden_tile({-1024,-1024},"grass-1")
    surface.set_tiles{{name="water",position={-1023,-1024}}}
    local protected={x=-1025,y=-1024}
    bloom.configure{protected_site=function(_,p) return p.x==protected.x and p.y==protected.y end}
    local p={x=-1023.5,y=-1023.5}
    local function key(x,y) return surface.index..":"..x..":"..y end
    local count=bloom.sterilize_area(surface,p,tick)
    check("ground-empty-footprint-admitted",count>20,count)
    check("ground-water-excluded",not s.sterilized[key(-1023,-1024)])
    check("ground-protected-site-excluded",not s.sterilized[key(protected.x,protected.y)])
    check("ground-partial-corner-covered",s.sterilized[key(-1021,-1022)]==tick+config.sterile_ticks)
    check("ground-exact-tangency-excluded",not s.sterilized[key(-1020,-1024)])
    check("ground-outside-excluded",not s.sterilized[key(-1020,-1020)])
    local tile=surface.get_tile(-1024,-1024)
    check("ground-foundation-hidden-tile-unchanged",tile.name=="refined-concrete" and tile.hidden_tile=="grass-1")
    local center=key(-1024,-1024)
    local first=s.sterile_queue.nodes[s.sterile_queue.indices[center]]
    local first_tick=first.due
    bloom.on_ground_impact{surface_index=surface.index,target_position=p,tick=tick+59}
    check("ground-no-target-entity-needed",s.sterilized[center]==tick+59+config.sterile_ticks)
    check("ground-refresh-does-not-rewrite-heap",s.sterile_queue.nodes[s.sterile_queue.indices[center]].due==first_tick)
    bloom.sterilize_area(surface,p,tick+59)
    check("ground-overlap-no-duration-stacking",s.sterilized[center]==tick+59+config.sterile_ticks and #s.sterile_queue.nodes==count)
    -- Drain bounded visits at the old deadline; every renewed tile must survive.
    for _=1,math.ceil(count/config.growth_budget) do bloom.qc.sterile_step(s,tick+config.sterile_ticks) end
    check("ground-old-deadline-requeues-renewal",s.sterilized[center]==tick+59+config.sterile_ticks
        and s.sterile_queue.nodes[s.sterile_queue.indices[center]].due==s.sterilized[center])
    local expiry=s.sterilized[center]
    bloom.configure{}
    check("ground-blocks-until-last-tick",not bloom.qc.allowed_ground(surface,{x=-1024,y=-1024},expiry-1))
    check("ground-expires-before-cleanup",bloom.qc.allowed_ground(surface,{x=-1024,y=-1024},expiry))
    bloom.qc.sterile_step(s,expiry)
    check("ground-cleanup-budget-bounded",table_size(s.sterilized)==count-math.min(count,config.growth_budget))
    for _=1,math.ceil(count/config.growth_budget) do bloom.qc.sterile_step(s,expiry) end
    check("ground-expiry-retires-ledger-and-heap",next(s.sterilized)==nil and #s.sterile_queue.nodes==0)
    local distant={x=30000.25,y=-30000.75}
    check("ground-ungenerated-fixture",not surface.is_chunk_generated({937,-938}))
    check("ground-ungenerated-is-skipped",bloom.sterilize_area(surface,distant,tick)==0
        and not surface.is_chunk_generated({937,-938}))
    local queries=0;local classified={}
    local function chunk(p) return math.floor(p.x/32)..":"..math.floor(p.y/32) end
    local protected_later=false
    bloom.configure{
        protected_site_status=function(_,pos)
            if protected_later and pos.x==-1024 and pos.y==-1024 then return true end
            if classified[chunk(pos)] then return false end
            return nil
        end,
        protected_site=function(_,pos) queries=queries+1;classified[chunk(pos)]=true;return false end,
    }
    local pending_count=bloom.sterilize_area(surface,p,tick)
    bloom.sterilize_area(surface,p,tick+20)
    check("ground-impact-never-classifies-cold-protection",queries==0 and next(s.sterilized)==nil)
    check("ground-pending-refresh-coalesced",table_size(s.pending_ground)==pending_count
        and #s.pending_ground_queue.nodes==pending_count and s.pending_ground[center].expiry==tick+20+config.sterile_ticks)
    check("ground-pending-blocks-regrowth",not bloom.qc.allowed_ground(surface,{x=-1024,y=-1024},tick+21))
    protected_later=true
    for _=1,pending_count do
        local before=queries;local remaining=table_size(s.pending_ground)
        bloom.qc.pending_ground_step(s,tick+21)
        check("ground-pending-query-and-visit-budget-".._,queries-before<=1
            and remaining-table_size(s.pending_ground)<=config.growth_budget)
        if next(s.pending_ground)==nil then break end
    end
    check("ground-late-protected-site-drops-pending",not s.sterilized[center] and not s.pending_ground[center])
    check("ground-classification-preserves-impact-expiry",s.sterilized[key(-1022,-1024)]==tick+20+config.sterile_ticks)
    classified={};protected_later=false
    bloom.sterilize_area(surface,p,tick+30)
    local before=queries
    for _=1,pending_count do
        bloom.qc.pending_ground_step(s,tick+30+config.sterile_ticks)
        if next(s.pending_ground)==nil then break end
    end
    check("ground-expired-pending-needs-no-query",queries==before and next(s.pending_ground)==nil)
    -- Real protection owner: an uncached generated Gaia chunk must not perform
    -- its legacy anchor search in the impact handler, even with ecology off.
    local gaia=game.planets.gaia.surface or game.planets.gaia.create_surface()
    local gp={x=2048.5,y=2048.5}
    gaia.request_to_generate_chunks(gp,1);gaia.force_generate_chunk_requests()
    local ground={};for x=2044,2052 do for y=2044,2052 do
        ground[#ground+1]={name="refined-concrete",position={x,y}}
    end end
    gaia.set_tiles(ground)
    local root=storage.ei.terrain_evolution;local entry=root.surfaces[gaia.index]
    local old_active=root.config.active;root.config.active=false
    for cx=63,64 do for cy=63,64 do entry.classified[cx..":"..cy]=nil end end
    bloom.configure(saved_owners)
    local before_queries=terrain.qc_ground_queries()
    local admitted=bloom.sterilize_area(gaia,gp,tick)
    check("ground-real-gaia-impact-has-zero-entity-queries",terrain.qc_ground_queries()==before_queries)
    local service_queries=terrain.qc_ground_queries()
    bloom.qc.pending_ground_step(s,tick+1)
    check("ground-real-gaia-disabled-ecology-query-budget",terrain.qc_ground_queries()-service_queries<=1)
    before_queries=terrain.qc_ground_queries()
    local observed=terrain.authored_site_status(gaia,gp)
    check("ground-real-gaia-probe-does-not-classify",terrain.qc_ground_queries()==before_queries,
        {protected=observed,admitted=admitted})
    terrain.protect_preset({structure={},tiles={}},gaia,gp)
    before_queries=terrain.qc_ground_queries()
    check("ground-real-preset-protection-is-indexed",terrain.authored_site_status(gaia,gp)==true
        and terrain.qc_ground_queries()==before_queries)
    -- Seed one claim owned by a real native vat; basin discovery is covered by
    -- the vat suite. This exercises the production claim/protection boundary.
    local native_vat=assert(surface.create_entity{name="ei-auric-inoculation-vat",
        position={-1016,-1016},force="player"})
    local claims=storage.ei.auric_inoculation_vat.claims_by_tile
    local claim_key=key(-1018,-1024);local original_claim=claims[claim_key]
    claims[claim_key]=native_vat.unit_number
    before_queries=terrain.qc_ground_queries()
    bloom.sterilize_area(surface,{x=-1017.5,y=-1023.5},tick)
    check("ground-real-vat-claim-is-excluded",vat.is_terrain_claimed(surface.index,-1018,-1024)
        and not s.sterilized[claim_key] and not s.pending_ground[claim_key]
        and terrain.qc_ground_queries()==before_queries)
    claims[claim_key]=original_claim;native_vat.destroy()
    root.config.active=old_active
    bloom.configure(saved_owners)
    s.sterilized=saved_ledger;s.sterile_queue=saved_queue
    s.pending_ground=saved_pending;s.pending_ground_queue=saved_pending_queue
end
