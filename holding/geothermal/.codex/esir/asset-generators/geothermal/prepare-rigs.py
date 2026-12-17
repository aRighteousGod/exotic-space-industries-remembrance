"""Derive four mechanically animated rigs from the two reviewed Meshy sources.

Fixed source geometry keeps its UVs. Named motion components support a separate
native drilling-worker pass while the public body's static silhouette remains
available to ghosts, selection and the inventory icon renderer.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[4]
STAGING = ROOT/"output/meshy/geothermal"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--asset", required=True, choices=[
    "boring-rig","advanced-boring-rig","thermal-lance-rig","abyssal-boring-rig"])
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
deep = args.asset in ("thermal-lance-rig","abyssal-boring-rig")
advanced = args.asset=="advanced-boring-rig"
abyssal = args.asset=="abyssal-boring-rig"
size = 9 if deep else 7
source = STAGING/("thermal-lance-rig-textured.glb" if deep else "boring-rig-textured.glb")
output = STAGING/args.asset/"prepared.blend"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.import_scene.gltf(filepath=str(source))
body = next(obj for obj in bpy.data.objects if obj.type=="MESH")
body.name = "geo_rig_body"
points = [body.matrix_world@vertex.co for vertex in body.data.vertices]
low = Vector(tuple(min(point[axis] for point in points) for axis in range(3)))
high = Vector(tuple(max(point[axis] for point in points) for axis in range(3)))
center = (low+high)/2
scale = (size-0.4)/max(high.x-low.x,high.y-low.y)
height = 7.5 if deep else 6.4
vertical_scale = min(scale,height/(high.z-low.z))
body.data.transform(body.matrix_world)
body.matrix_world = Matrix.Identity(4)
for vertex in body.data.vertices:
    vertex.co.x = (vertex.co.x-center.x)*scale
    vertex.co.y = (vertex.co.y-center.y)*scale
    vertex.co.z = (vertex.co.z-low.z)*vertical_scale+0.10

for material in body.data.materials:
    nodes,links = material.node_tree.nodes,material.node_tree.links
    shader = next(node for node in nodes if node.type=="BSDF_PRINCIPLED")
    for key,value in (("Metallic",0.15),("Roughness",0.72)):
        socket = shader.inputs[key]
        for link in list(socket.links): links.remove(link)
        socket.default_value=value
    original = shader.inputs["Base Color"].links[0].from_socket
    lift = nodes.new("ShaderNodeMixRGB")
    lift.name = "Geothermal rig readability"
    lift.blend_type = "SCREEN"
    lift.inputs[0].default_value = 0.55
    lift.inputs[2].default_value = (0.20,0.23,0.25,1)
    links.new(original,lift.inputs[1])
    links.new(lift.outputs[0],shader.inputs["Base Color"])


def material(name,color,metallic=0.25,roughness=0.65,emission=0):
    result = bpy.data.materials.new(name)
    result.use_nodes=True
    shader=result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*color,1)
    shader.inputs["Metallic"].default_value=metallic
    shader.inputs["Roughness"].default_value=roughness
    shader.inputs["Emission Color"].default_value=(*color,1)
    shader.inputs["Emission Strength"].default_value=emission
    return result


def finish(obj,name,surface,moving=False):
    obj.name=("geo_motion_" if moving else "geo_")+name
    obj.data.materials.append(surface)
    bevel=obj.modifiers.new("Machined edges","BEVEL")
    bevel.width,bevel.segments=0.025,2
    return obj


def cube(name,position,dimensions,surface,moving=False):
    bpy.ops.mesh.primitive_cube_add(size=1,location=position)
    obj=bpy.context.object
    obj.scale=dimensions
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(obj,name,surface,moving)


def cylinder(name,position,radius,depth,surface,moving=False,axis="z"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=radius,depth=depth,location=position)
    obj=bpy.context.object
    if axis=="y": obj.rotation_euler.x=math.pi/2
    for polygon in obj.data.polygons: polygon.use_smooth=len(polygon.vertices)==4
    return finish(obj,name,surface,moving)


def ring(name,position,radius,thickness,surface,moving=False):
    bpy.ops.mesh.primitive_torus_add(major_segments=64,minor_segments=12,
        major_radius=radius,minor_radius=thickness,location=position)
    return finish(bpy.context.object,name,surface,moving)


def brace(name,start,end,radius,surface):
    first,last=Vector(start),Vector(end)
    direction=last-first
    obj=cylinder(name,(first+last)/2,radius,direction.length,surface)
    obj.rotation_mode="QUATERNION"
    obj.rotation_quaternion=direction.to_track_quat("Z","Y")
    return obj


steel=material("Rig weathered steel",(0.18,0.20,0.21))
dark=material("Rig enclosed alloy",(0.055,0.065,0.075))
ceramic=material("Rig refractory ceramic",(0.58,0.55,0.46),0.04,0.8)
brass=material("Rig brass fittings",(0.35,0.24,0.10),0.4,0.5)
light_color=(0.44,0.10,0.60) if abyssal else (1,0.45,0.10)
glow=material("Rig contained inspection light",light_color,0,0.5,0.7)
cube("foundation",(0,0,0.06),(size-0.4,size-0.4,0.12),steel)
for index in range(size-1):
    cube("foundation_joint",(0,index-size/2+1,0.123),(size-0.55,0.025,0.008),dark)
for x in (-size/2+0.35,size/2-0.35):
    for y in (-size/2+0.35,size/2-0.35):
        cylinder("foundation_anchor",(x,y,0.15),0.07,0.06,brass)
ports = [
    cylinder("port_fluid_inlet",(0,size/2-0.22,0.35),0.22,0.44,steel,axis="y"),
    cylinder("port_inlet_collar",(0,size/2-0.05,0.35),0.30,0.10,ceramic,axis="y"),
]
for port in ports:
    port["geo_port_inner"]=(0,size/2-0.44,0.35)
    port["geo_port_outer"]=(0,size/2,0.35)

if deep:
    cylinder("motion_lance",(0,0,6.8),0.24,2.0,ceramic,True)
    lance=bpy.context.object
    lance.driver_add("location",2).driver.expression="6.8+0.16*sin(2*pi*((frame-1)%32)/32)"
    ring("containment_bearing",(0,0,1.2),3.9,0.18,steel)
    for index in range(8):
        angle=index*math.pi/4
        plate=cube("shield_segment",(3.85*math.cos(angle),3.85*math.sin(angle),1.45),
            (0.28,1.30,0.75),dark if abyssal else ceramic,True)
        plate.rotation_euler.z=angle
        plate.driver_add("rotation_euler",2).driver.expression=f"{angle}+0.025*sin(2*pi*((frame-1)%32)/32)"
    ring("glow_throat",(0,0,7.35),0.55,0.035,glow)
    if abyssal:
        for side in (-1,1):
            jaw=cube("sealing_jaw",(side*1.6,-2.4,4.8),(0.65,1.1,0.65),dark,True)
            jaw.driver_add("location",0).driver.expression=f"{side}*(1.6+0.15*sin(2*pi*((frame-1)%32)/32))"
            brace("remote_jaw_arm",(side*3.2,-3.2,2.0),(side*1.6,-2.4,4.8),0.18,steel)
        ring("outer_isolation",(0,0,3.1),3.25,0.18,dark)
        for x in (-3.2,3.2):
            for y in (-3.2,3.2):
                cylinder("isolation_anchor",(x,y,1.5),0.32,2.8,dark)
                brace("hold_down",(x,y,2.9),(x*0.6,y*0.6,6.2),0.16,steel)
else:
    upper=[vertex.co for vertex in body.data.vertices if vertex.co.z>height*0.86]
    mast_x=statistics.median(point.x for point in upper)
    mast_y=statistics.median(point.y for point in upper)-0.42
    cylinder("rotary_table",(mast_x,mast_y,0.36),0.60,0.28,steel)
    ring("rotary_collar",(mast_x,mast_y,0.54),0.48,0.12,ceramic if advanced else brass)
    spindle=cylinder("spindle",(mast_x,mast_y,0.94),0.24,0.80,steel,True)
    spindle.driver_add("rotation_euler",2).driver.expression="4*pi*((frame-1)%32)/32"
    for index in range(6):
        angle=index*math.pi/3
        tooth=cube("cutter_segment",(0,0,0),(0.10,0.08,0.20),ceramic if index%2==0 else brass,True)
        tooth.parent=spindle
        tooth.location=(0.25*math.cos(angle),0.25*math.sin(angle),-0.25)
        tooth.rotation_euler.z=angle
    carriage=cube("carriage",(mast_x,mast_y,1.8),(0.64,0.58,0.44),dark if advanced else steel,True)
    carriage.driver_add("location",2).driver.expression="1.8+0.15*sin(2*pi*((frame-1)%32)/32)"
    indicator=cube("carriage_face",(0,0,0),(0.48,0.025,0.16),ceramic,True)
    indicator.parent=carriage
    indicator.location=(0,-0.30,0)
    for side in (-1,1):
        cylinder("carriage_rail",(mast_x+side*0.4,mast_y,1.8),0.07,2.7,ceramic if advanced else steel)
    for index in range(6):
        cylinder("casing_rack",(0.8+index*0.34,2.0,0.36),0.14,1.65,
            ceramic if advanced else steel,axis="y")
    if advanced:
        for side in (-1,1):
            cube("gantry_cladding",(mast_x+side*0.62,mast_y,2.1),(0.18,0.85,2.8),dark)
        cube("automatic_feed",(1.65,1.05,0.68),(2.4,0.44,0.58),dark)
    cylinder("glow_instrument",(mast_x+0.48,mast_y,1.6),0.06,0.10,glow)

scene=bpy.context.scene
scene.frame_start,scene.frame_end=1,128
scene.frame_set(1)
output.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(output))
report={"asset":args.asset,"source":str(source),"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
    "footprint":[size,size],"source_xy_scale":scale,"source_z_scale":vertical_scale,
    "frames":32,"directions":4,"motion_objects":[obj.name for obj in bpy.data.objects if obj.name.startswith("geo_motion_")],
    "review_status":"pending-render-review"}
output.with_suffix(".json").write_text(json.dumps(report,indent=2),encoding="utf-8")
