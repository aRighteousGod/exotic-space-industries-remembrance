"""Compare the November Arc and Original oxyfluoride with their local studies."""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw

from build_variant_review import biter_sheet
from review import BASE,cell,font,load,original_rows,paint,scale

@lru_cache(maxsize=512)
def arc_frame(folder,role,t):
    return scale(cell(folder/f"arc-{role}.png",128,128,12,t),.625)

def arc_layers(folder,accent_folder,t):
    layers=[(arc_frame(folder,"primary",t%48),0,-5.76,"normal")]
    if t<54: layers.append((arc_frame(accent_folder,"accent",t),0,-5.76,"normal"))
    return layers

@lru_cache(maxsize=1024)
def flame_frame(path,w,h,cols,frame,size,tint,mirror):
    image=cell(path,w,h,cols,frame)
    if mirror: image=image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return scale(Image.fromarray((np.asarray(image)*tint).clip(0,255).astype("uint8")),size)

def flame_layers(rows,version,t):
    fire,smoke=rows
    def sample(row,age,x=None,y=None,size=None,speed=None,tint=None,mirror=False):
        _,path,w,h,cols,frames,s,dx,dy,rate,color,blend=row
        tick=int(age*(rate if speed is None else speed))%frames
        tile=flame_frame(path,w,h,cols,tick,s if size is None else size,color if tint is None else tint,mirror)
        return tile,32*dx if x is None else x,32*dy if y is None else y,blend
    if version==0:
        layers=[sample(fire,t)]
        if t<smoke[0]: layers.append(sample(smoke,t))
    elif version==1:
        # Preserve the roll, lower its center, and keep the underside visible.
        layers=[sample(fire,t,y=-12,size=.30,speed=.68,tint=(1.,.83,.47,.89))]
        if t<52: layers.append(sample(smoke,t,x=-5,y=-8,size=.115,tint=(.94,.77,.58,.27)))
    else:
        # A recurring smaller flame peels upward from the broad flame. Both
        # remain attached for this design study; the smoke is an opening accent.
        layers=[sample(fire,t,y=-14,size=.30,tint=(1.,.85,.49,.88))]
        phase=(t%60)/60
        lift=math.sin(math.pi*phase)**2
        if lift>.01:
            layers.append(sample(fire,t+16,x=3+6*phase,y=-16-13*phase,
                size=.15,speed=.84,tint=(1.,.97,.79,round(.66*lift,2)),mirror=True))
        if t<84: layers.append(sample(smoke,t,x=-5,y=-10,size=.12,tint=(1.,.92,.76,.18)))
    return layers

def composite(dst,layers,x,y):
    for tile,dx,dy,blend in layers:
        if blend=="additive":
            light=Image.new("RGBA",dst.size)
            paint(light,tile,x+dx,y+dy)
            rgba=np.asarray(light,dtype=np.float32)
            base=np.array(dst)
            base[:,:,:3]=np.minimum(255,base[:,:,:3]+rgba[:,:,:3]*rgba[:,:,3:]/255)
            dst=Image.fromarray(base)
        else:
            paint(dst,tile,x+dx,y+dy)
    return dst

def reel(path,title,labels,layers,period):
    width=226
    base=Image.new("RGB",(12+(width+8)*len(labels),327),"#141b20")
    ink=ImageDraw.Draw(base)
    ink.text((12,5),title,font=font(22,True),fill="#f0f1e9")
    for i,label in enumerate(labels):
        ink.text((10+i*(width+8),40),label,font=font(15,True),fill="#cedadd")
    ink.text((10,145),"Sand  /  game scale",font=font(13),fill="#c3cecd")
    ink.text((10,303),"Grass  /  2× detail",font=font(13),fill="#c3cecd")
    host=biter_sheet()
    buffers=[]
    for name,w,h in (("sand",width,78),("grass",width//2,64)):
        ground=load(BASE/f"graphics/terrain/{name}-1.png")
        buffers.append(scale(ground.crop((0,320,w*2,320+h*2)),.5))
    frames=[]
    for tick in range(period):
        canvas=base.copy()
        for row,terrain in enumerate(buffers):
            phase=2*math.pi*tick/period
            x=terrain.width*.5+terrain.width*.18*math.sin(phase)
            y=terrain.height*.64+1.6*math.cos(phase)
            direction=1 if math.cos(phase)>=0 else 3
            gait=(tick//3)%16
            panel=terrain.copy()
            paint(panel,host.crop((gait*116,direction*94,(gait+1)*116,(direction+1)*94)),x,y)
            for col in range(len(labels)):
                shot=composite(panel.copy(),layers(col,tick),x,y)
                if row: shot=shot.resize((width,128),Image.Resampling.BICUBIC)
                canvas.paste(shot,(10+col*(width+8),65 if not row else 172))
        frames.append(canvas)
    delays=[round((i+1)*1000/60)-round(i*1000/60) for i in range(period)]
    for quality in (93,84,73):
        frames[0].save(path,save_all=True,append_images=frames[1:],duration=delays,
                       loop=0,quality=quality,method=4)
        if path.stat().st_size<=10_000_000: break
    with Image.open(path) as check:
        assert check.n_frames==period and path.stat().st_size<=10_000_000
        for i in range(period):
            check.seek(i)
            check.load()
    print(path,path.stat().st_size,flush=True)

def main(root):
    study=root/"november-arc-1024"
    out=study/"review"
    out.mkdir(parents=True,exist_ok=True)
    original=root/"packed"
    new=study/"packed"
    old_field=np.load(root/"native-r1/arc.npy")
    field=np.load(study/"native-r1/arc.npy")
    difference=float(abs(old_field[:len(field),:,:2]-field[:,:32,:2]).max())
    assert difference<.0001
    with Image.open(new/"arc-accent.png") as a,Image.open(original/"arc-accent.png") as b:
        assert np.array_equal(np.asarray(a.getchannel("A")),np.asarray(b.getchannel("A")))
    assert (new/"arc-primary.png").read_bytes()!=(original/"arc-primary.png").read_bytes()
    reel(out/"Arc-November-density.webp","Arc  /  November surface relay",
         ("Selected · 32 particles","Candidate · 1,024 particles"),
         lambda col,t:arc_layers((original,new)[col],original,t),144)
    rows=original_rows()
    oxy=(rows["ei-oxyfluoride-ammo-sticker"],rows["ei-oxyfluoride-ammo-accent-sticker"])
    reel(out/"Oxyfluoride-Original-studies.webp","Oxyfluoride  /  November Original",
         ("Original","A · Low rolling flame","B · Rising tongue"),lambda col,t:flame_layers(oxy,col,t),240)
    (out/"verification.json").write_text(json.dumps({"native_shape":list(field.shape),
        "max_archived_anchor_error":difference,"selected_accent":"../../packed/arc-accent.png",
        "arc_primary_ticks":48,"arc_accent_visible_ticks":[4,5,6],
        "oxyfluoride_source_files":[Path(row[1]).name for row in oxy]},indent=2))
    current=root/"selected-motion/review/index.html"
    template=current if current.exists() else Path(__file__).with_name("november_selection.html")
    (out/"index.html").write_bytes(template.read_bytes())

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    main(parser.parse_args().root.resolve())
