"""Render the shared, camera-facing plasma grain with the Regular Final preset."""
import argparse
import json
import sys
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import render

parser=argparse.ArgumentParser()
parser.add_argument("--out",type=Path,required=True)
render.render_quality.add_quality_arguments(parser)
render.render_resources.add_resource_arguments(parser)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
assert args.quality=="final"
args.out.mkdir(parents=True,exist_ok=True)
scene, camera_basis=render.camera_scene("Optical response of a plasma grain")
resources=render.render_resources.configure_render_resources(args,scene)
assert resources["cycles_device"]["scene_device"]=="GPU"
scene.camera.data.ortho_scale=2.4
bpy.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=64,radius=1)
obj=bpy.context.object
obj.matrix_world=camera_basis
for polygon in obj.data.polygons:
    polygon.use_smooth=True
material=bpy.data.materials.new("Emissive spherical column density")
material.use_nodes=True
tree=material.node_tree
tree.nodes.clear()
geometry=tree.nodes.new("ShaderNodeNewGeometry")
dot=tree.nodes.new("ShaderNodeVectorMath")
dot.operation="DOT_PRODUCT"
tree.links.new(geometry.outputs["Normal"],dot.inputs[0])
tree.links.new(geometry.outputs["Incoming"],dot.inputs[1])
absolute=tree.nodes.new("ShaderNodeMath")
absolute.operation="ABSOLUTE"
tree.links.new(dot.outputs["Value"],absolute.inputs[0])
emission=tree.nodes.new("ShaderNodeEmission")
tree.links.new(absolute.outputs[0],emission.inputs["Strength"])
output=tree.nodes.new("ShaderNodeOutputMaterial")
tree.links.new(emission.outputs[0],output.inputs["Surface"])
obj.data.materials.append(material)
args.render_quality=render.render_quality.configure_quality(args,scene,256,256)
render.render_quality.render_still(args,args.out/"grain.png")
(args.out/"cycles.json").write_text(json.dumps({"radius_px":256/2.4,"resource":resources,
                                            "quality":args.render_quality},indent=2))
