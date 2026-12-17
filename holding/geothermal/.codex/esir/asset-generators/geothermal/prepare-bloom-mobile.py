"""Author a six-limb crawl and a separate strike from a reviewed normalized source.

No source vertices are removed. Smooth limb weights keep each root seated in its
body; alternating tripods spend half the cycle planted and half advancing. This
is a local derivative, not an animation supplied or certified by Meshy.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--input",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
parser.add_argument("--asset",choices=("scavenger","carrier"),required=True)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()))
bpy.context.preferences.filepaths.save_version=0
meshes=[obj for obj in bpy.data.objects if obj.type=="MESH"]
footprint=1 if args.asset=="scavenger" else 2
# Both accepted sources must face +Y before this derivative is used. The
# scavenger source points -Y; carrier orientation is checked in its source review.
rotation=Matrix.Rotation(math.pi,4,"Z")
for obj in meshes:
    obj.data.transform(rotation)
    obj.shape_key_add(name="Rest",from_mix=False)

def smooth(value):
    value=min(1,max(0,value))
    return value*value*(3-2*value)

def author(mode):
    for obj in meshes:
        if obj.data.shape_keys:
            for key in list(obj.data.shape_keys.key_blocks)[1:]: obj.shape_key_remove(key)
        for pose in range(16):
            key=obj.shape_key_add(name=f"{mode}-{pose:02d}",from_mix=False)
            phase=math.tau*pose/16
            for vertex in key.data:
                p=vertex.co.copy()/footprint
                side=1 if p.x>=0 else -1
                limb=min(range(3),key=lambda index:abs(p.y-(0.22,0.0,-0.23)[index]))
                # Body/upper armor retains full rigidity; only the lateral limb
                # envelope receives stride. A smooth collar removes hard seams.
                lateral=smooth((abs(p.x)-0.12)/0.14)
                lower=1-smooth((p.z-0.19)/0.11)
                weight=lateral*lower
                if mode=="move":
                    theta=phase+math.pi*((limb+(side<0))%2)
                    vertex.co.y+=footprint*0.055*math.cos(theta)*weight
                    vertex.co.z+=footprint*0.045*max(0,math.sin(theta))*weight
                    vertex.co.x+=footprint*side*0.012*math.sin(theta)*weight
                else:
                    strike=max(0,math.sin(phase))**2
                    body=smooth(p.z/0.16)
                    front=smooth((p.y+0.20)/0.4)
                    vertex.co.y+=footprint*0.07*strike*body
                    vertex.co.z-=footprint*0.018*strike*body*front
            # Exactly one pose is active; the renderer samples discrete frames.
            key.driver_add("value").driver.expression=f"1 if (frame-1)%16=={pose} else 0"
    bpy.context.scene.frame_start=1
    bpy.context.scene.frame_end=256
    bpy.context.scene.frame_set(1)
    target=args.output/f"{mode}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
    return {"path":str(target),"sha256":hashlib.sha256(target.read_bytes()).hexdigest()}

args.output.mkdir(parents=True,exist_ok=True)
record={"asset":args.asset,"input":str(args.input),
    "input_sha256":hashlib.sha256(args.input.read_bytes()).hexdigest(),
    "generator_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "meshes":[obj.name for obj in meshes],"omitted_meshes":[],
    "directions":16,"frames_per_cycle":16,"forward":"+Y",
    "move":"Alternating tripods with fixed body and smooth limb collars",
    "attack":"Forward body/mouth strike; feet remain grounded",
    "review_status":"Requires full cycle, foot contact and native direction review"}
record["outputs"]={mode:author(mode) for mode in ("move","attack")}
(args.output/"preparation.json").write_text(json.dumps(record,indent=2)+"\n")
