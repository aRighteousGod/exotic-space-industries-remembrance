"""Measure the orb and the projected flight light independently in native frames."""
import argparse
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw

from ground_benchmark import run
from night_range import HERE, NAME, cmd, setup
from spectral_motion import TITLES


def capture(root):
    root.mkdir(parents=True,exist_ok=False)
    setup(root)
    mod=root/"ground-mods"/(NAME+"_0.1.0")
    shutil.copyfile(HERE/"orb_light_review.lua",mod/"control.lua")
    marker=Image.new("RGBA",(128,128))
    ImageDraw.Draw(marker).rectangle((60,60,67,67),fill="white")
    marker.save(mod/"orb-pivot.png")
    with (mod/"data.lua").open("a") as file:
        file.write("""
for _,family in ipairs(require("families")) do
    local key=family.key
    local source=data.raw.projectile["range-"..key.."-shot"]
    for _,mode in ipairs({"body","light","original","empty","pivot"}) do
        local shot=table.deepcopy(source)
        shot.name=key.."-probe-"..mode
        shot.action=nil
        shot.smoke=nil
        local layers=shot.animation.layers
        shot.animation=nil
        if mode=="body" then shot.animation={layers={layers[#layers-1],layers[#layers]}} end
        if mode=="light" then shot.animation=layers[1] end
        if mode=="pivot" then
            local pivot=table.deepcopy(layers[#layers])
            pivot.filename="__esir-plasma-range__/orb-pivot.png"
            pivot.repeat_count,pivot.frame_count,pivot.line_length=pivot.frame_count,1,1
            shot.animation=pivot
        end
        if mode=="original" then shot.light={size=4.4,intensity=.5,
            color=require("__helios-plasma-effects__.ground")[key].hue,minimum_darkness=.13} end
        data:extend({shot})
    end
end
""")
    args=cmd(root,["--load-scenario",NAME+"/night-range","--window-size","960x680",
                   "--disable-audio","--disable-migration-window"])
    out=root/"ground-player/script-output/orb"
    run(args,root/"capture.log",out/"done.json")


def measure(root):
    out=root/"ground-player/script-output/orb"
    samples=[]
    for path in sorted(out.glob("*/*-body.png")):
        key=path.parent.name
        direction,age,_=path.stem.split("-")
        def pixels(mode):
            with Image.open(path.with_name(f"{direction}-{age}-{mode}.png")) as image:
                return np.asarray(image.convert("RGB"),dtype=float)
        empty=pixels("empty")
        body=np.abs(pixels("body")-empty).max(axis=2)
        # The silhouette's midpoint is stable across the moving knots on the orb.
        y,x=np.nonzero(body>max(10,body.max()*.12))
        orb=np.array([(np.quantile(x,.02)+np.quantile(x,.98))*.5,
                      (np.quantile(y,.02)+np.quantile(y,.98))*.5])
        marker=np.abs(pixels("pivot")-empty).max(axis=2)
        my,mx=np.nonzero(marker>marker.max()*.5)
        assert 0<len(mx)<42
        pivot=np.array([mx.mean(),my.mean()])
        errors={}
        energy={}
        for mode in ("original","light"):
            delta=np.maximum(pixels(mode)-empty,0)/(empty+6)
            weight=delta.max(axis=2)
            weight[weight<weight.max()*.04]=0
            y,x=np.indices(weight.shape)
            center=np.array([(x*weight).sum(),(y*weight).sum()])/weight.sum()
            errors[mode]=(center-pivot).round(2).tolist()
            energy[mode]=weight.sum()
        samples.append(dict(family=key,direction=direction,tick=int(age),orb_pivot_px=pivot.tolist(),
                            body_center_px=orb.round(2).tolist(),offset_px=errors,
                            light_energy_ratio=round(energy["light"]/energy["original"],3)))
    assert len(samples)==len(TITLES)*4*3
    for d in ("1","2","3","4"):
        hits=[s["offset_px"] for s in samples if s["direction"]==d]
        print(d,[(mode,np.median([h[mode] for h in hits],axis=0).round(2).tolist()) for mode in ("original","light")])
    (out/"alignment.json").write_text(json.dumps(samples,indent=2))
    assert max(np.linalg.norm(s["offset_px"]["light"]) for s in samples)<1.5
    assert all(.92<s["light_energy_ratio"]<1.08 for s in samples)
    return samples


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path)
    parser.add_argument("--measure-only",action="store_true")
    args=parser.parse_args()
    root=args.work.resolve()
    if not args.measure_only:
        capture(root)
    measure(root)
