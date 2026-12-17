"""Non-production clay/material-ID assembly evidence; never changes its source.

Diagnostic side/underside cameras complement the production Factorio preset.
Every mesh and seam-aware island receives an ID, including omitted helpers.
"""
import argparse
import colorsys
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry_review import components

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
parser.add_argument("--pose",type=int,default=1)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
source=args.source.resolve();args.output=args.output.resolve();args.output.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
scene.frame_set(args.pose);bpy.context.view_layer.update()
scene.render.engine="CYCLES";scene.cycles.samples=16;scene.cycles.device="CPU"
scene.render.threads_mode="FIXED";scene.render.threads=3
scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.film_transparent=True;scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGBA"
scene.use_nodes=False
world=bpy.data.worlds.new("Assembly review world");world.use_nodes=True
world.node_tree.nodes.get("Background").inputs[0].default_value=(0.75,0.75,0.75,1)
world.node_tree.nodes.get("Background").inputs[1].default_value=0.6;scene.world=world
meshes=sorted([o for o in scene.objects if o.type=="MESH"],key=lambda o:o.name)
points=[obj.matrix_world@Vector(v) for obj in meshes for v in obj.bound_box]
low=Vector(tuple(min(v[a] for v in points) for a in range(3)))
high=Vector(tuple(max(v[a] for v in points) for a in range(3)))
center=(low+high)/2;extent=(high-low).length*1.1
camera_data=bpy.data.cameras.new("Assembly review camera");camera_data.type="ORTHO";camera_data.ortho_scale=extent
camera=bpy.data.objects.new("Assembly review camera",camera_data);scene.collection.objects.link(camera);scene.camera=camera
lamp_data=bpy.data.lights.new("Assembly key","AREA");lamp_data.energy=700;lamp_data.size=4
lamp=bpy.data.objects.new("Assembly key",lamp_data);scene.collection.objects.link(lamp)
lamp.location=center+Vector((-4,-5,7));lamp.rotation_euler=(center-lamp.location).to_track_quat("-Z","Y").to_euler()
clay=bpy.data.materials.new("Clay");clay.diffuse_color=(0.5,0.5,0.5,1)
labels=[];islands=[]
for obj in meshes:
    obj.hide_render=False
    for part in components(obj):
        islands.append((obj,part))
        labels.append({"id":len(labels)+1,"mesh":obj.name,"component_sha256":part["sha256"]})
views=[(f"azimuth-{angle}",angle,40) for angle in range(0,360,45)]+[("side",0,0),("underside",0,-50)]
images=[]
for mode in ("clay","material-id"):
    for obj in meshes:
        obj.data.materials.clear();obj.data.materials.append(clay)
        for face in obj.data.polygons:face.material_index=0
    if mode=="material-id":
        for index,(obj,part) in enumerate(islands,1):
            color=(*colorsys.hsv_to_rgb((index*0.61803398875)%1,0.6,0.8),1)
            mat=bpy.data.materials.new(f"Component {index}");mat.use_nodes=True
            shader=mat.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value=color;shader.inputs["Roughness"].default_value=0.9
            obj.data.materials.append(mat);slot=len(obj.data.materials)-1
            vertices=set(part["indices"])
            for face in obj.data.polygons:
                if face.vertices[0] in vertices:face.material_index=slot
    for name,azimuth,elevation in views:
        a,e=math.radians(azimuth),math.radians(elevation)
        camera.location=center+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*extent*2
        camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
        target=args.output/f"{mode}-{name}-pose-{args.pose:02d}.png"
        scene.render.filepath=str(target);bpy.ops.render.render(write_still=True)
        images.append({"path":str(target),"sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"view":name,"mode":mode,"pose":args.pose})
record={"source":str(source),"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
    "generator_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "purpose":"assembly diagnostics, not production sprite/framing acceptance","components":labels,"images":images}
(args.output/"manifest.json").write_text(json.dumps(record,indent=2),encoding="utf-8")
print(json.dumps({"views":len(images),"components":len(labels),"source":str(source)}))
