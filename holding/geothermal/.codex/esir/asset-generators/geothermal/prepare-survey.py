"""Prepare the approved survey source for separate native animation passes.

The source mesh retains its UVs. Additive instrument geometry supplies a named
recording drum, ground probe and restrained amber status lamp. Native pipe
overlays own the external connector; the prepared body contains no fluid stub.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry_review import components, inventory

ROOT = Path(__file__).resolve().parents[4]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source", type=Path, default=ROOT/"output/meshy/geothermal/survey-station-textured.glb")
parser.add_argument("--output", type=Path, default=ROOT/"output/meshy/geothermal/survey-station/prepared.blend")
parser.add_argument("--dependencies", type=Path)
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
spec = importlib.util.spec_from_file_location("geothermal_preset_tools",
    ROOT/".codex/skills/meshy-blender-spritesheet/scripts/render_factorio_preset.py")
preset = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preset)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
objects = preset.import_model(args.source.resolve())
normalization = preset.normalize_objects(objects,target_size=2.8,origin_mode="ground")
meshes = [obj for obj in objects if obj.type == "MESH"]
assert meshes, "Survey source has no meshes"
source_inventory = []
for index, obj in enumerate(meshes):
    source_inventory.append({"original_name": obj.name, "vertices": len(obj.data.vertices)})
    transform = obj.matrix_world.copy()
    obj.parent = None
    obj.data.transform(transform)
    obj.matrix_world = Matrix.Identity(4)
    obj.name = "geo_survey_body" if index == 0 else f"geo_survey_body_{index}"
    obj["geo_review_role"] = "structural"
    obj["geo_review_support"] = "source foundation; native visual review required"
body = max(meshes, key=lambda obj: len(obj.data.vertices))

# Remove only the diagnosed detached frame from this retained source revision.
# All other islands survive for explicit review; source GLB remains untouched.
islands = components(body)
frames = [row for row in islands if row["vertices"] == 208
          and abs(row["min"][0] + 1.0860193) < 0.002
          and abs(row["max"][2] - 0.7711472) < 0.002]
assert len(frames) == 1, "Survey source changed; re-review the detached frame before repair"
removed = {key: value for key, value in frames[0].items() if key != "indices"}
removed.update(role="intentionally omitted", reason="Reviewed detached square frame; no support or function")
mesh_edit = bmesh.new()
mesh_edit.from_mesh(body.data)
mesh_edit.verts.ensure_lookup_table()
bmesh.ops.delete(mesh_edit, geom=[mesh_edit.verts[i] for i in frames[0]["indices"]], context="VERTS")
mesh_edit.to_mesh(body.data)
mesh_edit.free()
body.data.update()

# SA-02: this connected source region reads as an unexplained rooftop pipe,
# including a pointed end. Remove its complete semantic envelope, not the
# encompassing source island. The separate upright mast is at negative X.
roof_edit=bmesh.new();roof_edit.from_mesh(body.data)
# Split crossing faces first: deleting their high vertices directly would also
# remove long cabinet-wall triangles below the intended roof repair envelope.
bmesh.ops.bisect_plane(roof_edit,geom=list(roof_edit.verts)+list(roof_edit.edges)+list(roof_edit.faces),
    plane_co=(0,0,1.48),plane_no=(0,0,1),dist=0.000001,clear_inner=False,clear_outer=False)
roof_vertices=[v for v in roof_edit.verts if 0.15<v.co.x<0.65 and v.co.z>1.48001]
assert len(roof_vertices)>1000, "Survey roof region changed; inspect before replacing it"
roof_removed_count=len(roof_vertices)
bmesh.ops.delete(roof_edit,geom=roof_vertices,context="VERTS")
roof_edit.to_mesh(body.data);roof_edit.free();body.data.update()
roof_repair={"vertices_removed":roof_removed_count,"bounds":{"x":[0.15,0.65],"z_min":1.48},
    "reason":"SA-02: remove rooftop tube, collars, shaped ends and local saddles; retain mast"}

# A floor in the textured albedo preserves the source's material variation while
# keeping the enclosed housing legible under the preset's directional lighting.
for material in {material for obj in meshes for material in obj.data.materials if material}:
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type=="BSDF_PRINCIPLED")
    for name, value in (("Metallic",0.12),("Roughness",0.72)):
        socket = shader.inputs[name]
        for link in list(socket.links):
            links.remove(link)
        socket.default_value = value
    if not shader.inputs["Base Color"].links:
        continue
    source = shader.inputs["Base Color"].links[0].from_socket
    lift = nodes.new("ShaderNodeMixRGB")
    lift.name = "Geothermal housing readability"
    lift.blend_type = "SCREEN"
    lift.inputs[0].default_value = 0.7
    lift.inputs[2].default_value = (0.25,0.28,0.30,1)
    links.new(source,lift.inputs[1])
    links.new(lift.outputs[0],shader.inputs["Base Color"])


def material(name, color, metallic=0.25, roughness=0.62):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color,1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return result


def cylinder(name, position, radius, depth, surface, axis="z"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=depth, location=position)
    obj = bpy.context.object
    obj.name = "geo_"+name
    obj.data.materials.append(surface)
    if axis=="y":
        obj.rotation_euler.x = math.pi/2
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices)==4
    bevel = obj.modifiers.new("Machined edges","BEVEL")
    bevel.width, bevel.segments = 0.012, 2
    return obj


steel = material("Survey oxidized steel",(0.16,0.18,0.19))
ceramic = material("Survey pale ceramic",(0.52,0.50,0.40),0.05,0.8)
brass = material("Survey recording brass",(0.38,0.25,0.10),0.45,0.5)
dark = material("Survey recessed openings",(0.018,0.023,0.025),0.05,0.8)
amber = material("Survey amber glass",(0.55,0.18,0.025),0.0,0.4)
shader = amber.node_tree.nodes.get("Principled BSDF")
shader.inputs["Emission Color"].default_value = (1,0.28,0.025,1)
shader.inputs["Emission Strength"].default_value = 0.7

for name,position,dimensions in (
    ("roof_front_seat",(0.16,-0.22,1.52),(1.70,0.12,0.12)),
    ("roof_rear_seat",(0.16,1.00,1.52),(1.70,0.12,0.12)),
    ("continuous_roof_lid",(0.16,0.39,1.58),(1.78,1.42,0.07)),
):
    bpy.ops.mesh.primitive_cube_add(size=1,location=position)
    part=bpy.context.object;part.name="geo_"+name;part.scale=dimensions
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    part.data.materials.append(steel)
    bevel=part.modifiers.new("Roof machined edges","BEVEL");bevel.width=0.018;bevel.segments=2

# The cylinder is supported by two bearings and feet. Fluid entrance artwork is
# composited from native pipe-to-ground sprites at the existing fluid-box anchor.
drum = cylinder("recording_drum",(0.40,-0.82,0.48),0.24,0.35,brass,"y")
drum.rotation_mode = "XYZ"
curve = drum.driver_add("rotation_euler",1)
curve.driver.expression = "2*pi*((frame-1)%32)/32"
for offset in (-0.20,0.20):
    cylinder("recorder_bearing",(0.40,-0.82+offset,0.48),0.28,0.065,steel,"y")
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.40,-0.82+offset,0.16))
    foot = bpy.context.object
    foot.name = "geo_recorder_foot"
    foot.scale = (0.24,0.11,0.21)
    foot.data.materials.append(steel)
for index in range(8):
    angle = index*math.pi/4
    bpy.ops.mesh.primitive_cube_add(size=1)
    marker = bpy.context.object
    marker.name = "geo_drum_division"
    marker.parent = drum
    marker.location = (0.242*math.cos(angle),0.242*math.sin(angle),0)
    marker.scale = (0.018,0.018,0.27)
    marker.data.materials.append(ceramic)
probe = cylinder("ground_probe",(-0.85,-0.65,0.24),0.10,0.36,ceramic)
curve = probe.driver_add("location",2)
curve.driver.expression = "0.24+0.025*sin(2*pi*((frame-1)%32)/32)"
cylinder("probe_foot",(-0.85,-0.65,0.085),0.22,0.10,steel)
# SA-01: the old luminous solid was 0.09068 from the source pipe (radius
# 0.055). A recessed lamp housing bridges to that measured pipe surface.
cylinder("status_lamp_housing",(0.71,0.10,1.05),0.085,0.16,steel,"y")
cylinder("glow_status",(0.71,0.01,1.05),0.05,0.04,amber,"y")

scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1,128
scene.frame_set(1)
for obj in bpy.data.objects:
    if obj.type != "MESH" or "geo_review_role" in obj:
        continue
    moving = obj == drum or obj == probe or obj.parent == drum
    obj["geo_review_role"] = "emissive" if "glow_" in obj.name else "moving" if moving else "structural"
    obj["geo_review_support"] = ("recorder bearings and feet" if obj == drum or obj.parent == drum
        else "probe foot; 0.025 tile travel" if obj == probe else "foundation or housing; visual review required")
args.output.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
report = {"source_sha256":hashlib.sha256(args.source.read_bytes()).hexdigest(),
    "prepared_sha256":hashlib.sha256(args.output.read_bytes()).hexdigest(),
    "dependency_sha256":hashlib.sha256(args.dependencies.read_bytes()).hexdigest() if args.dependencies else None,
    "normalization":normalization,"loop_frames":32,"directions":4,
    "source_mesh_inventory":source_inventory,"removed_components":[removed],"roof_repair":roof_repair,
    "geometry_review":inventory(bpy.data.objects),"connector_policy":"native-overlay",
    "objects":[{"name":obj.name,"parent":obj.parent.name if obj.parent else None,
        "dimensions":list(obj.dimensions)} for obj in bpy.data.objects],
    "review_status":"pending-render-review"}
args.output.with_suffix(".json").write_text(json.dumps(report,indent=2),encoding="utf-8")
