"""Classify retained moving hierarchies without dropping or changing geometry.

Older survey derivatives predate the geo_motion naming convention. Detect their
actual authored drivers and propagate motion through parents; retain each input
mesh. The saved derivative makes base/motion export ownership explicit.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--input",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()))
bpy.context.preferences.filepaths.save_version=0
records=[]
names={obj:obj.name for obj in bpy.data.objects}
authored={}
for obj in list(bpy.data.objects):
    animation=obj.animation_data
    keys=getattr(obj.data,"shape_keys",None) if obj.data else None
    animated=bool(animation and (animation.drivers or animation.action) or keys and keys.animation_data)
    authored[obj]=animated
    if animated and obj.name.startswith("geo_") and not obj.name.startswith(("geo_motion_","geo_glow_")):
        obj.name="geo_motion_"+obj.name[4:]
for obj in bpy.data.objects:
    if obj.type=="MESH":
        parent=obj;moving=False
        while parent:
            moving=moving or parent.name.startswith(("geo_motion_","geo_glow_"));parent=parent.parent
        records.append({"source_object":names[obj],"object":obj.name,"role":"motion" if moving else "fixed",
            "vertices":len(obj.data.vertices),"animated_here":authored[obj]})
assert any(authored.values()),"No authored animation found; static glow is not motion"
args.output.parent.mkdir(parents=True,exist_ok=True)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
args.output.with_suffix(".json").write_text(json.dumps({"source":str(args.input),
    "source_sha256":hashlib.sha256(args.input.read_bytes()).hexdigest(),"objects":records,
    "omitted_meshes":[],"operation":"role naming only; source geometry/materials/animation preserved"},indent=2)+"\n")
