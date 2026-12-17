"""Shared Blender parts for the geothermal machinery source derivatives."""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[4]
STAGING = ROOT/"output/meshy/geothermal"


def load_source(asset, footprint, height):
    source = STAGING/f"{asset}-textured.glb"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.import_scene.gltf(filepath=str(source))
    objects = [obj for obj in bpy.data.objects if obj.type=="MESH"]
    points = [obj.matrix_world@vertex.co for obj in objects for vertex in obj.data.vertices]
    low = Vector(tuple(min(point[axis] for point in points) for axis in range(3)))
    high = Vector(tuple(max(point[axis] for point in points) for axis in range(3)))
    center = (low+high)/2
    scale = min((footprint[axis]-0.4)/(high[axis]-low[axis]) for axis in range(2))
    vertical = min(scale,height/(high.z-low.z))
    for index,obj in enumerate(objects):
        obj.name = f"geo_body_{index}"
        obj.data.transform(obj.matrix_world)
        obj.matrix_world = Matrix.Identity(4)
        obj.parent = None
        for vertex in obj.data.vertices:
            vertex.co.x = (vertex.co.x-center.x)*scale
            vertex.co.y = (vertex.co.y-center.y)*scale
            vertex.co.z = (vertex.co.z-low.z)*vertical+0.10
        for surface in obj.data.materials:
            nodes,links = surface.node_tree.nodes,surface.node_tree.links
            shader = next(node for node in nodes if node.type=="BSDF_PRINCIPLED")
            for key,value in (("Metallic",0.15),("Roughness",0.72)):
                socket = shader.inputs[key]
                for link in list(socket.links):
                    links.remove(link)
                socket.default_value = value
            color = shader.inputs["Base Color"]
            if color.links:
                original = color.links[0].from_socket
                lift = nodes.new("ShaderNodeMixRGB")
                lift.name = "Geothermal material readability"
                lift.blend_type = "SCREEN"
                lift.inputs[0].default_value = 0.55
                lift.inputs[2].default_value = (0.20,0.23,0.25,1)
                links.new(original,lift.inputs[1])
                links.new(lift.outputs[0],color)
    return source


def material(name,color,metallic=0.25,roughness=0.65,emission=0):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color,1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Emission Color"].default_value = (*color,1)
    shader.inputs["Emission Strength"].default_value = emission
    return result


def finish(obj,name,surface,moving=False):
    obj.name = ("geo_motion_" if moving else "geo_")+name
    obj.data.materials.append(surface)
    bevel = obj.modifiers.new("Machined edges","BEVEL")
    bevel.width,bevel.segments = 0.025,2
    return obj


def cube(name,position,dimensions,surface,moving=False):
    bpy.ops.mesh.primitive_cube_add(size=1,location=position)
    obj = bpy.context.object
    obj.scale = dimensions
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(obj,name,surface,moving)


def cylinder(name,start,end,radius,surface,moving=False):
    start,end = Vector(start),Vector(end)
    axis = end-start
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=radius,depth=axis.length,
        location=(start+end)/2)
    obj = bpy.context.object
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = axis.to_track_quat("Z","Y")
    for polygon in obj.data.polygons:
        polygon.use_smooth = len(polygon.vertices)==4
    return finish(obj,name,surface,moving)


def ring(name,position,radius,thickness,surface,moving=False):
    bpy.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=12,
        major_radius=radius,minor_radius=thickness,location=position)
    return finish(bpy.context.object,name,surface,moving)


def port(name,start,end,steel,collar,dark):
    start,end = Vector(start),Vector(end)
    axis = (end-start).normalized()
    parts = [cylinder("port_"+name,start,end,0.22,steel),
        cylinder("port_"+name+"_collar",end-axis*0.08,end,0.29,collar),
        cylinder("port_"+name+"_opening",end,end+axis*0.012,0.17,dark)]
    for obj in parts:
        obj["geo_port_inner"] = start
        obj["geo_port_outer"] = end


def valve(name,position,radius,surface):
    wheel = ring(name,position,radius,0.045,surface,True)
    wheel.driver_add("rotation_euler",2).driver.expression = "0.35*sin(2*pi*((frame-1)%32)/32)"
    for index in range(4):
        angle = index*math.pi/2
        spoke = cube(name+"_spoke",(0,0,0),(radius,0.045,0.035),surface,True)
        spoke.parent = wheel
        spoke.location = (radius*0.45*math.cos(angle),radius*0.45*math.sin(angle),0)
        spoke.rotation_euler.z = angle
    return wheel


def save(asset,source,footprint):
    output = STAGING/asset/"prepared.blend"
    output.parent.mkdir(parents=True,exist_ok=True)
    scene = bpy.context.scene
    scene.frame_start,scene.frame_end = 1,128
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    report = {"asset":asset,"source":str(source),"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
        "footprint":footprint,"frames":32,"directions":4,
        "motion_objects":[obj.name for obj in bpy.data.objects if obj.name.startswith("geo_motion_")],
        "review_status":"pending-render-review"}
    output.with_suffix(".json").write_text(json.dumps(report,indent=2),encoding="utf-8")
