"""Render retained native positions, velocities, radii and colors in Cycles."""
import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from photosphere import sphere_grid, spectrum
from spectral_motion import ASSETS,PERIOD,PALETTES,population


def photosphere(grid, family, tick):
    xyz, faces, lon, lat, coarse, folds, fine, granules=grid
    phase=2*math.pi*(tick%PERIOD)/PERIOD
    turn=phase*(3 if family=="cobalt-undertow" else 2)
    x,y,z=xyz.T
    facing=x*(-np.sin(turn))+z*np.cos(turn)
    sx=x*np.cos(turn)+z*np.sin(turn)
    sy=y*np.cos(.21)-facing*np.sin(.21)
    sz=y*np.sin(.21)+facing*np.cos(.21)
    ripple=np.sin(lat*10+1.6*np.sin(2*lon+coarse*3)+coarse*2)
    grain=(fine-.5)*.13+(granules-.5)*.07
    if family=="cobalt-undertow":
        canal=np.sin(2*lon-2.3*np.sin(2*lat)+1.05*coarse)
        ridge=np.exp(-((canal-.12)/.19)**2)
        heat=.31+.28*coarse+.16*ripple+grain+.32*ridge-.24*np.exp(-((canal+.3)/.19)**2)
        hotspot=np.exp(-((x-.68)**2+(y-.33)**2+(z-.64)**2)/.100)
        satellite=np.exp(-((x+.78)**2+(y+.39)**2+(z+.46)**2)/.072)
        heat+=(.33*hotspot+.23*satellite)*(.67+.33*np.cos(17*lat+2.6*coarse))
        heat+=.085*np.exp(-(folds/.065)**2)*coarse
        radius=1+.018*ripple+.02*ridge
        colors=[(3,9,34),(8,21,71),(12,45,116),(18,91,181),(30,161,223),(107,224,251),(226,250,255)]
    else:
        # The five curled channels grow narrow at their upper ends, visibly
        # joining the five rotating sails of the native corona.
        twist=5*lon+2.4*np.sin(lat*2.0)+1.4*coarse
        seam=np.exp(-(np.sin(twist*.5)/.24)**2)
        heat=.23+.33*coarse+.10*ripple+grain+.40*seam+.10*np.sin(twist)
        patch=np.exp(-((x+.33)**2+(y-.42)**2+(z-.83)**2)/.17)
        fork=np.minimum(abs(x+.33-(y-.42)*.73),abs(x+.33+(y-.42)*.62))
        heat+=.40*patch*np.exp(-(fork/.095)**2)+.07*np.exp(-(folds/.058)**2)
        radius=1+.029*seam+.016*ripple
        colors=[(4,24,17),(8,45,27),(12,78,38),(27,119,40),(87,171,41),(176,223,63),(239,255,174)]
    heat+=.09*np.maximum(sz,0)-.08*(1-np.clip(sz,0,1))**2
    rgb=spectrum(heat,[0,.18,.34,.49,.67,.84,1.],colors)
    rim=.23*(1-np.clip(sz,0,1))**3
    rgb=rgb*(1-rim[:,None])+np.array(PALETTES[family][1])*rim[:,None]
    return np.column_stack([sx,sy,sz])*radius[:,None],faces,rgb


def sample_motion(folder, family, kind, tick):
    # Front-load the three radial impacts. Both endpoints still use the matching
    # native pose, and adjacent samples interpolate identical native IDs.
    phase=tick/PERIOD
    sample=float(tick)
    if kind=="impact" and family in ("shear-star","fractured-helios","viridian-thorn"):
        sample+=PERIOD*.49*math.sin(math.pi*phase)*(1-phase)**1.5
    low=min(int(sample),PERIOD)
    fraction=sample-low
    with np.load(folder/f"{low:03}.npz") as state:
        data={k:state[k] for k in state.files}
    if fraction>1e-6 and low<PERIOD:
        with np.load(folder/f"{low+1:03}.npz") as following:
            data={k:v+(following[k]-v)*fraction for k,v in data.items()}
    return data


