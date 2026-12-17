"""Publish retained original-bake spline buffers through installed NeXus code.

Beta3 cache replay can leave dead trails in generated geometry. Original native
buffers are the authority. This adapter neither advances simulation nor invents
positions, widths or empty frames; it republishes the captured native output.
"""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import json
import bpy
import numpy as np
import nexus_runtime as nx


@contextmanager
def original_trails(root,frames):
    root=Path(root);job=json.loads((root/'cache/job.json').read_text())
    source=Path(__file__).read_bytes();snapshot=root/'trail-export-source.py'
    if snapshot.exists():assert snapshot.read_bytes()==source,'Use a fresh export revision for changed publication logic'
    else:snapshot.write_bytes(source)
    assert job['state']=='complete' and not nx._ACTIVE
    snapshots={r['frame']:r['native_witness']['trails'] for r in job['frames']
        if r.get('native_witness',{}).get('trails',{}).get('file')}
    assert all(frame in snapshots for frame in frames),'Original spline buffers required for every exported pose'
    loaded={}
    for frame,row in snapshots.items():
        path=root/row['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
        with np.load(path,allow_pickle=False) as data:loaded[frame]={k:data[k].copy() for k in data.files}
    scene=bpy.context.scene;trail=nx.module('modifiers.nx_trail');handler=nx.module('handlers.pipeline')
    old_read=trail._read_trail_spline_snapshot;old_ready=handler.ensure_pipeline_ready_for_cpu_read
    busy=False;records={}
    def read(current,pipeline):
        if current!=scene or current.frame_current not in loaded:return old_read(current,pipeline)
        frame=current.frame_current;data=loaded[frame];row=snapshots[frame]
        grouped=trail._group_ranges_by_source_id(data['ranges'])
        original_keys={int(k):tuple(v) for k,v in row['source_map'].items()}
        current_keys={tuple(v):k for k,v in trail.get_trail_source_key_by_id(current).items()}
        remapped={current_keys[original_keys[k]]:v for k,v in grouped.items()}
        return remapped,data['points'],data['colors'] if len(data['colors']) else None
    def ready(current,context):
        nonlocal busy
        ok=old_ready(current,context)
        if not ok or busy or current!=scene or current.frame_current not in loaded:return ok
        busy=True
        try:
            tick=handler.get_execution_tick();pipeline=handler.get_pipeline(current)
            graph=context.evaluated_depsgraph_get()
            for obj in list(current.objects):
                if obj.get('nexus_modifier_type')!='NX_TRAIL':continue
                payload=trail._gather_post_execute_payload(current,obj,pipeline,obj.nexus_modifier,
                    obj.evaluated_get(graph).nexus_modifier)
                assert payload is not None
                trail._apply_curves_payload(current,obj,payload)
            context.view_layer.update()
            assert handler.get_execution_tick()==tick,'Publication must not re-execute native simulation'
            frame=current.frame_current;data=loaded[frame]
            records[frame]={'frame':frame,'native_sizes':snapshots[frame]['sizes'],
                'native_buffer_sha256':snapshots[frame]['sha256'],
                'valid_native_sources':len(trail._group_ranges_by_source_id(data['ranges'])),
                'publication_reexecution':False}
        finally:busy=False
        return ok
    trail._read_trail_spline_snapshot=read;handler.ensure_pipeline_ready_for_cpu_read=ready
    try:
        yield [frame for frame in frames if not trail._group_ranges_by_source_id(loaded[frame]['ranges'])]
    finally:
        trail._read_trail_spline_snapshot=old_read;handler.ensure_pipeline_ready_for_cpu_read=old_ready
        (root/'trail-export-publication.json').write_text(json.dumps({'source':'original-native-spline-buffers',
            'restored':True,'native_positions_modified':False,
            'exporter_sha256':hashlib.sha256(source).hexdigest(),
            'frames':[records[k] for k in sorted(records)]},indent=2)+'\n')
