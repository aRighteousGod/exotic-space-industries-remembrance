"""Render the two native particle populations together in camera-registered pose cells."""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import render
from trail_motion import CELL, COUNT, FAMILIES, FRAMES, PITCH


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    render.render_quality.add_quality_arguments(parser)
    render.render_resources.add_resource_arguments(parser)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert args.quality=="final"
    root=args.root.resolve()
    bake=json.loads((root/"native/complete.json").read_text())
    assert bake["count"]==COUNT and len(bake["poses"])==FRAMES
    scene,basis=render.camera_scene("Plasma trail filaments and detached accents")
    resources=render.render_resources.configure_render_resources(args,scene)
    assert resources["cycles_device"]["scene_device"]=="GPU"
    scene.render.image_settings.color_depth="16"
    cols,rows=6,4
    scene.camera.data.ortho_scale=cols*PITCH
    args.render_quality=render.render_quality.configure_quality(args,scene,CELL*cols,192*rows)
    mat=render.material()
    for family in FAMILIES:
        out=root/"render"/family
        out.mkdir(parents=True,exist_ok=True)
        image=out/"atlas.png"
        proof=out/"render.json"
        if proof.exists() and image.exists():
            prior=json.loads(proof.read_text())
            if prior["quality"]["output_dimensions"]==[CELL*cols,192*rows] and prior["sha256"]==hashlib.sha256(image.read_bytes()).hexdigest():
                continue
        vertices,colors=[],[]
        for i in range(FRAMES):
            cloud=np.load(root/"native"/family/f"{i:02}.npy")
            points=cloud[:,:3].copy()
            points[:,0]+=(i%cols-(cols-1)/2)*PITCH
            points[:,1]+=((rows-1)/2-i//cols)*3+np.where(cloud[:,9]>.5,-.3125,1.125)
            rad=cloud[:,3]
            dx=np.zeros_like(points); dx[:,0]=rad*1.28
            dy=np.zeros_like(points); dy[:,1]=rad*.92
            vertices.append(np.stack([points+dx,points+dy,points-dx,points-dy],axis=1).reshape(-1,3))
            colors.append(np.stack([np.minimum(1,cloud[:,4:7]*v) for v in (1.13,.93,.69,.90)],axis=1).reshape(-1,3))
        verts=np.concatenate(vertices)
        obj=render.mesh_object(scene,"NeXus trail grains",verts,np.arange(len(verts)).reshape(-1,4),np.concatenate(colors),mat)
        obj.matrix_world=basis
        start=time.monotonic()
        render.render_quality.render_still(args,image)
        proof.write_text(json.dumps({"family":family,"quality":args.render_quality,"resources":resources,
             "sha256":hashlib.sha256(image.read_bytes()).hexdigest(),"seconds":round(time.monotonic()-start,2),
             "poses":FRAMES,"master_pixels_per_tile":64},indent=2))
        mesh=obj.data
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.meshes.remove(mesh)
        print(f"Completed {family}",flush=True)


if __name__=="__main__":
    main()
