"""Render independent frames as orthographic tiles from the recorded native particle poses.

The centered 256-pixel tile is the active crop of a 512-pixel transparent master.
One scene/render call per page shares shader setup across frames.
"""
import argparse
import json
import math
from pathlib import Path
import sys
import time
import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path.home()/".codex/skills/blender-nexus/scripts"))
from forms import Geometry, reaction, release_pose, sheet_counts, NATIVE_FIELDS
from nexus_common import GpuLock, gpu_memory

def configure():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine="CYCLES"
    prefs=bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX","CUDA"):
        try:
            prefs.compute_device_type=backend
            prefs.refresh_devices()
            devices=[d for d in prefs.devices if d.type==backend]
            if devices: break
        except TypeError:
            continue
    assert devices
    for device in prefs.devices: device.use=device.type==backend
    s.cycles.device="GPU"; s.cycles.samples=4096
    s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=.003
    s.cycles.adaptive_min_samples=128; s.cycles.transparent_max_bounces=32
    s.cycles.max_bounces=16
    s.render.film_transparent=True; s.render.image_settings.file_format="PNG"
    s.render.image_settings.color_mode="RGBA"; s.render.image_settings.color_depth="16"
    s.render.image_settings.compression=25
    s.view_settings.view_transform="Standard"
    s.render.resolution_percentage=100
    cam=bpy.data.cameras.new("Orthographic atlas")
    camera=bpy.data.objects.new(cam.name,cam); s.collection.objects.link(camera)
    cam.type="ORTHO"; camera.location=(0,0,8);s.camera=camera
    m=bpy.data.materials.new("Particle material faces"); m.use_nodes=True
    nodes=m.node_tree.nodes; links=m.node_tree.links
    color=nodes.new("ShaderNodeVertexColor"); color.layer_name="Material"
    em=nodes.new("ShaderNodeEmission"); links.new(color.outputs["Color"],em.inputs["Color"])
    mix=nodes.new("ShaderNodeMixShader")
    links.new(color.outputs["Alpha"],mix.inputs[0])
    links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0],mix.inputs[1])
    links.new(em.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],nodes.get("Material Output").inputs[0])
    return s,m,devices[0].name


def page(s,mat,path,key,role,frames,count,poses):
    cols=min(8,len(frames)); rows=math.ceil(len(frames)/cols); pitch=2.65
    g=Geometry()
    roots = None
    if key=="cryo":
        roots = [poses[np.argmin(poses[:,i,2]),i,:2] for i in range(4,10)]
    for idx,tick in enumerate(frames):
        g.offset=((idx%cols-(cols-1)*.5)*pitch,((rows-1)*.5-idx//cols)*pitch)
        g.depth=0
        if role.startswith("release-"):
            release_pose(g,key,int(role.split("-")[1])-1,tick,poses)
        else:
            reaction(g,key,role,tick,count,poses[tick],roots)
    mesh=bpy.data.meshes.new("Native poses")
    mesh.from_pydata(g.xyz,[],g.faces)
    mesh.materials.append(mat)
    attr=mesh.color_attributes.new(name="Material",type="FLOAT_COLOR",domain="POINT")
    attr.data.foreach_set("color",np.asarray(g.colors,np.float32).ravel())
    ob=bpy.data.objects.new("Sticker page",mesh);s.collection.objects.link(ob)
    s.render.resolution_x=cols*256; s.render.resolution_y=rows*256
    s.camera.data.ortho_scale=max(rows,cols)*pitch
    s.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(mesh)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("root",type=Path); cli.add_argument("batch"); cli.add_argument("keys",nargs="+")
    cli.add_argument("--study",action="store_true")
    cli.add_argument("--refresh-role",choices=("primary","accent"))
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    root=args.root.resolve()
    out=root/args.batch;out.mkdir(parents=True,exist_ok=True)
    lock=GpuLock()
    try:
        s,mat,gpu=configure()
        for key in args.keys:
            native=root/NATIVE_FIELDS.get(key,"native-r1")
            periods=json.loads((native/"periods.json").read_text())
            poses=np.load(native/(key+".npy")); selections={}
            for role,count in sheet_counts(key,periods[key]).items():
                frames=[0,count//8,count//4,count//2,3*count//4,count-2] if args.study else list(range(count))
                groups=[frames[i:i+32] for i in range(0,len(frames),32)]
                selections[role]=groups
                for i,group in enumerate(groups):
                    path=out/f"{key}-{role}-{i}.png"
                    if path.is_file() and role!=args.refresh_role: continue
                    while min(g["free"] for g in gpu_memory())<1280*1024**2: time.sleep(3)
                    page(s,mat,path,key,role,group,count,poses)
            (out/f"{key}.json").write_text(json.dumps(dict(gpu=gpu,samples=s.cycles.samples,
                threshold=s.cycles.adaptive_threshold,min_samples=s.cycles.adaptive_min_samples,
                source=str(native/(key+".npy")),tile=256,groups=selections),indent=2))
    finally:
        lock.close()

if __name__=="__main__": main()
