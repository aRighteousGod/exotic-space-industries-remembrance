"""Assemble retained kit pieces into open-centre, grounded rescue envelopes.

The original GLB and complete normalized kit stay untouched. Source UVs/materials
survive component separation. Each size has four cumulative static stages; no
stage replaces the machine or encodes a rescue duration.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry_review import components

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--input",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()))
bpy.context.preferences.filepaths.save_version=0
sources=[obj for obj in bpy.data.objects if obj.type=="MESH"]
pieces={};classification=[]
for source in sources:
    for component in components(source):
        low,high=Vector(component["min"]),Vector(component["max"])
        center=(low+high)/2
        if center.z>2:
            if center.x< -2.4:kind="large-collar"
            elif center.x< -1.7:kind="small-collar"
            elif center.x< .2:kind="branch"
            elif center.x<2.2:kind="flat-membrane"
            else:kind="disc"
        elif center.x< -2:kind="crust"
        elif center.x< .1:kind="fold-a"
        elif center.x<1.8:kind="fold-b"
        elif center.x<2.7:kind="shell-a"
        else:kind="shell-b"
        assert kind not in pieces,"Source layout changed: ambiguous kit classification"
        duplicate=source.copy();duplicate.data=source.data.copy();bpy.context.scene.collection.objects.link(duplicate)
        mesh=bmesh.new();mesh.from_mesh(duplicate.data)
        retained=set(component["indices"])
        bmesh.ops.delete(mesh,geom=[v for v in mesh.verts if v.index not in retained],context="VERTS")
        mesh.to_mesh(duplicate.data);mesh.free()
        # Source pieces lie in X/Z with a flat rear face. Turn that backing down
        # before placing them; the original layout's gaps are not installation gaps.
        for vertex in duplicate.data.vertices:
            vertex.co=Matrix.Rotation(math.pi/2,4,"X")@(vertex.co-center)
        pieces[kind]=duplicate
        # Keep source texture/normal detail while bringing each material family
        # into the dark tissue / ochre membrane / pale crust presentation palette.
        tint=(.055,.04,.07,1) if kind=="branch" else (.48,.43,.35,1) if kind.startswith("shell") else (.08,.07,.10,1) if kind=="crust" else (.15,.085,.035,1)
        for slot in duplicate.material_slots:
            if not slot.material:continue
            slot.material=slot.material.copy()
            nodes,links=slot.material.node_tree.nodes,slot.material.node_tree.links
            shader=next(node for node in nodes if node.type=="BSDF_PRINCIPLED")
            original=shader.inputs["Base Color"].links[0].from_socket if shader.inputs["Base Color"].links else None
            multiply=nodes.new("ShaderNodeMixRGB");multiply.blend_type="MULTIPLY";multiply.inputs[0].default_value=1
            multiply.inputs[2].default_value=tint
            if original:links.new(original,multiply.inputs[1])
            else:multiply.inputs[1].default_value=(.7,.7,.7,1)
            links.new(multiply.outputs[0],shader.inputs["Base Color"])
            for name,value in (("Roughness",.85),("Metallic",.02)):
                for link in list(shader.inputs[name].links):links.remove(link)
                shader.inputs[name].default_value=value
        classification.append({"kind":kind,"component_sha256":component["sha256"],"vertices":component["vertices"],
            "use":"retained source, intentionally unused" if kind=="disc" else "ground-backed envelope material"})
for source in sources:bpy.data.objects.remove(source,do_unlink=True)
assert set(pieces)=={"large-collar","small-collar","branch","flat-membrane","disc","crust","fold-a","fold-b","shell-a","shell-b"}
templates=list(pieces.values());assembly=[]

def place(kind,position,width,angle,stage,group):
    template=pieces[kind]
    obj=template.copy();obj.data=template.data.copy();bpy.context.scene.collection.objects.link(obj)
    obj.name=f"geo_encasement_{group}_{stage}_{kind}_{len(assembly)}"
    points=[v.co for v in obj.data.vertices]
    low=Vector([min(p[a] for p in points) for a in range(3)])
    high=Vector([max(p[a] for p in points) for a in range(3)])
    factor=width/max(high.x-low.x,high.y-low.y)
    rotation=Matrix.Rotation(angle,4,"Z")
    for vertex in obj.data.vertices:
        point=vertex.co.copy();point.z-=low.z
        point=rotation@(point*factor);point+=Vector((position[0],position[1],0.006))
        vertex.co=point
    # A stage is cumulative inside its own size band. Frames 1..4 small,
    # 5..8 medium, 9..12 large become native graphics variations.
    first=group*4+stage;last=group*4+4
    obj.driver_add("hide_render").driver.expression=f"not ({first} <= frame <= {last})"
    assembly.append({"object":obj.name,"piece":kind,"stage":stage,"size_band":group,
        "support":"Flat rear surface seated on ground at 0.006 tile; cumulative overlapping perimeter pieces",
        "width":width,"position":list(position)})
    if kind=="branch":
        # An attached outer root pore remains outside the later membrane width.
        # The small neutral-bright violet cue locates dark roots at night.
        tip=max((vertex.co.copy() for vertex in obj.data.vertices),key=lambda point:point.x*point.x+point.y*point.y)
        radius=width*.032
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=radius,
            location=tip-Vector((0,0,radius*.35)))
        pore=bpy.context.object;pore.name=f"geo_glow_encasement_root_{group}_{len(assembly)}"
        material=bpy.data.materials.get("Encasement root pore") or bpy.data.materials.new("Encasement root pore")
        material.use_nodes=True;shader=material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value=(.16,.075,.20,1)
        shader.inputs["Emission Color"].default_value=(.27,.12,.34,1);shader.inputs["Emission Strength"].default_value=.65
        pore.data.materials.append(material)
        pore.driver_add("hide_render").driver.expression=f"not ({first} <= frame <= {last})"
        assembly.append({"object":pore.name,"piece":"attached root pore","stage":stage,"size_band":group,
            "support":"Sphere intersects outermost root vertex by 35% radius","attachment":list(tip)})

def root_path(name,points,radius,group):
    curve=bpy.data.curves.new(name,"CURVE");curve.dimensions="3D"
    curve.bevel_depth=radius;curve.bevel_resolution=3;curve.resolution_u=12
    spline=curve.splines.new("POLY");spline.points.add(len(points)-1)
    for point,position in zip(spline.points,points):point.co=(*position,1)
    obj=bpy.data.objects.new(name,curve);bpy.context.scene.collection.objects.link(obj)
    material=bpy.data.materials.get("Connected mantle roots") or bpy.data.materials.new("Connected mantle roots")
    material.use_nodes=True;shader=material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(.085,.055,.095,1)
    shader.inputs["Roughness"].default_value=.8
    curve.materials.append(material)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    bpy.ops.object.convert(target="MESH");obj.select_set(False)
    obj.driver_add("hide_render").driver.expression=f"not ({group*4+1} <= frame <= {group*4+4})"
    assembly.append({"object":name,"piece":"connected ground root","stage":1,"size_band":group,
        "support":"Lower root surface intersects ground; radial roots enter beneath the machine footprint"})

for group,size in enumerate((2,3,5,9)):
    radius=size*.62
    # A continuous rooted perimeter links the imported pieces; inward branches
    # visibly disappear beneath the foundation instead of ending in open ground.
    points=[]
    for index in range(129):
        angle=index*2*math.pi/128
        reach=radius+size*.018*math.sin(8*angle)
        points.append((reach*math.cos(angle),reach*math.sin(angle),size*.018))
    bpy.ops.object.select_all(action="DESELECT")
    root_path(f"geo_encasement_root_network_{group}",points,size*.024,group)
    for corner in range(4):
        angle=math.pi/4+corner*math.pi/2
        position=(radius*math.cos(angle),radius*math.sin(angle))
        points=[]
        for index in range(17):
            reach=size*(.31+.31*index/16)
            bend=angle+.025*math.sin(index*math.pi/8)
            points.append((reach*math.cos(bend),reach*math.sin(bend),size*.018))
        root_path(f"geo_encasement_inward_root_{group}_{corner}",points,size*.026,group)
        place("branch",position,size*.46,angle,1,group)
        place(("fold-a","fold-b")[corner%2],position,size*.39,angle,2,group)
        place(("shell-a","shell-b")[corner%2],position,size*.44,angle,3,group)
        # The final crust grows along the perimeter. Keep the centre clear so
        # the native machinery remains identifiable through every rescue stage.
        midpoint=(radius*math.cos(angle+math.pi/4),radius*math.sin(angle+math.pi/4))
        place("crust",midpoint,size*.32,angle,4,group)
    # Additional collars/membrane meet already supported growth at opposite edges.
    place("small-collar",(0,-radius),size*.20,0,2,group)
    place("large-collar",(0,radius),size*.23,0,3,group)
    place("flat-membrane",(-radius,0),size*.30,math.pi/2,4,group)
for obj in templates:bpy.data.objects.remove(obj,do_unlink=True)
args.output.parent.mkdir(parents=True,exist_ok=True)
bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=16;bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
args.output.with_suffix(".json").write_text(json.dumps({"input":str(args.input),
    "input_sha256":hashlib.sha256(args.input.read_bytes()).hexdigest(),"components":classification,
    "assembly":assembly,"size_bands":[2,3,5,9],"stages":4,"footprint":[16,16],
    "review":"Requires all stages composed over actual machinery; no sprite/native acceptance claimed"},indent=2)+"\n")
