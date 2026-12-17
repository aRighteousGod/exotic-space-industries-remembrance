"""Ray-trace animated contact relief and its registered emission AOV in Cycles."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import render
from spectral_motion import TITLES

parser=argparse.ArgumentParser()
parser.add_argument("root",type=Path)
parser.add_argument("--family",choices=TITLES,required=True)
parser.add_argument("--pilot",action="store_true")
parser.add_argument("--check-scene",action="store_true")
parser.add_argument("--frames",type=int,nargs="+")
render.render_quality.add_quality_arguments(parser)
render.render_resources.add_resource_arguments(parser)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
assert args.quality=="final"
root=args.root.resolve()
folder=root/("pilot-maps" if args.pilot else "maps")/args.family
out=root/("pilot-renders" if args.pilot else "render")/args.family
out.mkdir(parents=True,exist_ok=True)
size=704 if args.pilot else 1760
scene,basis=render.camera_scene("Moving glass and registered heat")
scene.camera.data.ortho_scale=27.5
scene.render.use_persistent_data=True
scene.render.threads_mode="FIXED"
resources=render.render_resources.configure_render_resources(args,scene)
assert resources["cycles_device"]["scene_device"]=="GPU"
scene.world=bpy.data.worlds.new("Diffuse sky above the substrate")
scene.world.use_nodes=True
background=next(n for n in scene.world.node_tree.nodes if n.type=="BACKGROUND")
background.inputs["Color"].default_value=(.51,.59,.66,1)
background.inputs["Strength"].default_value=.46


def area_light(name,local,energy,width,height,color):
    data=bpy.data.lights.new(name,"AREA")
    data.shape="RECTANGLE"
    data.size=width;data.size_y=height;data.energy=energy;data.color=color
    lamp=bpy.data.objects.new(name,data);scene.collection.objects.link(lamp)
    lamp.location=basis @ Vector(local)
    lamp.rotation_euler=(-lamp.location).to_track_quat("-Z","Y").to_euler()


area_light("Broad upper-left softbox",(-12,11,15),3800,11,7,(1,.91,.78))
area_light("Cool grazing reflection",(7,10,5),1450,12,2,(.67,.83,1))
area_light("Long glass edge",(-8,-6,4),640,1.2,7,(.92,.95,1))
view=scene.view_layers[0]
for name,kind in (("GlassCoverage","VALUE"),("ScarHeat","VALUE"),("ScarTint","COLOR")):
    aov=view.aovs.add();aov.name=name;aov.type=kind

material=bpy.data.materials.new("Vitrified substrate with fractured skin")
material.use_nodes=True
tree=material.node_tree
tree.nodes.clear()
node=tree.nodes.new
link=tree.links.new
tex=node("ShaderNodeTexCoord")
body=node("ShaderNodeTexImage");body.interpolation="Linear";body.extension="CLIP"
heat=node("ShaderNodeTexImage");heat.interpolation="Linear";heat.extension="CLIP"
for texture in (body,heat):
    link(tex.outputs["UV"],texture.inputs["Vector"])
channels=node("ShaderNodeSeparateColor")
link(body.outputs["Color"],channels.inputs[0])
height,glass,rough=channels.outputs[:3]


def scalar(operation,a,b):
    n=node("ShaderNodeMath");n.operation=operation
    for x,input_ in zip((a,b),n.inputs):
        if isinstance(x,(float,int)):
            input_.default_value=x
        else:
            link(x,input_)
    return n.outputs[0]


def ramp(value,stops):
    n=node("ShaderNodeValToRGB")
    colors=n.color_ramp.elements
    colors.remove(colors[1])
    for i,(where,c) in enumerate(stops):
        e=colors[0] if i==0 else colors.new(where)
        e.position=where;e.color=(*c,1)
    link(value,n.inputs[0])
    return n.outputs[0]


micro=node("ShaderNodeTexNoise")
link(tex.outputs["UV"],micro.inputs["Vector"])
micro.inputs["Scale"].default_value=375;micro.inputs["Detail"].default_value=2.5
micro.inputs["Roughness"].default_value=.62
bump=node("ShaderNodeBump")
bump.inputs["Strength"].default_value=.53;bump.inputs["Distance"].default_value=.09
link(scalar("ADD",height,scalar("MULTIPLY",micro.outputs["Fac"],.08)),bump.inputs["Height"])
obsidian=node("ShaderNodeBsdfPrincipled")
link(ramp(scalar("ADD",scalar("MULTIPLY",glass,.79),scalar("MULTIPLY",micro.outputs["Fac"],.21)),
    [(0,(.008,.006,.005)),(.34,(.025,.021,.020)),(.65,(.032,.036,.038)),(1,(.040,.045,.049))]),
    obsidian.inputs["Base Color"])
link(rough,obsidian.inputs["Roughness"])
link(bump.outputs[0],obsidian.inputs["Normal"])
obsidian.inputs["IOR"].default_value=1.51
obsidian.inputs["Metallic"].default_value=.12
link(scalar("MULTIPLY",glass,.38),obsidian.inputs["Coat Weight"])
obsidian.inputs["Coat Roughness"].default_value=.21
link(bump.outputs[0],obsidian.inputs["Coat Normal"])
clear=node("ShaderNodeBsdfTransparent")
surface=node("ShaderNodeMixShader")
link(scalar("GREATER_THAN",body.outputs["Alpha"],.0001),surface.inputs[0])
link(clear.outputs[0],surface.inputs[1]);link(obsidian.outputs[0],surface.inputs[2])
output=node("ShaderNodeOutputMaterial");link(surface.outputs[0],output.inputs["Surface"])
palettes=[(1,.47,.12),(1,.31,.69),(1,.6,.13),(1,.27,.19),(.13,.66,1),(.52,.96,.20)]
rgb=palettes[list(TITLES).index(args.family)]
color=ramp(heat.outputs["Color"],[(0,tuple(v**2.2*.66 for v in rgb)),
      (.6,tuple(v**2.2 for v in rgb)),(1,tuple(.27+.73*v**1.8 for v in rgb))])
for name,socket,signal in (("GlassCoverage","Value",body.outputs["Alpha"]),
                           ("ScarHeat","Value",heat.outputs["Color"]),("ScarTint","Color",color)):
    n=node("ShaderNodeOutputAOV");n.aov_name=name;link(signal,n.inputs[socket])

# UV-aligned dense vertex relief supplies real silhouettes, normal changes and
# cast shading. Fine fractures use the same contact fields in the bump shader.
grid=177
y,x=np.mgrid[0:grid,0:grid]
uv=np.stack((x,y),axis=-1).reshape(-1,2).astype("f")/(grid-1)
coords=np.zeros((len(uv),3),dtype="f");coords[:,:2]=(uv-.5)*27.5
a=(y[:-1,:-1]*grid+x[:-1,:-1]).ravel()
faces=np.column_stack((a,a+1,a+grid+1,a+grid)).astype(np.int32)
mesh=bpy.data.meshes.new("Contact-height substrate mesh")
mesh.vertices.add(len(uv));mesh.vertices.foreach_set("co",coords.ravel())
mesh.loops.add(faces.size);mesh.loops.foreach_set("vertex_index",faces.ravel())
mesh.polygons.add(len(faces));mesh.polygons.foreach_set("loop_start",np.arange(0,faces.size,4,dtype=np.int32))
mesh.polygons.foreach_set("use_smooth",np.ones(len(faces),dtype=bool))
mesh.update(calc_edges=True)
uvmap=mesh.uv_layers.new(name="Footprint")
uvmap.data.foreach_set("uv",uv[faces.ravel()].ravel())
plate=bpy.data.objects.new("Animated contact relief",mesh)
scene.collection.objects.link(plate);plate.matrix_world=basis;mesh.materials.append(material)

comp=bpy.data.node_groups.new("Glass and glow master","CompositorNodeTree")
scene.compositing_node_group=comp
comp.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
main=comp.nodes.new("NodeGroupOutput")
layer=comp.nodes.new("CompositorNodeRLayers");layer.layer=view.name
bpy.context.view_layer.update()


def covered(image,alpha):
    n=comp.nodes.new("CompositorNodeSetAlpha")
    if hasattr(n,"mode"):
        n.mode="APPLY"
    else:
        n.inputs["Type"].default_value="Apply Mask"
    comp.links.new(layer.outputs[image],n.inputs["Image"])
    comp.links.new(layer.outputs[alpha],n.inputs["Alpha"])
    return n.outputs["Image"]


comp.links.new(covered("Image","GlassCoverage"),main.inputs["Image"])
fout=comp.nodes.new("CompositorNodeOutputFile")
fout.format.media_type="IMAGE";fout.file_output_items.new("RGBA","")
fout.format.file_format="PNG";fout.format.color_mode="RGBA"
fout.format.color_depth="16";fout.format.compression=12
fout.directory=str(out);fout.save_as_render=True
comp.links.new(covered("ScarTint","ScarHeat"),fout.inputs[0])
args.render_quality=render.render_quality.configure_quality(args,scene,size,size)
scene.render.image_settings.compression=12
if args.check_scene:
    print("Validated Cycles compositor and relief mesh:",len(mesh.vertices),[a.name for a in view.aovs],flush=True)
    sys.exit(0)
manifest=json.loads((folder/"maps.json").read_text())
frames=args.frames or [q["frame"] for q in manifest["frames"]]
clock=time.monotonic()
traced={}
reused={}
for frame in frames:
    base=out/f"glass-{frame:03}.png"
    glow=out/f"glow-{frame:03}.png"
    # Lights, camera, shader noise and sampling seed are fixed. The two source
    # maps fully determine the pose, including its vertex relief and AOVs.
    fingerprint=tuple(hashlib.sha256((folder/f"{k}-{frame:03}.png").read_bytes()).digest()
                      for k in ("glass","heat"))
    if base.exists() and glow.exists():
        traced.setdefault(fingerprint,frame)
        continue
    if fingerprint in traced:
        reference=traced[fingerprint]
        for kind,dest in (("glass",base),("glow",glow)):
            shutil.copyfile(out/f"{kind}-{reference:03}.png",dest)
        reused[frame]=reference
        continue
    scene.frame_set(frame)
    fout.file_name=glow.stem
    old=[]
    for texture,kind in ((body,"glass"),(heat,"heat")):
        if texture.image:
            old.append(texture.image)
        im=bpy.data.images.load(str(folder/f"{kind}-{frame:03}.png"),check_existing=False)
        im.alpha_mode="CHANNEL_PACKED";im.colorspace_settings.name="Non-Color"
        texture.image=im
    for old_image in old:
        bpy.data.images.remove(old_image)
    mw,mh=body.image.size
    pixels=np.empty(mw*mh*4,dtype="f");body.image.pixels.foreach_get(pixels)
    matrix=pixels.reshape(mh,mw,4)
    xi=np.minimum(mw-1,np.rint(uv[:,0]*(mw-1)).astype(int))
    yi=np.minimum(mh-1,np.rint(uv[:,1]*(mh-1)).astype(int))
    coords[:,2]=matrix[yi,xi,0]*.25
    mesh.vertices.foreach_set("co",coords.ravel());mesh.update()
    ys,xs=np.nonzero(matrix[:,:,3]>.001)
    # Trace only the occupied region, keeping full output dimensions.
    scene.render.use_border=True;scene.render.use_crop_to_border=False
    if len(xs):
        scene.render.border_min_x=max(0,(xs.min()-3)/mw);scene.render.border_max_x=min(1,(xs.max()+4)/mw)
        scene.render.border_min_y=max(0,(ys.min()-3)/mh);scene.render.border_max_y=min(1,(ys.max()+4)/mh)
    else:
        scene.render.border_min_x=.49;scene.render.border_max_x=.51
        scene.render.border_min_y=.49;scene.render.border_max_y=.51
    render.render_quality.render_still(args,base)
    if not glow.exists():
        raise RuntimeError(f"Compositor did not write {glow}; outputs {list(out.glob('*glow*'))[-3:]}")
    traced[fingerprint]=frame
    print(f"SCAR RENDER {args.family} {frame} elapsed {time.monotonic()-clock:.1f}",flush=True)
(out/"cycles.json").write_text(json.dumps({"profile":args.render_quality,"resources":resources,
    "family":args.family,"size":size,"poses":frames,"actual_relief_vertices":len(uv),"glow_aov":"ScarHeat",
    "identical_input_reuse":reused,"elapsed_seconds":time.monotonic()-clock},indent=2))
