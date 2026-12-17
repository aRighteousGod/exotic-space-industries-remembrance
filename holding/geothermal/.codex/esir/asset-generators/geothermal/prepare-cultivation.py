"""Seat a sealed inspection chamber and a separate organism on the retained vessel.

Original paid GLBs stay immutable. The chamber has a continuous floor, roof and
four glazing panels inside a rigid frame. Feed-lock travel remains inside rails.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import model_parts as parts

source=parts.load_source("cultivation-vessel",(5,5),1.35)
steel=parts.material("Cultivation weathered frame",(0.16,0.19,0.20))
ceramic=parts.material("Cultivation sealed jacket",(0.55,0.53,0.46),0.03,0.8)
dark=parts.material("Cultivation compression seal",(0.025,0.03,0.04))
glass=parts.material("Cultivation inspection glass",(0.43,0.50,0.51),0,0.16)
shader=glass.node_tree.nodes.get("Principled BSDF")
shader.inputs["Transmission Weight"].default_value=0.80
shader.inputs["IOR"].default_value=1.45
# A sprite-scale inspection pane needs a readable interior at the high camera.
# Preserve a subtle reflective face while allowing the organism to remain clear.
nodes,links=glass.node_tree.nodes,glass.node_tree.links
transparent=nodes.new("ShaderNodeBsdfTransparent")
mix=nodes.new("ShaderNodeMixShader");mix.inputs[0].default_value=.96
links.new(shader.outputs["BSDF"],mix.inputs[1]);links.new(transparent.outputs[0],mix.inputs[2])
links.new(mix.outputs[0],nodes.get("Material Output").inputs["Surface"])
parts.cube("cultivation_foundation",(0,0,0.06),(4.7,4.7,0.12),steel)
for x in (-1.06,1.06):
    for y in (-1.06,1.06):
        parts.cube("chamber_support",(x,y,1.52),(0.22,0.22,2.85),steel)
parts.cube("chamber_floor",(0,0,1.54),(2.4,2.4,0.24),dark)
for side in (-1,1):
    parts.cube("chamber_lid_rim_x",(side*1.08,0,3.10),(.24,2.4,.22),ceramic)
    parts.cube("chamber_lid_rim_y",(0,side*1.08,3.10),(1.92,.24,.22),ceramic)
parts.cube("chamber_lid_inspection_pane",(0,0,3.10),(1.92,1.92,.035),glass)
for side in (-1,1):
    parts.cube("chamber_glass_x",(side*1.06,0,2.32),(0.035,2.12,1.40),glass)
    parts.cube("chamber_glass_y",(0,side*1.06,2.32),(2.12,0.035,1.40),glass)
    for z in (1.72,2.93):
        parts.cube("chamber_seal_x",(side*1.075,0,z),(0.12,2.26,0.12),dark)
        parts.cube("chamber_seal_y",(0,side*1.075,z),(2.26,0.12,0.12),dark)

organ_source=parts.STAGING/"node-textured.glb"
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(organ_source))
organ_meshes=[obj for obj in set(bpy.data.objects)-before if obj.type=="MESH"]
points=[obj.matrix_world@vertex.co for obj in organ_meshes for vertex in obj.data.vertices]
low=Vector(tuple(min(p[a] for p in points) for a in range(3)))
high=Vector(tuple(max(p[a] for p in points) for a in range(3)))
scale=min(1.65/(high.x-low.x),1.65/(high.y-low.y),0.94/(high.z-low.z))
center=(low+high)/2
for index,obj in enumerate(organ_meshes):
    obj.data.transform(obj.matrix_world);obj.parent=None;obj.matrix_world=Matrix.Identity(4)
    obj.name=f"geo_motion_contained_organism_{index}"
    for vertex in obj.data.vertices:
        p=vertex.co;vertex.co=((p.x-center.x)*scale,(p.y-center.y)*scale,(p.z-low.z)*scale+1.68)
    for material in obj.data.materials:
        nodes,links=material.node_tree.nodes,material.node_tree.links
        shader=next(node for node in nodes if node.type=="BSDF_PRINCIPLED")
        original=shader.inputs["Base Color"].links[0].from_socket
        coords=nodes.new("ShaderNodeTexCoord");xyz=nodes.new("ShaderNodeSeparateXYZ")
        links.new(coords.outputs["Object"],xyz.inputs[0])
        height_mask=nodes.new("ShaderNodeMapRange")
        height_mask.inputs["From Min"].default_value=1.85;height_mask.inputs["From Max"].default_value=2.55
        height_mask.inputs["To Min"].default_value=0;height_mask.inputs["To Max"].default_value=.45
        links.new(xyz.outputs["Z"],height_mask.inputs["Value"])
        lift=nodes.new("ShaderNodeMixRGB");lift.blend_type="SCREEN"
        lift.inputs[2].default_value=(.24,.15,.075,1)
        links.new(height_mask.outputs["Result"],lift.inputs[0]);links.new(original,lift.inputs[1])
        links.new(lift.outputs[0],shader.inputs["Base Color"])
    obj.shape_key_add(name="Rest",from_mix=False)
    pulse=obj.shape_key_add(name="Contained pressure",from_mix=False)
    for vertex in pulse.data:
        weight=min(1,max(0,(vertex.co.z-1.68)/0.25))
        vertex.co.x*=1+0.04*weight;vertex.co.y*=1+0.04*weight
        vertex.co.z+=0.035*weight
    pulse.driver_add("value").driver.expression="0.5-0.5*cos(2*pi*((frame-1)%32)/32)"
# Attached feedstock lock remains separate from the chamber and the organism.
for x in (-0.68,0.68):
    parts.cube("feed_lock_rail",(x,-1.5,0.93),(0.15,0.9,0.18),dark)
lock=parts.cube("feed_lock_slide",(0,-1.52,1.02),(1.20,0.52,0.28),steel,True)
lock.driver_add("location",1).driver.expression="-1.52+0.10*sin(2*pi*((frame-1)%32)/32)"
parts.cube("feed_lock_guard",(0,-1.98,1.09),(1.60,0.15,0.55),ceramic)
output=parts.STAGING/"cultivation-vessel/sealed-r3/prepared.blend"
output.parent.mkdir(parents=True,exist_ok=True)
bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=128;bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(output))
record={"asset":"cultivation-vessel","footprint":[5,5],"frames":32,"directions":4,
    "sources":[{"path":str(p),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in (source,organ_source)],
    "generator_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "organism_meshes":[obj.name for obj in organ_meshes],"omitted_organism_meshes":[],
    "chamber":"Continuous floor/lid and four panes; posts connect to foundation",
    "motion":"Contained organism pulse and bounded feed-lock stroke",
    "review_status":"Pending all poses, glazing visibility and native review"}
output.with_suffix(".json").write_text(json.dumps(record,indent=2)+"\n")
