"""Inventory all retained geothermal source meshes and prepared derivatives.

No geometry or original blend is modified. Source islands are measured in their
authored units; prepared derivatives use tile-equivalent units. This is a review
queue, never automatic assembly acceptance.
"""
import json
import hashlib
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry_review import inventory

ROOT=Path(__file__).resolve().parents[4]
STAGING=ROOT/"output/meshy/geothermal"
output=STAGING/"strict-assembly-audit-r2"
output.mkdir(parents=True,exist_ok=True)
paths=sorted(STAGING.glob("*-textured.glb"))+sorted(STAGING.glob("*/prepared.blend"))
paths+=sorted((STAGING/"sterile-barrier").glob("*/prepared.blend"))
paths.append(STAGING/"survey-station/native-overlay-r1/prepared.blend")
paths.append(STAGING/"survey-station/native-overlay-r4/prepared.blend")
summary=[]
for path in paths:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path.suffix==".glb":
        bpy.ops.import_scene.gltf(filepath=str(path))
    else:
        bpy.ops.wm.open_mainfile(filepath=str(path))
    bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    rows=inventory(bpy.data.objects,bpy.context.evaluated_depsgraph_get())
    # Include objects currently omitted by the renderer's geo_ name filter.
    for row in rows:
        row["selected_by_renderer"]=path.suffix==".glb" or row["name"].startswith("geo_")
    report={"path":str(path.relative_to(ROOT)),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
        "units":"source-authored" if path.suffix==".glb" else "tile-equivalent",
        "meshes":rows,"pose":1,"verdict":"unverified","joint_probes":[]}
    if path.parent.name=="vent-collector":
        deps=bpy.context.evaluated_depsgraph_get()
        supports=[obj for obj in bpy.data.objects if obj.type=="MESH" and obj.name.startswith(("geo_body_","geo_support_foundation","geo_pressure_chimney"))]
        for x in (-0.62,0.62):
            point=Vector((x,0,1.1));distances=[]
            for obj in supports:
                tree=BVHTree.FromObject(obj,deps)
                hit=tree.find_nearest(obj.matrix_world.inverted()@point)
                if hit[0] is not None:
                    distance=(obj.matrix_world@hit[0]-point).length
                    distances.append({"object":obj.name,"distance":distance})
            report["joint_probes"].append({"component":"geo_capture_support","endpoint":list(point),
                "rod_radius":0.07,"nearest_supports":sorted(distances,key=lambda row:row["distance"])[:3]})
    name=path.relative_to(STAGING).as_posix().replace("/","--").replace(".blend","").replace(".glb","")
    report_path=output/(name+".json")
    report_path.write_text(json.dumps(report,indent=2),encoding="utf-8")
    summary.append({"path":report["path"],"sha256":report["sha256"],"report":str(report_path.relative_to(ROOT)),
        "meshes":len(rows),"islands":sum(len(row["components"]) for row in rows),
        "omitted_meshes":[row["name"] for row in rows if not row["selected_by_renderer"]]})
(output/"index.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
print(json.dumps({"retained_sources":sum(path.suffix==".glb" for path in paths),"total_records":len(summary),"output":str(output)}))
