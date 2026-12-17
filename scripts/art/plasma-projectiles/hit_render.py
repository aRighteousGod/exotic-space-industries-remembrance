"""Render attached filaments and released grains in registered Cycles strips."""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render
from hit_motion import CELL, COUNT, FAMILIES, FRAMES, PITCH


def grains(cloud):
    centers = cloud[:,:3].copy()
    # A separate atlas row carries each optical population. Both have the
    # same centre and size when the rows are extracted for use in Factorio.
    released = cloud[:,9]>.5
    centers[:,1] += np.where(released, -.5*PITCH, .5*PITCH)
    velocity = cloud[:,7:9]
    speed = np.linalg.norm(velocity,axis=1)
    axis = np.zeros_like(centers)
    axis[:,:2] = velocity/np.maximum(speed[:,None],1e-8)
    axis[speed<1e-5,0] = 1.
    side = np.column_stack((-axis[:,1],axis[:,0],np.zeros(len(axis))))
    radii = cloud[:,3:4]
    tail = radii*(1.05+np.clip(speed[:,None]*.52,0.,2.6))
    verts = np.stack((centers+axis*radii,centers+side*radii*.85,centers-axis*tail,
                      centers-side*radii*.85),axis=1)
    colors = np.stack([np.clip(cloud[:,4:7]*s,0,1) for s in (1.15,.96,.62,.88)],axis=1)
    return verts.reshape(-1,3), colors.reshape(-1,3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    render.render_quality.add_quality_arguments(parser)
    render.render_resources.add_resource_arguments(parser)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert args.quality=="final"
    root = args.root.resolve()
    native = json.loads((root/"native/complete.json").read_text())
    assert native["count"]==COUNT and len(native["poses"])==FRAMES
    scene,basis = render.camera_scene("Target contact | filament and sparks")
    resources = render.render_resources.configure_render_resources(args,scene)
    assert resources["cycles_device"]["scene_device"]=="GPU"
    scene.render.image_settings.color_depth="16"
    material = render.material()
    columns = 8
    scene.camera.data.ortho_scale = columns*PITCH
    args.render_quality = render.render_quality.configure_quality(args,scene,columns*CELL,2*CELL)
    for family in FAMILIES:
        out = root/"render"/family
        out.mkdir(parents=True, exist_ok=True)
        records = []
        for start in range(0,FRAMES,columns):
            path = out/f"strip-{start:02}.png"
            vertices, colors = [], []
            for column in range(columns):
                cloud = np.load(root/"native"/family/f"{start+column:02}.npy")
                if len(cloud):
                    verts,rgb = grains(cloud)
                    verts[:,0] += (column-(columns-1)/2)*PITCH
                    vertices.append(verts)
                    colors.append(rgb)
            verts = np.concatenate(vertices)
            mesh = render.mesh_object(scene,"NeXus field",verts,np.arange(len(verts)).reshape(-1,4),
                                      np.concatenate(colors),material)
            mesh.matrix_world = basis
            began = time.monotonic()
            render.render_quality.render_still(args,path)
            records.append({"first":start,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                            "seconds":round(time.monotonic()-began,2)})
            data = mesh.data
            bpy.data.objects.remove(mesh,do_unlink=True)
            bpy.data.meshes.remove(data)
        (out/"render.json").write_text(json.dumps({"quality":args.render_quality,"device":resources,
             "strips":records,"native_points":COUNT,"poses":FRAMES,"pixels_per_tile":64},indent=2))


if __name__=="__main__":
    main()
