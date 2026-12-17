"""Inventory the complete paid kit before authoring machine-sized envelopes.

Review mode preserves every imported mesh and seam-aware component. The original
GLB is immutable; only this prepared derivative receives diagnostic materials.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry_review import inventory

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
parser.add_argument("--clay",action="store_true")
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.import_scene.gltf(filepath=str(args.source.resolve()))
meshes=sorted((obj for obj in bpy.data.objects if obj.type=="MESH"),key=lambda obj:obj.name)
points=[obj.matrix_world@v.co for obj in meshes for v in obj.data.vertices]
low=Vector([min(p[a] for p in points) for a in range(3)])
high=Vector([max(p[a] for p in points) for a in range(3)])
center=(low+high)/2
scale=7.6/max(high.x-low.x,high.y-low.y)
for index,obj in enumerate(meshes):
    obj.data.transform(obj.matrix_world.copy());obj.parent=None;obj.matrix_world=Matrix.Identity(4)
    obj.name=f"geo_kit_source_{index:02d}"
    for vertex in obj.data.vertices:
        vertex.co=Vector(((vertex.co.x-center.x)*scale,(vertex.co.y-center.y)*scale,(vertex.co.z-low.z)*scale))
    obj["geo_review_role"]="kit source component, awaiting per-piece classification"
    obj["geo_review_support"]="independent laid-out source piece; assembled derivative must provide support"
    if args.clay:
        material=bpy.data.materials.get("Kit diagnostic clay") or bpy.data.materials.new("Kit diagnostic clay")
        material.use_nodes=True
        shader=material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value=(.22,.22,.22,1)
        shader.inputs["Roughness"].default_value=.82
        obj.data.materials.clear();obj.data.materials.append(material)
        for face in obj.data.polygons:face.material_index=0
args.output.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
args.output.with_suffix(".json").write_text(json.dumps({"source":str(args.source),
    "source_sha256":hashlib.sha256(args.source.read_bytes()).hexdigest(),
    "generator_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "scale":scale,"height":(high.z-low.z)*scale,"footprint":[8,8],
    "meshes":inventory(meshes),"omitted_meshes":[],"verdict":"requires piece review"},indent=2)+"\n")
