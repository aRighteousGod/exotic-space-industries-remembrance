"""Read-only connected regions above candidate survey roof cut planes."""
import json
from pathlib import Path
import sys

import bpy
import bmesh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry_review import components

ROOT=Path(__file__).resolve().parents[4]
source=ROOT/"output/meshy/geothermal/survey-station/native-overlay-r2/prepared.blend"
bpy.ops.wm.open_mainfile(filepath=str(source))
body=bpy.data.objects["geo_survey_body"]
rows=[]
for height in (1.25,1.4,1.5,1.6,1.7):
    mesh=body.data.copy();obj=bpy.data.objects.new("diagnostic roof slice",mesh)
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.delete(bm,geom=[vertex for vertex in bm.verts if vertex.co.z<height],context="VERTS")
    bm.to_mesh(mesh);bm.free()
    rows.append({"height":height,"components":[{k:v for k,v in row.items() if k!="indices"} for row in components(obj)]})
    bpy.data.objects.remove(obj);bpy.data.meshes.remove(mesh)
target=ROOT/"output/meshy/geothermal/survey-station/native-overlay-r2/roof-slices.json"
target.write_text(json.dumps(rows,indent=2))
print(json.dumps(rows))
