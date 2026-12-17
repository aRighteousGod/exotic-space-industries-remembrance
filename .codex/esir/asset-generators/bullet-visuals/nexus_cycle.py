"""Read first/extra native particle poses in clean Blender, without simulation."""
from pathlib import Path
import json
import hashlib
import sys
import bpy
import numpy as np
from mathutils import Euler

root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
manifest=json.loads((root/'particles.json').read_text())
with bpy.data.libraries.load(str(root/'particles.blend'),link=False) as (source,target):
    target.scenes=source.scenes
first,last=manifest['poses'][0],manifest['poses'][-1]
assert len(first['objects'])==len(last['objects']),'Native cycle object inventories differ'
assert [o['source'] for o in first['objects']]==[o['source'] for o in last['objects']]
rows=[]
for a,b in zip(first['objects'],last['objects']):
    assert a['source']==b['source']
    row={'source':a['source'],'empty':[a['empty'],b['empty']]}
    values=[]
    for entry in [a,b]:
        if entry['empty']:
            values.append({'time':[]});continue
        data=bpy.data.objects[entry['name']].data
        times=np.asarray([v.value for v in data.attributes['nx_time'].data])
        order=np.argsort(times,kind='stable')
        record={'time':times[order].tolist()}
        for attr,field in [('nx_id','value'),('position','vector'),('radius','value'),('nx_rotation','vector')]:
            if attr in data.attributes:
                record[attr]=np.asarray([getattr(v,field) for v in data.attributes[attr].data])[order].tolist()
        values.append(record)
    row['poses']=values
    if len(values[0]['time'])==len(values[1]['time']) and values[0]['time']:
        row['time_max_abs_difference']=float(np.abs(np.asarray(values[1]['time'])-np.asarray(values[0]['time'])).max())
        for key in ['position','radius','nx_rotation']:
            if key not in values[0] or key not in values[1]:continue
            delta=np.asarray(values[1][key])-np.asarray(values[0][key])
            if key=='nx_rotation':delta=np.arctan2(np.sin(delta),np.cos(delta))
            row[key+'_max_abs_difference']=float(np.abs(delta).max())
        if 'nx_rotation' in values[0] and 'nx_rotation' in values[1]:
            angles=[];matrix_errors=[]
            for x,y in zip(values[0]['nx_rotation'],values[1]['nx_rotation']):
                first_matrix=np.asarray(Euler(x,'XYZ').to_matrix(),dtype=np.float64)
                last_matrix=np.asarray(Euler(y,'XYZ').to_matrix(),dtype=np.float64)
                matrix_errors.append(float(np.max(np.abs(first_matrix-last_matrix))))
                delta=first_matrix.T@last_matrix
                angles.append(0. if np.array_equal(first_matrix,last_matrix) else float(np.degrees(np.arccos(np.clip((np.trace(delta)-1)/2,-1,1)))))
            row['rotation_matrix_max_angle_degrees']=max(angles)
            row['rotation_matrix_max_abs_difference']=max(matrix_errors)
    rows.append(row)
report={'source_frames':[first['source_frame'],last['source_frame']],
    'alignment':'ascending particle age within each emitter; diagnostic only','objects':rows,
    'component_sha256':hashlib.sha256((root/'particles.blend').read_bytes()).hexdigest(),
    'manifest_sha256':hashlib.sha256((root/'particles.json').read_bytes()).hexdigest(),
    'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'neXus_loaded':any(k.endswith('insydium_nexus') for k in bpy.context.preferences.addons.keys())}
assert report['neXus_loaded'] is False
(root/'native-cycle-diagnostics.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps([{k:v for k,v in r.items() if k!='poses'} for r in rows]))
