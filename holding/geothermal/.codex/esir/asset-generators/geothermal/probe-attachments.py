"""Report nearest evaluated support surfaces for an attachment point."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source",type=Path,required=True)
parser.add_argument("--point",nargs=3,type=float,required=True)
parser.add_argument("--support-prefix",required=True)
parser.add_argument("--output",type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
source=args.source.resolve();output=args.output.resolve()
bpy.ops.wm.open_mainfile(filepath=str(source))
bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
point=Vector(args.point);deps=bpy.context.evaluated_depsgraph_get();hits=[]
for obj in bpy.data.objects:
    if obj.type!="MESH" or not obj.name.startswith(args.support_prefix):continue
    evaluated=obj.evaluated_get(deps)
    vertices=[evaluated.matrix_world@v.co for v in evaluated.data.vertices]
    tree=BVHTree.FromPolygons(vertices,[list(p.vertices) for p in evaluated.data.polygons])
    hit=tree.find_nearest(point)
    if hit[0] is not None:
        hits.append({"object":obj.name,"point":list(hit[0]),"normal":list(hit[1]),"distance":hit[3]})
report={"source":str(source),"sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
    "probe":list(point),"pose":1,"hits":sorted(hits,key=lambda item:item["distance"])}
output.parent.mkdir(parents=True,exist_ok=True)
output.write_text(json.dumps(report,indent=2))
print(json.dumps(report))
