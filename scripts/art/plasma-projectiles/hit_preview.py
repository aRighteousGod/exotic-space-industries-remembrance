"""Film the published sheets over game terrain, with separate color and night views."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance

from batch import HERE,REPO
from hit_motion import FAMILIES
from hit_pack import ROLES
from scar_publish import Atlas
from spectral_motion import IMPACTS, TITLES
from spectral_preview import frames
from stage import font

sys.path.append(str(HERE.parent/"bullet-lingering"))
from review import BASE,biter

L = Image.Resampling.LANCZOS
W,H = 844,438
PANEL=480
FLOOR=57
PPT=13.2
ORIGIN=(232,178)


def stamp(im,sprite,xy):
    im.alpha_composite(sprite,(round(xy[0]-sprite.width/2),round(xy[1]-sprite.height/2)))


def scaled(im,factor):
    return im.resize(tuple(max(1,round(v*factor)) for v in im.size),L)


def terrain(w,h,name,scale,brightness):
    with Image.open(BASE/"graphics/terrain"/(name+".png")) as raw:
        tile=raw.crop((0,320,256,576)).convert("RGBA")
    tile=ImageEnhance.Brightness(scaled(tile,scale)).enhance(brightness)
    out=Image.new("RGBA",(w,h))
    for y in range(0,h,tile.height):
        for x in range(0,w,tile.width):out.paste(tile,(x,y))
    return out


def luminous(bg,sprite,xy):
    # Add only the registered light plane to the simulated nighttime exposure.
    light=Image.new("RGBA",bg.size)
    stamp(light,sprite,xy)
    black=Image.new("RGB",bg.size)
    light=Image.composite(light.convert("RGB"),black,light.getchannel("A"))
    bg.paste(ImageChops.add(bg.convert("RGB"),light).convert("RGBA"))


def preview(root,family):
    folder=root/family
    hit=json.loads((folder/"hit.json").read_text())["layers"]
    layers={role:frames(folder/hit[role]["file"],160,48,8) for role in ROLES}
    source=Path("D:/ESIR/plasma-turret-27t-64px/final")/family
    qa=json.loads((source/"qa.json").read_text())
    blast=Atlas(source,[v["filename"] for v in qa["sheets"]],(1760,1760),PPT/64)
    base=terrain(PANEL,H-FLOOR,"dirt-7",PPT/64,.88)
    day=terrain(W-PANEL,122,"dirt-5",1,.9)
    night=terrain(W-PANEL,122,"sand-1",1,.19)
    chest=Image.open(BASE/"graphics/entity/steel-chest/steel-chest.png").convert("RGBA")
    stamp(night,ImageEnhance.Brightness(chest).enhance(.38),(183,73))
    labels=(("Moving biter",FLOOR+7),("Structure at night",FLOOR+129),("Hit glow map",FLOOR+251))
    header=Image.new("RGBA",(W,H),(19,24,27,255))
    dh=ImageDraw.Draw(header)
    dh.text((14,8),IMPACTS[family],font=font(23),fill="#fff3d9")
    dh.text((16,35),"Area impact and target hits",font=font(13),fill="#bdc7c4")
    dh.text((PANEL+10,19),TITLES[family],font=font(18),fill="#e2e6de")

    @lru_cache(maxsize=420)
    def get(role,t,scale):
        return scaled(layers[role][t],scale)
    def hit_on(image,frame,host,origin,scale,style):
        if 0<=frame<48:
            for role,xy in (("surface",host),("sparks",origin)):
                if style!="map":
                    layer=get(role,frame,scale)
                    stamp(image,ImageEnhance.Brightness(layer).enhance(.22) if style=="night" else layer,xy)
                if style!="day":
                    luminous(image,get(role+"-glow",frame,scale),xy)

    # Every location is in world tiles. The far-right chest is outside 13.5.
    hosts=((-7,-5,"biter"),(10,5,"chest"),(-5,5,"biter"),(6,-5,"chest"),(15,0,"chest"))
    movie=[]
    try:
        for f in range(105):
            idx=f-8
            tick=2*idx
            slide=max(0,min(idx,45))*.039
            field=base.copy()
            contact=[]
            for x,y,kind in hosts:
                world=(ORIGIN[0]+x*PPT,ORIGIN[1]+y*PPT)
                offset=slide*PPT if kind=="biter" else 0
                xy=(world[0],world[1]-offset)
                sprite=scaled(biter((f//2)%16),PPT/32) if kind=="biter" else scaled(chest,PPT/64)
                stamp(field,sprite,xy)
                if x*x+y*y<=13.5**2:
                    contact.append(((xy[0],xy[1]-.23*PPT),(world[0],world[1]-.23*PPT)))
            if 0<=tick<192:stamp(field,blast.get(tick),ORIGIN)
            for xy,origin in contact:hit_on(field,idx,xy,origin,PPT/64,"day")
            out=header.copy()
            out.paste(field,(0,FLOOR))
            unit=day.copy()
            by=91-min(slide,1.3)*30
            stamp(unit,scaled(biter((f//2)%16),1.55),(182,by))
            hit_on(unit,idx,(182,by-12),(182,79),1.05,"day")
            building=night.copy()
            hit_on(building,idx,(183,61),(183,61),.88,"night")
            glow=Image.new("RGBA",(W-PANEL,137),(10,14,17,255))
            hit_on(glow,idx,(182,76),(182,76),1.12,"map")
            for patch,y in ((unit,FLOOR),(building,FLOOR+122),(glow,FLOOR+244)):out.paste(patch,(PANEL,y))
            draw=ImageDraw.Draw(out)
            for label,y in labels:draw.text((PANEL+10,y),label,font=font(14),fill="white",stroke_width=1,stroke_fill="#202628")
            movie.append(out.convert("RGB"))
    finally:
        blast.close()
    dest=folder/(family+"-target-hits.webp")
    movie[0].save(dest,format="WEBP",save_all=True,append_images=movie[1:],duration=[33,33,34]*35,
                  loop=1,quality=81,method=4)
    movie[25].save(folder/"preview.jpg",quality=92)
    with Image.open(dest) as im:
        assert im.size==(W,H) and im.info["loop"]==1 and im.n_frames>60
        lengths=[]
        for i in range(im.n_frames):
            im.seek(i);im.load();lengths.append(im.info["duration"])
        assert sum(lengths)==3500
    assert 0<dest.stat().st_size<10_000_000
    print(family,dest.stat().st_size,"bytes",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    args=parser.parse_args()
    for family in FAMILIES:preview(args.root,family)
