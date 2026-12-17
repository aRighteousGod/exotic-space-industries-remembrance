"""Write or reopen one standalone Blender project for the reviewed 96 poses."""
import argparse
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import render


def pose_visibility(obj, visible_at):
    # Boolean keys give a portable mesh flipbook without scripts or drivers.
    keys = {1:visible_at!=1,visible_at:False}
    if visible_at>1:
        keys[visible_at-1]=True
    if visible_at<96:
        keys[visible_at+1]=True
    for frame,hidden in sorted(keys.items()):
        for prop in ("hide_render","hide_viewport"):
            setattr(obj,prop,hidden)
            obj.keyframe_insert(data_path=prop,frame=frame)


def build(args):
    before=list(bpy.data.scenes)
    scene, transform=render.camera_scene(args.variant)
    scene.frame_end=96
    scene.camera.data.ortho_scale=render.PITCH
    scene.sync_mode="FRAME_DROP"
    scene.cycles.device="GPU"
    render.render_resources.configure_cpu_budget(args,scene)
    render.render_quality.configure_quality(args,scene,128,128)
    surface=render.photosphere.sphere_grid()
    material=render.material()
    for tick in range(96):
        pair=render.pose_objects(scene,transform,surface,args.variant,tick,2,args.native,material)
        for obj in pair:
            pose_visibility(obj,tick+1)
            obj["source_frame"]=290+tick
    scene.frame_set(1)
    # This factory-startup process owns a private copy of the preset. Keep
    # only the new presentation scene in the exported editable project.
    for prior in before:
        bpy.data.scenes.remove(prior)
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.region_3d.view_perspective="CAMERA"
            space.shading.type="SOLID"
            space.shading.light="FLAT"
            space.shading.color_type="VERTEX"
            space.overlay.show_overlays=False
    scene["art_source"]="Native NeXus positions and splines, procedural photosphere. Optical halo is applied during PNG staging."
    bpy.data.orphans_purge(do_recursive=True)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    if args.out.exists():
        raise FileExistsError(args.out)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()),compress=True)


def verify(args):
    scene=bpy.context.scene
    assert scene.name==args.variant and scene.frame_end==96 and scene.render.fps==60
    counts=[]
    for frame in range(1,97):
        scene.frame_set(frame)
        visible=[o for o in scene.objects if o.type=="MESH" and not o.hide_render]
        assert len(visible)==2 and all(not o.hide_viewport and o["source_frame"]==289+frame for o in visible)
        assert all(o.data.color_attributes.get("Emission") and len(o.data.vertices)>0 for o in visible)
        counts.append(sum(len(o.data.vertices) for o in visible))
    args.out.write_text(json.dumps({"scene":scene.name,"clean_reopen":True,"verified_frames":96,
                           "visible_meshes_per_frame":2,"min_vertices":min(counts),
                           "max_vertices":max(counts),"fps":60},indent=2))


parser=argparse.ArgumentParser()
parser.add_argument("--variant",required=True,choices=render.NAMES)
parser.add_argument("--out",type=Path,required=True)
parser.add_argument("--native",type=Path)
parser.add_argument("--verify",action="store_true")
render.render_quality.add_quality_arguments(parser,default="final")
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
if args.verify:
    verify(args)
else:
    build(args)