def particle_mesh(data, family, kind, tick):
    # All particles with a visible native radius get one camera-facing streak.
    # The long axis follows the native velocity. Distinct edge colors shape a
    # fine tail and a hot head without runtime particle objects in Factorio.
    if kind=="impact" and tick%PERIOD==0:
        return None
    use=data["radius"]>.00025
    pos=data["xyz"][use]
    if not len(pos):
        return None
    phase=(tick%PERIOD)/PERIOD
    ids=np.flatnonzero(use).astype(np.uint32)
    seed=ids*2654435761
    scatter=((seed>>8) % 1021).astype(np.float32)/1021.
    peripheral=seed%31<3
    # Expose a sparse population of individual grains outside the bulk plasma.
    # Their paths follow the native field, with stronger drift in the thin gas.
    drift=pos[peripheral,:2].copy()
    radial=np.linalg.norm(drift,axis=1,keepdims=True)
    drift/=np.maximum(radial,.15)
    gain=(.12+.48*scatter[peripheral,None])*np.clip(radial,0,1)
    if kind=="impact":
        gain*=.7+.6*math.sin(math.pi*phase)
    pos[peripheral,:2]+=drift*gain
    if kind=="impact":
        # Roll off the most distant grains before the camera margin.
        xy=pos[:,:2]
        excess=np.maximum(abs(xy)-1.96,0)
        xy[:]=np.sign(xy)*(np.minimum(abs(xy),1.96)+.42*np.tanh(excess/.42))
    elif np.any(peripheral):
        xy=pos[peripheral,:2]
        excess=np.maximum(abs(xy)-1.70,0)
        pos[peripheral,:2]=np.sign(xy)*(np.minimum(abs(xy),1.70)+.23*np.tanh(excess/.23))
    v=data["velocity"][use,:2]
    speed=np.linalg.norm(v,axis=1)
    axis=np.zeros_like(pos)
    axis[:,:2]=v/np.maximum(speed[:,None],1e-6)
    axis[speed<1e-6,0]=1
    side=np.column_stack([-axis[:,1],axis[:,0],np.zeros(len(pos))])
    radius=data["radius"][use,None]
    radius[peripheral]*=(.65+.60*scatter[peripheral,None])
    tail=radius*(1.15+np.clip(speed[:,None]*.099,0,2.9))
    tail[peripheral]*=2.1
    verts=np.stack([pos+axis*radius,pos+side*radius*.82,pos-axis*tail,pos-side*radius*.82],axis=1)
    faces=np.arange(len(pos)*4,dtype=np.int32).reshape(-1,4)
    rgb=data["rgb"][use]
    bright=peripheral & (scatter>.68)
    rgb[bright]=.65*rgb[bright]+.35*np.array(PALETTES[family][2])
    colors=np.stack([np.minimum(1.,rgb*1.19),rgb*.87,rgb*.57,rgb*.91],axis=1)
    return verts.reshape(-1,3),faces,colors.reshape(-1,3)


def main():
    import bpy
    import render

    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--asset",choices=ASSETS,required=True)
    render.render_quality.add_quality_arguments(parser)
    render.render_resources.add_resource_arguments(parser)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert args.quality=="final"
    asset=args.asset
    family, kind=asset.rsplit("-",1)
    root=args.root.resolve()
    native=root/"native"
    proof=json.loads((native/"complete.json").read_text())
    assert proof["count_by_asset"][asset]==population(asset)
    output=root/"render"/asset
    output.mkdir(parents=True,exist_ok=True)
    cell=128 if kind=="flight" else 256
    pitch=4.55 if kind=="flight" else 5.15
    scene,transform=render.camera_scene(asset)
    resources=render.render_resources.configure_render_resources(args,scene)
    assert resources["cycles_device"]["scene_device"]=="GPU"
    mat=render.material()
    grid=sphere_grid() if kind=="flight" else None
    report={"asset":asset,"cell":cell,"source":str(native/asset),"pitch":pitch,"resources":resources,"strips":[]}
    for start in range(0,PERIOD+1,16):
        length=min(16,PERIOD+1-start)
        meshes=[]
        for local in range(length):
            tick=start+local
            offset=(local-(length-1)/2)*pitch
            if grid is not None:
                verts,faces,rgb=photosphere(grid,family,tick)
                verts[:,0]+=offset
                meshes.append(render.mesh_object(scene,f"Surface {tick}",verts,faces,rgb,mat))
            data=sample_motion(native/asset,family,kind,tick)
            geo=particle_mesh(data,family,kind,tick)
            if geo is not None:
                verts,faces,rgb=geo
                verts[:,0]+=offset
                meshes.append(render.mesh_object(scene,f"NeXus grains {tick}",verts,faces,rgb,mat))
        for obj in meshes:
            obj.matrix_world=transform
        scene.camera.data.ortho_scale=pitch*length
        args.render_quality=render.render_quality.configure_quality(args,scene,cell*length,cell)
        path=output/f"strip-{start:03}.png"
        began=time.monotonic()
        render.render_quality.render_still(args,path)
        report["strips"].append({"start":start,"length":length,"seconds":time.monotonic()-began,
                                 "sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
        report["quality"]=args.render_quality
        (output/"render.json").write_text(json.dumps(report,indent=2))
        for obj in meshes:
            mesh=obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.meshes.remove(mesh)


if __name__=="__main__":
    main()
