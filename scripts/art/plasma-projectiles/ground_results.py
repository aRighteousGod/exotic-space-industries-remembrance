"""Measure the matched native captures and assemble the four-floor comparison."""
import argparse
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ground_pack import OUTPUT
from night_range import verify_handoffs
from spectral_motion import IMPACTS,TITLES


def rgb(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB")).astype(np.int16)


def verify(root):
    record=json.loads((root/"done.json").read_text())
    assert record["pack"] in ("0.1.2","0.2.0","0.2.1","0.2.2","1.0.0") and len(record["takes"])==11
    verification={}
    handoff=OUTPUT/"registration"
    handoff.mkdir(exist_ok=True)
    for key in TITLES:
        resolution=root/"resolution"
        base=rgb(resolution/f"{key}-unlit.png")
        small=rgb(resolution/f"{key}-128.png")
        large=rgb(resolution/f"{key}-256.png")
        lit=(large-base).max(axis=2)>5
        assert lit.sum()>3000
        diff=np.abs(large-small).max(axis=2)
        layers={}
        yy,xx=np.mgrid[:320,:320]
        terrain=(xx-160)**2+(yy-160)**2<(12.2*32*.41)**2
        for x,y in ((-9,3),(8,-6),(-4,-8),(9,5)):
            terrain &= ((abs(xx-160-x*32*.41)>17)|(abs(yy-160-y*32*.41+10)>23))
        for mode in ("light","particles","both"):
            counts=[]
            for tick in (12,20,32,44,58,72,92):
                ref=rgb(root/"only-off"/f"{key}-{tick}.png")
                effect=rgb(root/("only-"+mode)/f"{key}-{tick}.png")
                counts.append(int(np.sum((np.abs(effect-ref).max(axis=2)>3)&terrain)))
            assert max(counts)>20,(key,mode,counts)
            layers[mode]={"peak_changed_terrain_pixels":max(counts),"captures":counts}
        for phase,path in (("ground",root/"handoff"/f"{key}-ground.png"),
                           ("hot",root/"floor-1"/f"{key}-479.png"),("cold",root/"floor-1"/f"{key}-480.png")):
            shutil.copyfile(path,handoff/f"{key}-{phase}.png")
        verification[key]={"resolution_pixels_differing_by_over_3":int(np.sum((diff>3)&lit)),
                           "lit_terrain_pixels":int(lit.sum()),"layers":layers}
    verify_handoffs(OUTPUT,handoff)
    metrics=dict(record=record,measurements=verification)
    assert sum(row["counts"].get("water",0) for row in record["takes"]["floor-4"].values())>0
    (OUTPUT/"native-ground.json").write_text(json.dumps(metrics,indent=2))


def comparison(root):
    font=ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf",20)
    small=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",16)
    frames,durations=[],[]
    times=[4,12,20,32,44,58,72,92,116,145]
    for floor,name in enumerate(("Soil","Pavement","Metal","Shoreline"),1):
        for j,age in enumerate(times):
            page=Image.new("RGB",(804,622),(21,23,29))
            d=ImageDraw.Draw(page)
            d.text((10,8),name,font=font,fill="white")
            d.text((112,12),"Midnight range   ·   six simultaneous impacts",font=small,fill="#b7bac4")
            d.text((792,12),f"+{age} ticks",anchor="ra",font=small,fill="#d0bdce")
            for i,key in enumerate(TITLES):
                x,y=4+(i%3)*268,45+(i//3)*287
                with Image.open(root/f"floor-{floor}"/f"{key}-{age}.png") as p:
                    page.paste(p.convert("RGB").resize((260,260),Image.Resampling.LANCZOS),(x,y))
                d.text((x+4,y+261),IMPACTS[key],font=small,fill="#e8e5ee")
            frames.append(page)
            durations.append(round((times[j+1]-age)*1000/60) if j+1<len(times) else 600)
            if age==32 and floor==1:
                page.save(OUTPUT/"six-impacts.png")
                page.convert("L").save(OUTPUT/"six-impacts-grayscale.png")
    path=OUTPUT/"four-impact-floors.webp"
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations,loop=0,quality=86,method=4)
    with Image.open(path) as result:
        assert result.n_frames==len(frames) and path.stat().st_size<10_000_000
        for i in range(result.n_frames): result.seek(i);result.load()
    print(path,path.stat().st_size)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("captures",type=Path)
    root=parser.parse_args().captures
    version=json.loads((root/"done.json").read_text())["pack"]
    library_folders={"0.2.0":"library-final","0.2.1":"library-021","0.2.2":"library-022","1.0.0":"library-100"}
    if version in library_folders:
        OUTPUT=OUTPUT.parent/library_folders[version]/"ground-review"
        OUTPUT.mkdir(exist_ok=True)
    verify(root)
    comparison(root)
