"""Render the NeXus density layer and film a private comparison with the installed effect."""
import argparse
import json
from pathlib import Path
import shutil
import hashlib

import numpy as np
from PIL import Image,ImageDraw,ImageFont,_webp

from ground_benchmark import run, stage
from night_range import HERE, NAME, RANGE_HOME

CELL=448
SPAN=32
SIDE=592
KEY="fractured-helios"


def sprite(points):
    if len(points)==0:return Image.new("RGBA",(CELL,CELL))
    x,y,z,r,shade=points.astype(np.float32).T
    scale=CELL/SPAN
    fy=np.fft.fftfreq(CELL)[:,None]
    fx=np.fft.rfftfreq(CELL)[None,:]
    frequency=-2*np.pi**2*(fx**2+fy**2)
    def cloud(px,py,weight,sigma):
        px=(px*scale+CELL/2).clip(0,CELL-1.001)
        py=(py*scale+CELL/2).clip(0,CELL-1.001)
        ix,iy=px.astype(int),py.astype(int)
        dx,dy=px-ix,py-iy
        flat=iy*CELL+ix
        field=np.zeros(CELL*CELL)
        for offset,factor in ((0,(1-dx)*(1-dy)),(1,dx*(1-dy)),(CELL,(1-dx)*dy),(CELL+1,dx*dy)):
            field+=np.bincount(flat+offset,weights=weight*factor,minlength=CELL*CELL)
        return np.maximum(0,np.fft.irfft2(np.fft.rfft2(field.reshape(CELL,CELL))*np.exp(frequency*sigma*sigma),s=(CELL,CELL)))
    mass=(r*scale)**2*shade
    sh=1-np.exp(-.028*cloud(x+.55*z,y+.39*z,mass,8))
    shadow=sh*.55
    premult=shadow[:,:,None]*np.array([37,28,23])
    alpha=shadow.copy()
    # Back-to-front density slices retain the rolling lit rim and the shadowed foot of each sheet.
    for low,high in zip((0,.5,1.0,1.5,2.,2.5,3.),(.5,1.,1.5,2.,2.5,3.,10.)):
        use=(z>=low)&(z<high)
        if not use.any():continue
        depth=cloud(x[use],y[use]-.73*z[use],mass[use],1.7+.11*low)
        broad=np.fft.irfft2(np.fft.rfft2(depth)*np.exp(frequency*4**2),s=(CELL,CELL))
        slope=np.roll(broad,(-3,-4),(0,1))-np.roll(broad,(3,4),(0,1))
        sun=np.clip(.29+.15*low+.39*np.tanh(slope*.20)+.13*(1-np.exp(-depth*.25)),0,1)
        rgb=np.array([93,69,53])+sun[:,:,None]*np.array([119,102,83])
        a=1-np.exp(-depth*.123)
        premult=rgb*a[:,:,None]+premult*(1-a[:,:,None])
        alpha=a+alpha*(1-a)
    result=np.dstack((premult/np.maximum(alpha[:,:,None],1e-7),255*alpha))
    result[alpha<.003]=0
    return Image.fromarray(np.uint8(np.clip(result+.5,0,255)))


