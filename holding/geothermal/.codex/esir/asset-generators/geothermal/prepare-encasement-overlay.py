"""Build a separate translucent cocoon layer; original machines remain native."""
import argparse
import json
import math
from pathlib import Path
import sys
import bpy

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output",type=Path,required=True)
parser.add_argument("--sizes",type=float,nargs="+",default=[3])
parser.add_argument("--animation-frames",type=int,choices=(1,32),default=1)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
records=[]

def material(name,color,opacity=1,front_only=False):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    shader=nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*color,1)
    shader.inputs["Roughness"].default_value=.72
    noise=nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=20
    bump=nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.15;bump.inputs["Distance"].default_value=.025
    links.new(noise.outputs["Fac"],bump.inputs["Height"]);links.new(bump.outputs["Normal"],shader.inputs["Normal"])
    if opacity<1:
        clear=nodes.new("ShaderNodeBsdfTransparent");mix=nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value=opacity
        if front_only:
            geometry=nodes.new("ShaderNodeNewGeometry")
            front=nodes.new("ShaderNodeMath");front.operation="SUBTRACT";front.inputs[0].default_value=1
            amount=nodes.new("ShaderNodeMath");amount.operation="MULTIPLY";amount.inputs[1].default_value=opacity
            links.new(geometry.outputs["Backfacing"],front.inputs[1])
            links.new(front.outputs[0],amount.inputs[0]);links.new(amount.outputs[0],mix.inputs[0])
        links.new(clear.outputs[0],mix.inputs[1]);links.new(shader.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],nodes.get("Material Output").inputs["Surface"])
    return mat

tissue=material("Mineral ochre tendon",(.12,.075,.045),.88)

def tube(name,points,radius,phase):
    curve=bpy.data.curves.new(name,"CURVE");curve.dimensions="3D"
    curve.bevel_depth=radius;curve.bevel_resolution=4
    spline=curve.splines.new("POLY");spline.points.add(len(points)-1)
    for index,(point,position) in enumerate(zip(spline.points,points)):
        t=index/(len(points)-1);point.co=(*position,1)
        point.radius=.45+.4*math.sin(math.pi*t)+.1*math.sin(5*math.pi*t+phase)*math.sin(math.pi*t)
    obj=bpy.data.objects.new(name,curve);bpy.context.scene.collection.objects.link(obj)
    curve.materials.append(tissue)
    bpy.ops.object.select_all(action="DESELECT");bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    bpy.ops.object.convert(target="MESH");obj.select_set(False)
    return obj

def visibility(obj,group,stage,size,kind):
    state=group*4+stage-1
    obj.driver_add("hide_render").driver.expression=f"floor((frame-1)/{args.animation_frames}) != {state}"
    if args.animation_frames>1:
        obj.shape_key_add(name="Basis")
        breath=obj.shape_key_add(name="Seated tissue pulse")
        for point in breath.data:
            # Preserve the grounded seam while the upper tissue flexes. This
            # repeats within a stage; irreversible coverage is countdown-owned.
            weight=max(0,min(1,(point.co.z-size*.06)/max(.1,size*.45)))
            point.co.z+=min(.07,size*.012)*weight
            point.co.x*=1-.012*weight;point.co.y*=1-.012*weight
        breath.driver_add("value").driver.expression="0.5-0.5*cos(2*pi*((frame-1)%32)/32)"
    records.append({"object":obj.name,"size":size,"stage":stage,"role":kind,
        "support":"Tendon endpoints meet the grounded kit; membrane is an intentional translucent status envelope"})

for group,size in enumerate(args.sizes):
    height=min(2.4,size*.5+.3);reach=size*.62
    for stage,opacity in enumerate((.12,.18,.24,.30),1):
        paths=[]
        for index,angle in enumerate((math.pi/4,3*math.pi/4,0,math.pi/2)[:min(4,stage+1)]):
            points=[]
            for step in range(49):
                t=step/48;radius=reach*math.cos(math.pi*t)
                lateral=size*.07*math.sin(math.pi*t)*math.sin(2*math.pi*t+index*1.7)
                z=size*.018+height*(.90,.96,.84,.92)[index]*math.sin(math.pi*t)*(1+.035*math.sin(3*math.pi*t+index))
                points.append((radius*math.cos(angle)-lateral*math.sin(angle),
                    radius*math.sin(angle)+lateral*math.cos(angle),z))
            paths.append(points)
            obj=tube(f"geo_upper_tendon_{group}_{stage}_{index}",points,min(.16,size*.035),index)
            visibility(obj,group,stage,size,"supported upper tendon")
        if stage==4:
            # Later branching changes the final silhouette. Both junctions start
            # on existing tendons and terminate on existing ground-ring anchors.
            for index,(path,point_index,angle) in enumerate(((0,17,0),(1,31,math.pi))):
                start_point=paths[path][point_index];end=(reach*math.cos(angle),reach*math.sin(angle),size*.018)
                points=[]
                for step in range(33):
                    t=step/32
                    points.append(tuple(start_point[axis]*(1-t)+end[axis]*t+
                        (size*.035*math.sin(math.pi*t) if axis==2 else 0) for axis in range(3)))
                obj=tube(f"geo_upper_branch_{group}_{stage}_{index}",points,min(.10,size*.022),index+.5)
                visibility(obj,group,stage,size,"secondary tendon joined to parent and ground ring")
        # Open top and progressively taller skirt preserve inspection windows.
        vertices=[];faces=[];segments=48;rings=12
        start=.90-stage*.13
        for ring in range(rings+1):
            theta=start+(math.pi/2-start)*ring/rings
            for index in range(segments):
                angle=index*2*math.pi/segments
                radius=size*.48*math.sin(theta)*(1+.015*math.sin(6*angle))
                vertices.append((radius*math.cos(angle),radius*math.sin(angle),height*.86*math.cos(theta)+.02))
        for ring in range(rings):
            for index in range(segments):
                a=ring*segments+index;b=ring*segments+(index+1)%segments
                faces.append((a,a+segments,b+segments,b))
        mesh=bpy.data.meshes.new("Translucent cocoon skirt");mesh.from_pydata(vertices,[],faces);mesh.update()
        obj=bpy.data.objects.new(f"geo_upper_membrane_{group}_{stage}",mesh);bpy.context.scene.collection.objects.link(obj)
        # Cull the rear membrane optically: overlapping front/back surfaces
        # otherwise turn a nominal 30% layer into a 51% opaque final pixel.
        mesh.materials.append(material(f"Membrane opacity {opacity}",(.24,.18,.10),opacity,front_only=True))
        obj.visible_shadow=False
        for polygon in mesh.polygons:polygon.use_smooth=True
        visibility(obj,group,stage,size,"translucent membrane with open inspection centre")

bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=len(args.sizes)*4*args.animation_frames;bpy.context.scene.frame_set(1)
args.output.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
args.output.with_suffix(".json").write_text(json.dumps({"sizes":args.sizes,"stages":4,
    "animation_frames":args.animation_frames,"motion":"Closed seated pulse; native rescue stage owns cumulative coverage",
    "membrane_opacity":[.12,.18,.24,.30],"objects":records,
    "review":"Unverified local prototype; needs actual machinery composition"},indent=2)+"\n")
