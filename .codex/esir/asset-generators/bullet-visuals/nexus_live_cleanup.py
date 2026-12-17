"""Release verified frozen pose copies; retain live source scenes and every file."""
from pathlib import Path
import hashlib
import json
import bpy
import nexus_runtime as nx
import nexus_witness
import nexus_batch
import nexus_transfer


def retire(root,source_names=None):
    root=Path(root).resolve()
    assert not nx._ACTIVE,'Do not retire scenes during a native job'
    assert nexus_witness.ACTIVE is None,'Wait for witness restoration'
    assert not bpy.app.timers.is_registered(nexus_batch.tick),'Wait for the batch timer to stop'
    batch=nexus_batch.ACTIVE
    assert not batch or batch['state'] in {'complete','failed'}
    assert not batch or not batch.get('process') or batch['process'].poll() is not None
    initial=json.loads((root/'initial-scene.json').read_text())['scene']
    assert bpy.context.scene.name==initial,'Restore the original scene first'
    owned=set();scenes=set();sources=[]
    for manifest in sorted((root/'native').glob('*/components.json')):
        folder=manifest.parent
        if source_names is not None and folder.name not in source_names:
            continue
        if not (folder/'pipeline-release.json').exists():continue
        session=json.loads((folder/'session.json').read_text())
        job=json.loads((folder/'cache/job.json').read_text())
        if job['state']!='complete' or not job.get('resources_restored'):continue
        released=json.loads((folder/'pipeline-release.json').read_text())
        if not released.get('released') or released.get('scene')!=session['scene']:continue
        bundle=json.loads(manifest.read_text())
        native=folder/'native-source.blend'
        if not native.exists():continue
        if session['scene']==initial or not session['scene'].startswith('ESIR NeXus '):continue
        valid=True
        for kind,item in bundle['components'].items():
            receipt=folder/(kind+'-verification.json')
            if not receipt.exists():valid=False;break
            check=json.loads(receipt.read_text())
            if (not check.get('passed') or hashlib.sha256((folder/item['file']).read_bytes()).hexdigest()!=check['input_sha256']
                or hashlib.sha256((folder/item['manifest']).read_bytes()).hexdigest()!=check.get('manifest_sha256')):
                valid=False;break
        if not valid:continue
        for item in bundle['components'].values():
            frozen=json.loads((folder/item['manifest']).read_text())
            for pose in frozen['poses']:
                for entry in pose['objects']:
                    obj=bpy.data.objects.get(entry['name'])
                    if obj is None:continue
                    assert obj.get('nexus_transfer_pose')==pose['pose']
                    assert obj.get('nexus_source_frame')==pose['source_frame']
                    current=nexus_transfer.witness(obj)
                    assert all(current.get(key)==value for key,value in entry.items() if key not in {'name','source'}),entry['name']
                    assert all(s.name.startswith('NeXus independent ') for s in obj.users_scene)
                    owned.add(obj.name)
                    scenes.update(s.name for s in obj.users_scene)
        sources.append({'path':str(folder),'source_sha256':hashlib.sha256(native.read_bytes()).hexdigest()})
    assert initial not in scenes
    # Only scenes completely covered by the verified object inventory may go.
    assert all(set(obj.name for obj in bpy.data.scenes[name].objects)<=owned for name in scenes)
    removed=[]
    for name in sorted(owned):
        obj=bpy.data.objects.get(name)
        if obj is None:continue
        assert all(s.name in scenes for s in obj.users_scene)
        bpy.data.objects.remove(obj,do_unlink=True);removed.append(name)
    for name in sorted(scenes):
        scene=bpy.data.scenes.get(name)
        assert scene is not None and len(scene.objects)==0
        bpy.data.scenes.remove(scene)
    assert bpy.context.scene.name==initial
    result={'sources':sources,'removed_live_objects':removed,'removed_live_scenes':sorted(scenes),
        'source_files_deleted':False,'live_source_scenes_retained':True,'original_scene_preserved':initial}
    return result
