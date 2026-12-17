"""Blender regressions for non-mutating island/UV-seam diagnostics."""
import hashlib
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry_review import components

ROOT=Path(__file__).resolve().parents[4]
bpy.ops.wm.read_factory_settings(use_empty=True)
# Two triangles use separate vertex indices at the same edge, as a UV split.
mesh=bpy.data.meshes.new("UV split fixture")
mesh.from_pydata([(0,0,0),(1,0,0),(0,1,0),(1,0,0),(1,1,0),(0,1,0)],[],[(0,1,2),(3,4,5)])
obj=bpy.data.objects.new("UV split fixture",mesh);bpy.context.scene.collection.objects.link(obj)
before=([tuple(v.co) for v in mesh.vertices],[tuple(p.vertices) for p in mesh.polygons])
parts=components(obj)
assert len(parts)==1,"A coincident UV split is one diagnostic component"
assert before==([tuple(v.co) for v in mesh.vertices],[tuple(p.vertices) for p in mesh.polygons]),"Diagnostic must not weld source geometry"
identity=parts[0]["sha256"]
mesh.polygons[0].material_index=1
assert components(obj)[0]["sha256"]!=identity,"Material assignment changes the component identity"

source=ROOT/"output/meshy/geothermal/survey-station-textured.glb"
source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(source))
meshes=[obj for obj in bpy.data.objects if obj.type=="MESH"]
rows=[part for obj in meshes for part in components(obj)]
assert any(part["vertices"]==208 for part in rows),"Retained detached survey frame must be detected"
assert len(rows)>len(meshes),"Source inventory must reveal the hidden disconnected island"
assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash,"Paid source must stay unchanged"
output=ROOT/"output/meshy/geothermal/review-tool-tests/geometry-result.json"
output.parent.mkdir(parents=True,exist_ok=True)
output.write_text(json.dumps({"passed":True,"checks":5,"source_sha256":source_hash,
    "scope":"UV-seam grouping, non-mutation, material identity and known detached island; not visual acceptance"},indent=2))
print("Geometry review regressions: 5 checks passed")
