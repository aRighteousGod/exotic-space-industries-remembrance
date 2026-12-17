"""Read a frozen mesh and diagnose material-slot replacement in an isolated process."""
import json
import sys
from collections import Counter
from pathlib import Path
import bpy

source=next(o for o in bpy.data.objects if o.type=='MESH' and len(o.data.materials)>1 and len(o.data.polygons)>0)
copy=source.data.copy()
materials=list(copy.materials)
before=[p.material_index for p in copy.polygons]
copy.materials.clear()
cleared=[p.material_index for p in copy.polygons]
for material in materials:copy.materials.append(material.copy())
after=[p.material_index for p in copy.polygons]
for polygon,index in zip(copy.polygons,before):polygon.material_index=index
restored=[p.material_index for p in copy.polygons]
in_place=source.data.copy()
for index,material in enumerate(list(in_place.materials)):in_place.materials[index]=material.copy()
preserved=[p.material_index for p in in_place.polygons]
result={'object':source.name,'materials':[m.name for m in materials],
    'before':dict(Counter(before)),'after_clear':dict(Counter(cleared)),
    'after_append':dict(Counter(after)),'restored':dict(Counter(restored)),
    'restoration_exact':before==restored,'in_place_exact':before==preserved,
    'source_unchanged':before==[p.material_index for p in source.data.polygons],
    'source_file_saved':False}
if '--' in sys.argv:Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