def render(root):
    cache=root/"native"
    receipt=json.loads((cache/"complete.json").read_text())
    assert receipt["particles"]==65536 and len(receipt["poses"])==81
    atlas=Image.new("RGBA",(CELL*9,CELL*9))
    metrics=[]
    for i,row in enumerate(receipt["poses"]):
        tick=row["tick"]
        im=sprite(np.load(cache/f"{tick:03}.npy"))
        alpha=np.asarray(im)[:,:,3]
        assert not np.any(np.r_[alpha[0],alpha[-1],alpha[:,0],alpha[:,-1]]>8)
        metrics.append(int((alpha>35).sum()))
        atlas.paste(im,((i%9)*CELL,(i//9)*CELL))
        if tick in (24,54,88,120):im.save(root/f"dust-{tick}.png")
    assert metrics[0]==metrics[-1]==0 and max(metrics)>2500
    atlas.save(root/"soil.png",compress_level=7)
    print("Dust layer rendered,",max(metrics),"visible pixels at peak",flush=True)


DATA="""
data:extend({{type="animation",name="range-rupture-soil-preview",filename="__esir-plasma-range__/soil.png",
    width=448,height=448,line_length=9,frame_count=81,animation_speed=1,scale=32*32/448}})
"""
HOOK="""
local preview_first,preview_hit,preview_done
local shot_record={}
local function compare_dust(tick)
    local p=game.get_player(1)
    if preview_done or not p or not p.connected then return end
    local s=surface()
    if not preview_first then
        preview_first=tick
        s.daytime=0;s.freeze_daytime=true;s.wind_speed=0
        ground.floor(s,1,origin(4),samples)
        storage.cinematic=false
        storage.shockwave=first_take=="shockwave"
        if storage.shockwave then
            storage.shockwave_report={stages={contact=0,front=0,fallout=0},roles={grit=0,dust=0,chip=0}}
        end
    end
    local lane=storage.lanes[4]
    if tick==preview_first+60 then assert(fire(4,tick)) end
    if not preview_hit and lane.impact then preview_hit=lane.impact end
    local age=preview_hit and tick-preview_hit
    if storage.cinematic and (age==18 or age==54 or age==112) then
        assert(storage.preview_dust.valid and math.abs(storage.preview_dust.animation_frame-age*.5)<1,
            "dust animation lost its impact phase")
    end
    if (not preview_hit and tick>=preview_first+90)
        or (age and age>=0 and age<=192 and age%2==0) then
        local take=storage.cinematic and "cinematic" or first_take
        game.take_screenshot{player=p,surface=s,position=origin(4),zoom=.60,resolution={592,592},
            anti_alias=true,show_gui=false,hide_health_bars=true,hide_clouds=true,hide_fog=true,
            show_entity_info=false,force_render=true,path="eruption/"..take.."/"..tick..".png"}
        game.set_wait_for_screenshots_to_finish()
    end
    if age==499 then
        local n=lane.last_ground.births
        assert(n==(storage.cinematic and 768 or (storage.shockwave and 1152 or 96)))
        for j=1,4 do assert(lane.hits[j]==1) end
        local take=storage.cinematic and "cinematic" or first_take
        shot_record[take]={impact=preview_hit,births=n,hits=lane.hits}
        if storage.shockwave then
            local r=storage.shockwave_report
            assert(r.stages.contact==288 and r.stages.front==648 and r.stages.fallout==216)
            assert(r.roles.grit==720 and r.roles.dust==228 and r.roles.chip==204)
            shot_record[take].particles=r
        end
        if storage.cinematic then
            helpers.write_file("eruption/done.json",helpers.table_to_json({takes=shot_record,
                engine=script.active_mods.base,pack=script.active_mods["helios-plasma-effects"],darkness=s.darkness}),false)
            preview_done=true
        else
            restore(4)
            storage.cinematic=true
            storage.shockwave=false
            lane.shots=0;lane.impact=nil
            preview_first=tick;preview_hit=nil
        end
    end
end
"""


def capture(root,take,shockwave=False):
    work=root/take
    work.mkdir(exist_ok=False)
    args=stage(work,RANGE_HOME/"pre-shockwave-mods-v012","")
    mod=work/"mods"/(NAME+"_0.1.0")
    shutil.copyfile(root/"soil.png",mod/"soil.png")
    with (mod/"data.lua").open("a") as f:f.write(DATA)
    control=mod/"control.lua"
    txt=control.read_text("utf8")
    marker="script.on_event(defines.events.on_tick,function(event)"
    check='    if script.test_arg=="range-acceptance" then check_range(tick) end'
    impact="        storage.ground_active=(storage.ground_active or 0)+1"
    assert all(txt.count(m)==1 for m in (marker,check,impact))
    first_take="shockwave" if shockwave else "current"
    txt=txt.replace(marker,f'local first_take="{first_take}"\n'+HOOK+"\n"+marker).replace(check,"    compare_dust(tick)\n"+check)
    txt=txt.replace(impact,impact+"""
        if storage.cinematic then
            storage.preview_dust=rendering.draw_animation{animation="range-rupture-soil-preview",surface=surface(),
                animation_frame=0,animation_speed=.5,
                target=lane.ground.center,render_layer="air-object",time_to_live=162}
        end""")
    control.write_text(txt,encoding="utf8")
    motion=mod/"ground_motion.lua"
    txt=motion.read_text("utf8")
    mark="            local count=math.floor(i*total/#timing)"
    birth="        local ground=material("
    assert txt.count(mark)==txt.count(birth)==1
    txt=txt.replace(mark,"            if storage.cinematic then total=total*8 end\n"+mark)
    txt=txt.replace(birth,"""        if storage.cinematic then
            local reach=(rng()-.27)*6.5
            local fork=(rng()-.5)*math.max(0,reach)*.85
            px=px+vx*reach-vy*fork
            py=py+vy*reach+vx*fork
        end
"""+birth)
    if shockwave:
        shutil.copyfile(HERE/"shockwave_preview.lua",mod/"shockwave_preview.lua")
        mark="    local timing=beats[state.key]"
        assert txt.count(mark)==1
        txt='local shockwave=require("shockwave_preview")\n'+txt.replace(mark,"""    if storage.shockwave and state.key=="fractured-helios" then
        shockwave.emit(surface,state,age,spec.anchors)
        return true
    end
"""+mark)
    motion.write_text(txt,encoding="utf8")
    run(args+["--load-scenario",NAME+"/night-range","--window-size","1000x720"],work/"factorio.log",
        work/"write/script-output/eruption/done.json")


def export(root,take,out):
    src=root/take/"write/script-output/eruption"
    record=json.loads((src/"done.json").read_text())
    assert record["darkness"]<.01
    takes=record["takes"]
    shockwave="shockwave" in takes
    left="shockwave" if shockwave else "current"
    hero="shockwave" if shockwave else "cinematic"
    labels={"current":("Current","96 ground particles"),
            "cinematic":("C · Cinematic eruption","768 ground particles + NeXus soil plumes"),
            "shockwave":("B · Ground shockwave","1,152 native ground particles")}
    poses={}
    for name,data in takes.items():
        poses[name]={int(p.stem)-data["impact"]:p for p in (src/name).glob("*.png")}
    ticks=sorted(set(poses[left])&set(poses["cinematic"]))
    ticks=[t for t in ticks if t>=0]
    # The pre-impact frame is keyed separately because turret aim can start on either tick parity.
    pre={name:max((t for t in frames if t<0),default=None) for name,frames in poses.items()}
    # The impact event can arrive after the tick's recorder. Use the first shared post-impact frame.
    assert all(x is not None for x in pre.values()) and ticks in (list(range(0,193,2)),list(range(2,193,2)))
    if out is None:
        pilot="shockwave-pilot" if shockwave else "cinematic-pilot"
        out=HERE.parents[2]/"output/plasma-projectiles"/pilot
    out.mkdir(parents=True,exist_ok=True)
    font=ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf",21)
    small=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",15)
    receipt={}
    for comparison in (False,True):
        side=488 if comparison else SIDE
        names=(left,"cinematic") if comparison else (hero,)
        width=(side+4)*len(names)-4
        head=52 if comparison else 40
        frames=[]
        for t in [None,*ticks]:
            page=Image.new("RGB",(width,side+head),"#191b1e")
            d=ImageDraw.Draw(page)
            for i,name in enumerate(names):
                x=i*(side+4)
                with Image.open(poses[name][pre[name] if t is None else t]) as raw:
                    im=raw.convert("RGB")
                    assert im.size==(SIDE,SIDE)
                    if side!=SIDE:im=im.resize((side,side),Image.Resampling.LANCZOS)
                    page.paste(im,(x,head))
                label,detail=labels[name]
                title=label if comparison else "Threefold Rupture · Option "+("B" if shockwave else "C")
                d.text((x+10,5),title,font=font,fill="#f4eee2")
                if comparison:
                    d.text((x+11,30),detail,font=small,fill="#c5c5bd")
            d.text((width-9,9),"½ speed",font=small,fill="#d3c9ba",anchor="ra")
            frames.append(page)
        times=[0]+[350+round(t*1000/30) for t in ticks]
        duration=times[-1]+460
        if shockwave:
            dst=out/("threefold-b-vs-c.webp" if comparison else "threefold-shockwave-b.webp")
        else:
            dst=out/("threefold-current-vs-c.webp" if comparison else "threefold-eruption-c.webp")
        for quality in (94,91,88,85,80,76,70,62):
            writer=_webp.WebPAnimEncoder(frames[0].size,0xff191b1e,1,False,0,0,False,False)
            for ts,im in zip(times,frames,strict=True):
                writer.add(im.convert("RGBA").getim(),ts,False,quality,100,3)
            writer.add(None,duration,False,quality,100,0)
            dst.write_bytes(writer.assemble(b"",b"",b""))
            if dst.stat().st_size<10_000_000:break
        else:raise ValueError("WebP exceeds the preview budget")
        want={times[ticks.index(t)+1]:frames[ticks.index(t)+1] for t in (20,52,88,136,190)}
        checked=[]
        with Image.open(dst) as im:
            assert im.is_animated and im.info["loop"]==1 and im.n_frames>80
            elapsed=0
            for n in range(im.n_frames):
                im.seek(n);im.load()
                end=elapsed+im.info["duration"]
                for ts,frame in want.items():
                    if elapsed<=ts<end:
                        err=np.abs(np.asarray(im.convert("RGB"),dtype=np.int16)-np.asarray(frame,dtype=np.int16))
                        checked.append(round(float(err.mean()),3))
                elapsed=end
            assert elapsed==duration and len(checked)==5 and max(checked)<8
            count=im.n_frames
        receipt[dst.name]=dict(bytes=dst.stat().st_size,frames=count,duration_ms=duration,
            decoded_rgb_errors=checked,sha256=hashlib.sha256(dst.read_bytes()).hexdigest())
        if comparison:frames[ticks.index(56)+1].save(out/"comparison.png")
    result=dict(engine=record["engine"],pack=record["pack"],ground=record["takes"],
                native_cloud_particles=json.loads((root/"native/complete.json").read_text())["particles"],
                dust_atlas_bytes=(root/"soil.png").stat().st_size,films=receipt)
    if shockwave:
        result["artwork"]={"shockwave":{"extra_sprite_bytes":0},"cinematic":{"extra_sprite_bytes":result["dust_atlas_bytes"]}}
    (out/"preview.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("action",choices=("render","capture","export"))
    parser.add_argument("--take",default="take-1")
    parser.add_argument("--shockwave",action="store_true",help="Film native ground shockwave B alongside C.")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    if args.action=="render":render(args.root)
    elif args.action=="capture":capture(args.root,args.take,args.shockwave)
    else:export(args.root,args.take,args.out)
