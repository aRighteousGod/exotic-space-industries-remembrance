"""Verify the independent pilot library against four native NeXus witnesses."""
from pathlib import Path
import hashlib
import json
import sys
import bpy
import numpy as np

sys.path.insert(0, str(Path.home()/'.codex/skills/blender-nexus/scripts'))
import nexus_transfer

root = Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(root/'independent.blend'))
manifest = root/'independent.json'
result = nexus_transfer.verify(manifest)
source = json.loads(manifest.read_text())
job = json.loads((root/'cache/job.json').read_text())
assert job['state'] == 'complete' and job['resources_restored']
checks = []
for row in job['frames']:
    if not row.get('native_witness'):
        continue
    pose = next(p for p in source['poses'] if p['source_frame'] == row['frame'])
    data = bpy.data.objects[pose['objects'][0]['name']].data
    ids = np.asarray([v.value for v in data.attributes['nx_id'].data], dtype=np.int32)
    order = np.argsort(ids, kind='stable')
    channels = row['native_witness']['objects']['BulletImpactFull_Particles']['channels']
    for channel, attribute, field, dtype, component in [
        ('ID', 'nx_id', 'value', np.int32, None),
        ('POSITION', 'position', 'vector', np.float32, 'xyz'),
        ('VELOCITY', 'nx_velocity', 'vector', np.float32, 'xyz'),
        ('RADIUS', 'radius', 'value', np.float32, None),
        ('COLOR', 'nx_color', 'color', np.float32, 'rgb'),
        ('LIFE', 'nx_life', 'value', np.float32, None)]:
        values = np.asarray([getattr(v, field) for v in data.attributes[attribute].data], dtype=dtype)[order]
        if channel == 'COLOR':
            values = values[:, :3]
        expected = channels[channel][component] if component else channels[channel]
        actual = hashlib.sha256(np.ascontiguousarray(values).tobytes()).hexdigest()
        checks.append({'frame': row['frame'], 'channel': channel,
                       'passed': actual == expected['sha256'], 'count': len(values)})
result.update(native_witness_checks=checks, native_color_alpha_consumed=False,
    passed=result['passed'] and all(c['passed'] and c['count'] == 176 for c in checks) and len(checks) == 24,
    input_sha256=hashlib.sha256((root/'independent.blend').read_bytes()).hexdigest(),
    manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest())
(root/'independent-verification.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({'passed': result['passed'], 'checks': len(checks), 'counts': sorted({c['count'] for c in checks})}))
if not result['passed']:
    raise RuntimeError('Independent/native witness verification failed')
