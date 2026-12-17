"""Preserve every source mesh and prepare grounded, looping organic derivatives.

Paid GLBs remain immutable. The first supported family is the root pilot; mobile
gaits and kit assembly require explicit family preparation, never generic spin.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry_review import components

ROOT = Path(__file__).resolve().parents[4]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
parser.add_argument("--asset", choices=("root", "node", "siphon", "brood-loom", "furnace", "scavenger", "carrier"), required=True)
parser.add_argument("--static", action="store_true")
parser.add_argument("--clay", action="store_true", help="Neutral matte preview material; keep paid source unchanged")
parser.add_argument("--palette", choices=("source", "mineral"), default="source")
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
footprint = {"root":5, "node":2, "siphon":3, "brood-loom":5, "furnace":4, "scavenger":1, "carrier":2}[args.asset]
mobile = args.asset in ("scavenger", "carrier")
assert not mobile or args.static, "Mobile source review is static until a reviewed limb-specific gait is authored"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.import_scene.gltf(filepath=str(args.source.resolve()))
meshes = sorted([obj for obj in bpy.data.objects if obj.type == "MESH"], key=lambda obj: obj.name)
assert meshes, "Source contains no meshes"
points = [obj.matrix_world @ vertex.co for obj in meshes for vertex in obj.data.vertices]
low = Vector(tuple(min(p[a] for p in points) for a in range(3)))
high = Vector(tuple(max(p[a] for p in points) for a in range(3)))
center = (low+high)/2
scale = (footprint-(0.15*footprint if mobile else 0.4))/max(high.x-low.x, high.y-low.y)
height = (high.z-low.z)*scale
assert height < footprint*0.8, "Upright source fails grounded-family proportions; review instead of flattening"
inventory = []
prepared_materials = set()
for index, obj in enumerate(meshes):
    original_name = obj.name
    transform = obj.matrix_world.copy()
    obj.parent = None
    obj.data.transform(transform)
    obj.matrix_world = Matrix.Identity(4)
    obj.name = f"geo_organic_{args.asset}_{index:02d}"
    for vertex in obj.data.vertices:
        vertex.co = Vector(((vertex.co.x-center.x)*scale,
            (vertex.co.y-center.y)*scale, (vertex.co.z-low.z)*scale))
    inventory.append({"source_name": original_name, "object": obj.name,
        "vertices": len(obj.data.vertices), "polygons": len(obj.data.polygons),
        "role": "retained source mesh; component support requires visual review",
        "components": [{k:v for k,v in part.items() if k != "indices"} for part in components(obj)]})
    if args.clay:
        clay = bpy.data.materials.get("Bloom review clay") or bpy.data.materials.new("Bloom review clay")
        clay.use_nodes = True
        shader = clay.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (0.22,0.22,0.22,1)
        shader.inputs["Roughness"].default_value = 0.82
        obj.data.materials.clear(); obj.data.materials.append(clay)
        for face in obj.data.polygons: face.material_index = 0
    if args.palette == "mineral":
        for material in obj.data.materials:
            if material in prepared_materials:
                continue
            prepared_materials.add(material)
            nodes, links = material.node_tree.nodes, material.node_tree.links
            shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
            color = shader.inputs["Base Color"]
            original = color.links[0].from_socket if color.links else None
            detail = nodes.new("ShaderNodeRGBToBW")
            if original:
                links.new(original, detail.inputs[0])
            else:
                detail.inputs[0].default_value = color.default_value
            gain = nodes.new("ShaderNodeMath"); gain.operation = "MULTIPLY_ADD"
            gain.inputs[1].default_value = 0.6; gain.inputs[2].default_value = 0.45
            links.new(detail.outputs[0], gain.inputs[0])
            coordinates = nodes.new("ShaderNodeTexCoord")
            xyz = nodes.new("ShaderNodeSeparateXYZ")
            links.new(coordinates.outputs["Object"], xyz.inputs[0])
            height_fraction = nodes.new("ShaderNodeMath"); height_fraction.operation = "DIVIDE"
            height_fraction.inputs[1].default_value = height
            links.new(xyz.outputs["Z"], height_fraction.inputs[0])
            palette = nodes.new("ShaderNodeValToRGB")
            stops = [(0,(0.055,0.050,0.065,1)), (0.40,(0.22,0.13,0.055,1)),
                (0.68,(0.095,0.085,0.115,1)), (1,(0.32,0.29,0.26,1))]
            for element in list(palette.color_ramp.elements)[1:]:
                palette.color_ramp.elements.remove(element)
            for index,(position,tint) in enumerate(stops):
                element = palette.color_ramp.elements[0] if index == 0 else palette.color_ramp.elements.new(position)
                element.position, element.color = position, tint
            links.new(height_fraction.outputs[0], palette.inputs[0])
            multiply = nodes.new("ShaderNodeMixRGB"); multiply.blend_type = "MULTIPLY"
            multiply.inputs[0].default_value = 1
            links.new(palette.outputs[0], multiply.inputs[1]); links.new(gain.outputs[0], multiply.inputs[2])
            links.new(multiply.outputs[0], color)
            for key,value in (("Metallic",0.03),("Roughness",0.82)):
                for link in list(shader.inputs[key].links): links.remove(link)
                shader.inputs[key].default_value = value
overlays = []
if args.asset == "furnace" and not args.clay:
    bpy.context.view_layer.update()
    trees=[BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get()) for obj in meshes]
    points=[]
    for index in range(25):
        angle=math.pi*index/24
        # Measured retained rim: x +/-0.332, z 1.303..1.925, front y<-1.30.
        origin=Vector((.305*math.cos(angle),-footprint,1.61+.305*math.sin(angle)))
        hits=[tree.ray_cast(origin,Vector((0,1,0))) for tree in trees]
        candidates=[hit for hit in hits if hit[0] is not None and hit[0].y< -1.20]
        assert candidates,"Thermal lip missed the measured throat rim"
        location,normal,_,_=min(candidates,key=lambda hit:hit[3])
        points.append(location+normal*.008)
    segments=[[]]
    for point in points:
        if segments[-1] and (point-segments[-1][-1]).length>=.35:segments.append([])
        segments[-1].append(point)
    segments=[segment for segment in segments if len(segment)>1]
    assert sum(map(len,segments))>=8,"Insufficient supported thermal lip"
    curve=bpy.data.curves.new("Furnace thermal lip","CURVE");curve.dimensions="3D"
    curve.bevel_depth=.025;curve.bevel_resolution=3
    for segment in segments:
        spline=curve.splines.new("POLY");spline.points.add(len(segment)-1)
        for point,co in zip(spline.points,segment):point.co=(*co,1)
    obj=bpy.data.objects.new("geo_glow_furnace_thermal_lip",curve);bpy.context.scene.collection.objects.link(obj)
    material=bpy.data.materials.new("Furnace contained amber heat");material.use_nodes=True
    shader=material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(.28,.075,.018,1)
    shader.inputs["Emission Color"].default_value=(.65,.16,.025,1)
    shader.inputs["Emission Strength"].default_value=.9;curve.materials.append(material)
    bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.object.convert(target="MESH");overlays.append(bpy.context.object)
    inventory.append({"object":obj.name,"role":"surface-seated thermal mouth lip",
        "support":"Front ray intersections offset .008 with .025 tube radius; gaps >=.35 are separate segments, never bridged; source-aligned pressure deformation"})
if args.asset == "scavenger" and not args.clay:
    # A small dorsal scar keeps the mobile body locatable on dark pavement.
    # It follows the shell surface and the same mobile pose keys, not a halo.
    bpy.context.view_layer.update()
    trees=[BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get()) for obj in meshes]
    material=bpy.data.materials.new("Scavenger dorsal pressure seam");material.use_nodes=True
    shader=material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(0.21,0.12,0.25,1)
    shader.inputs["Emission Color"].default_value=(0.30,0.12,0.38,1)
    shader.inputs["Emission Strength"].default_value=0.8
    for side in (1,):
        points=[]
        for index in range(13):
            t=index/12
            start=Vector((.015*math.sin(math.pi*t),.060+.140*t,height+1))
            hits=[tree.ray_cast(start,Vector((0,0,-1))) for tree in trees]
            location,normal,_,_=min((hit for hit in hits if hit[0] is not None),key=lambda hit:hit[3])
            points.append(location+normal*0.003)
        assert all((a-b).length<0.10 for a,b in zip(points,points[1:])),"Seam crosses a shell gap"
        curve=bpy.data.curves.new("Scavenger surface seam","CURVE");curve.dimensions="3D"
        curve.bevel_depth=0.010;curve.bevel_resolution=3
        spline=curve.splines.new("POLY");spline.points.add(len(points)-1)
        for point,co in zip(spline.points,points):point.co=(*co,1)
        obj=bpy.data.objects.new("geo_glow_scavenger_seam_"+str(side),curve)
        bpy.context.scene.collection.objects.link(obj);curve.materials.append(material)
        bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
        bpy.ops.object.convert(target="MESH");obj=bpy.context.object;overlays.append(obj)
        inventory.append({"object":obj.name,"role":"dorsal identification seam",
            "support":"Source raycast offset 0.003; tube radius 0.010 tile, same pose deformation as body"})
if args.asset == "carrier" and not args.clay:
    # The retained rear armor is one volume. Paired protected sacs give the
    # carrier its declared resource silhouette without another paid source.
    bpy.context.view_layer.update()
    trees=[BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get()) for obj in meshes]
    material=bpy.data.materials.new("Carrier protected ochre sacs");material.use_nodes=True
    shader=material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(0.18,0.105,0.045,1)
    shader.inputs["Roughness"].default_value=0.82
    noise=material.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=22;noise.inputs["Detail"].default_value=4
    colors=material.node_tree.nodes.new("ShaderNodeValToRGB")
    colors.color_ramp.elements[0].color=(0.065,0.035,0.015,1)
    colors.color_ramp.elements[1].color=(0.18,0.105,0.045,1)
    bump=material.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=0.45;bump.inputs["Distance"].default_value=0.03
    material.node_tree.links.new(noise.outputs["Fac"],colors.inputs[0])
    material.node_tree.links.new(colors.outputs[0],shader.inputs["Base Color"])
    material.node_tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
    material.node_tree.links.new(bump.outputs["Normal"],shader.inputs["Normal"])
    for side in (-1,1):
        origin=Vector((side*0.25,0.16,height+1))
        hits=[tree.ray_cast(origin,Vector((0,0,-1))) for tree in trees]
        location,normal,_,_=min((hit for hit in hits if hit[0] is not None),key=lambda hit:hit[3])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=location-Vector((0,0,0.025)))
        obj=bpy.context.object;obj.name="geo_organic_carrier_resource_sac_"+str(side)
        obj.scale=(0.20,0.37,0.13)
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
        obj.data.materials.append(material)
        for face in obj.data.polygons:face.use_smooth=True
        overlays.append(obj)
        inventory.append({"object":obj.name,"role":"protected rear resource sac",
            "support":"Ellipsoid seated 0.025 tile below raycast rear-armor surface",
            "attachment":list(location),"vertices":len(obj.data.vertices)})
if args.asset == "siphon" and not args.clay:
    # The paid source supplies a supported iron manifold but no muscular arches.
    # Seat each local derivative end on its actual surface, not a guessed socket.
    bpy.context.view_layer.update()
    trees=[BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get()) for obj in meshes]
    tissue=bpy.data.materials.new("Siphon folded muscle");tissue.use_nodes=True
    shader=tissue.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(0.14,0.085,0.035,1)
    shader.inputs["Roughness"].default_value=0.78
    noise=tissue.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=18;noise.inputs["Detail"].default_value=3
    bump=tissue.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=0.30;bump.inputs["Distance"].default_value=0.025
    tissue.node_tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
    tissue.node_tree.links.new(bump.outputs["Normal"],shader.inputs["Normal"])
    for side in (-1,1):
        ends=[]
        for y,z in ((-0.55,height*0.38),(0.40,height*0.57)):
            candidates=[tree.find_nearest(Vector((side*0.45,y,z))) for tree in trees]
            location,normal,_,distance=min((hit for hit in candidates if hit[0] is not None),key=lambda hit:hit[3])
            ends.append(location-normal*0.04)
        curve=bpy.data.curves.new("Attached muscle arch","CURVE");curve.dimensions="3D"
        curve.resolution_u=16;curve.bevel_depth=0.13;curve.bevel_resolution=4
        spline=curve.splines.new("BEZIER");spline.bezier_points.add(3)
        points=[ends[0],Vector((side*0.78,-0.30,height*0.80)),
            Vector((side*0.75,0.18,height*(0.91 if side>0 else 0.85))),ends[1]]
        for point,co in zip(spline.bezier_points,points):
            point.co=co;point.handle_left_type="AUTO";point.handle_right_type="AUTO"
        obj=bpy.data.objects.new("geo_organic_siphon_muscle_"+str(side),curve)
        bpy.context.scene.collection.objects.link(obj);curve.materials.append(tissue)
        bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
        bpy.ops.object.convert(target="MESH");obj=bpy.context.object
        overlays.append(obj)
        inventory.append({"object":obj.name,"role":"attached muscular circulation loop",
            "support":"Both ends embedded 0.04 tile into nearest source surface; radius 0.13 tile",
            "endpoints":[list(point) for point in ends],"vertices":len(obj.data.vertices)})
if args.asset == "node" and not args.clay:
    bpy.context.view_layer.update()
    trees=[BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get()) for obj in meshes]
    vertices=[]
    for index in range(25):
        angle=math.tau*(index%24)/24
        start=Vector((0.10*math.cos(angle),0.10*math.sin(angle),height+1))
        candidates=[tree.ray_cast(start,Vector((0,0,-1))) for tree in trees]
        location,normal,_,_=min((hit for hit in candidates if hit[0] is not None),key=lambda hit:hit[3])
        vertices.append(location+normal*0.004)
    curve=bpy.data.curves.new("Node luminous pore","CURVE");curve.dimensions="3D"
    curve.bevel_depth=0.014;curve.bevel_resolution=3
    spline=curve.splines.new("POLY");spline.points.add(len(vertices)-1)
    for point,co in zip(spline.points,vertices):point.co=(*co,1)
    pore=bpy.data.objects.new("geo_glow_node_pore",curve);bpy.context.scene.collection.objects.link(pore)
    material=bpy.data.materials.new("Node muted violet pore");material.use_nodes=True
    shader=material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(0.15,0.055,0.21,1)
    shader.inputs["Emission Color"].default_value=(0.28,0.08,0.36,1)
    shader.inputs["Emission Strength"].default_value=0.7
    curve.materials.append(material)
    bpy.ops.object.select_all(action="DESELECT");pore.select_set(True);bpy.context.view_layer.objects.active=pore
    bpy.ops.object.convert(target="MESH");pore=bpy.context.object;overlays.append(pore)
    inventory.append({"object":pore.name,"role":"surface-attached luminous pore",
        "support":"Raycast against actual cap; offset 0.004, tube radius 0.014 tile"})
if args.palette == "mineral" and args.asset == "root":
    # Trace short luminous seams onto the actual source surface. Avoid bridging
    # gaps between lobes; the narrow tubes intersect their receiving surface.
    bpy.context.view_layer.update()
    trees = [BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get()) for obj in meshes]
    vertices, faces = [], []
    for angle in (0.45,2.65,4.85):
        previous = None
        for step in range(13):
            radius = 0.35+step*0.09
            start = Vector((radius*math.cos(angle),radius*math.sin(angle),height+1))
            hits = [tree.ray_cast(start,Vector((0,0,-1))) for tree in trees]
            hits = [hit for hit in hits if hit[0] is not None]
            if not hits:
                previous = None; continue
            location,normal,_,_ = min(hits,key=lambda hit:hit[3])
            point = location+normal*0.005
            if previous is not None and (point-previous).length < 0.20:
                axis=(point-previous).normalized()
                side=axis.cross(Vector((0,0,1))).normalized()
                if side.length < 0.1: side=Vector((1,0,0))
                up=axis.cross(side).normalized()
                first=len(vertices)
                for center_point in (previous,point):
                    for index in range(8):
                        a=index*math.tau/8
                        vertices.append(center_point+0.014*(side*math.cos(a)+up*math.sin(a)))
                for index in range(8):
                    faces.append((first+index,first+(index+1)%8,first+8+(index+1)%8,first+8+index))
            previous=point
    assert vertices, "Pressure seams did not find the source surface"
    mesh=bpy.data.meshes.new("Root pressure seam surface");mesh.from_pydata(vertices,[],faces);mesh.update()
    vein=bpy.data.objects.new("geo_glow_root_pressure_seams",mesh);bpy.context.scene.collection.objects.link(vein)
    material=bpy.data.materials.new("Muted mantle violet");material.use_nodes=True
    shader=material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(0.19,0.07,0.24,1)
    shader.inputs["Roughness"].default_value=0.75
    shader.inputs["Emission Color"].default_value=(0.28,0.08,0.36,1)
    shader.inputs["Emission Strength"].default_value=0.5
    vein.data.materials.append(material)
    overlays.append(vein)
    inventory.append({"object":vein.name,"role":"surface-attached emissive seam",
        "support":"Source ray intersections, 0.005 offset with 0.014 radius; no segment spans over 0.20 tile",
        "vertices":len(vertices),"polygons":len(faces)})

if not args.static:
    for obj in meshes+overlays:
        obj.shape_key_add(name="Rest")
        breath = obj.shape_key_add(name="Pressure chamber")
        for vertex in breath.data:
            p = vertex.co.copy()
            ground_weight = min(1, max(0, p.z/max(0.12, height*0.35)))
            chamber_weight = math.exp(-3*(p.x*p.x+p.y*p.y)/(footprint*0.5)**2)
            weight = ground_weight*chamber_weight
            vertex.co.x += p.x*0.045*weight
            vertex.co.y += p.y*0.045*weight
            vertex.co.z += height*0.035*weight
        breath.driver_add("value").driver.expression = "0.5-0.5*cos(2*pi*((frame-1)%32)/32)"
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 128
scene.frame_set(1)
args.output.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
record = {"asset": args.asset, "source": str(args.source),
    "source_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest(),
    "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "source_bounds": [list(low), list(high)], "uniform_scale": scale,
    "height": height, "footprint": [footprint, footprint], "imported_meshes": inventory,
    "omitted_meshes": [], "animation_frames": 1 if args.static else 32,
    "palette": "diagnostic clay" if args.clay else args.palette,
    "material_remap": "Preserved texture luminance/normal detail; local-height mineral palette" if args.palette == "mineral" else "source PBR unless diagnostic clay",
    "motion": "Ground-anchored central pressure pulse" if not args.static else "preview only",
    "ownership_mask": "not applicable: hostile organism retains authored palette",
    "review_status": "pending actual model, sprite and complete-cycle review"}
args.output.with_suffix(".json").write_text(json.dumps(record, indent=2)+"\n", encoding="utf-8")
print(json.dumps({"meshes": len(meshes), "height": height, "output": str(args.output)}))
