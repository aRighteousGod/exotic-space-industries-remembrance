"""Measure first-hit order of the true fluid, cord and near lip with the beauty camera."""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import numpy as np
from PIL import Image, ImageDraw
import compare
import hanging_tear_physical as art
from render_geometry import build_layers, MATERIAL_INDEX, MATERIALS


def classified(frame,mode):
    copy=art.Frame()
    for kind in ("surfaces","curves"):
        for record in frame[kind]:
            if record["layer"]!="rear":
                continue
            fluid=bool(record.get("native_liquid"))
            if (mode=="off" and fluid) or (mode=="fluid" and not fluid):
                continue
            part=dict(record);part.pop("face_materials",None)
            part["material"]="ember" if fluid else "teal" if record.get("near_bank") else (
                "violet" if record.get("sewn_cord") else "soot")
            copy[kind].append(part)
    return build_layers(copy,compare.AXES)["rear"]


def render(worker,geometry):
    return np.array(compare.read_layer(worker,geometry))


def masks(data):
    rgb=data[:,:,:3].astype(int)
    return [(rgb[:,:,i]>100)&(rgb[:,:,i]>rgb[:,:,(i+1)%3]+65)&(rgb[:,:,i]>rgb[:,:,(i+2)%3]+65)
            for i in range(3)]


def main(args):
    cache=args.cache
    if (cache/"receipt.json").exists():
        art.bind_native(cache)
    else:
        run=next(cache.glob("run-*"))
        live=run/"liquid"
        spec=json.loads((run/"recipe.json").read_bytes())
        terrain=("Receiving paving","Raised paving joint","Sloped receiving apron","Offside paving curb")
        art.TERRAIN=tuple(x for x in spec["objects"] if x.get("name") in terrain)
        art.BODY_LIFT=next(x for x in spec["objects"] if x["name"]=="Tissue sill")["location"][2]-1.40
        art.NATIVE=cache,{str(f):{"sha256":"in-flight spot check"} for f in range(1,481)}
        def source(f):
            with np.load(live/f"{f:04d}.npz") as p:return p["vertices"],p["faces"]
        art.load_surface=source
    args.output.parent.mkdir(parents=True,exist_ok=True)
    worker=subprocess.Popen([str(compare.compiler(args.output.parent/"tools"))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    palette=np.zeros((len(MATERIALS),8),np.float32)
    palette[:,:3]=.04
    palette[:,4]=1;palette[:,5]=2;palette[:,7]=1
    for key,rgb in (("ember",(1,0,0)),("teal",(0,1,0)),("violet",(0,0,1))):
        palette[MATERIAL_INDEX[key],:3]=rgb
    worker.stdin.write(struct.pack("<i",len(palette))+palette.tobytes())
    rows=[];images=[]
    try:
        for f in args.frames:
            pose=art.arrival_frame("black-suture",f,None,[],None,None)
            on=render(worker,classified(pose,"on"))
            off=render(worker,classified(pose,"off"))
            fluid=render(worker,classified(pose,"fluid"))
            red,_,blue=masks(on)
            _,bank,cord=masks(off)
            wet=masks(fluid)[0]
            row={"frame":f,"cord_only_pixels":int(cord.sum()),"visible_cord_pixels":int(blue.sum())}
            for throw in ("first_throw","second_throw"):
                if throw not in pose:continue
                path=pose[throw]
                xy=np.c_[336+64*path[:,0],336-64*(path[:,1]+path[:,2])*np.sqrt(.5)]
                arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
                t=np.linspace(0,1,51)
                x,y=(np.rint(np.interp(t*arc[-1],arc,coord)).astype(int) for coord in xy.T)
                visible=blue[y,x]&cord[y,x]
                hidden=red[y,x]&cord[y,x]
                bounded=[round(float(t[j]),2) for j in range(1,len(t)-1) if hidden[j]
                         and visible[:j].any() and visible[j+1:].any()]
                row[throw+"_middle_covered_with_exposed_flanks"]=[t for t in bounded if .20<=t<=.80]
                row[throw+"_covered_fractions"]=[round(float(t[j]),2) for j in np.where(hidden)[0]]
            for name,mask in (("cord",cord),("near_lip",bank)):
                row[name+"_covered_by_native_fluid"]=int((mask&wet&red).sum())
                row[name+"_in_front_of_native_fluid"]=int((mask&wet&~red).sum())
            rows.append(row)
            if len(images)<8:
                crop=(213,108,462,305)
                pair=Image.new("RGB",(500,216),(28,28,28))
                for i,raw in enumerate((off,on)):
                    image=Image.fromarray(raw).crop(crop)
                    pair.paste(image,(250*i,18),image)
                ImageDraw.Draw(pair).text((6,2),f"{f}    cord blue / near lip green / fluid red",fill="white")
                images.append(pair)
    finally:
        worker.stdin.close();worker.wait()
    sheet=Image.new("RGB",(1000,216*((len(images)+1)//2)),(27,27,27))
    for i,im in enumerate(images):sheet.paste(im,(i%2*500,i//2*216))
    sheet.save(args.output.with_suffix(".png"))
    args.output.write_text(json.dumps(rows,indent=2))
    print(json.dumps(rows))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cache",type=Path);cli.add_argument("output",type=Path);cli.add_argument("frames",nargs="+",type=int)
    main(cli.parse_args())
