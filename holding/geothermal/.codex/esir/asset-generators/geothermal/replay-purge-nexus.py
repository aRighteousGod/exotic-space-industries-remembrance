"""Asynchronous qualified purge cache replay with retained generator restoration."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import bpy

sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
import nexus_runtime as nx
from nexus_common import write_json


def start(output,revision='replay-r1',memory_policy='reserved'):
    output=Path(output).resolve()
    if not revision or Path(revision).name!=revision:raise ValueError('Use one replay directory name')
    source=json.loads((output/'cache/job.json').read_text())
    if source['state']!='complete' or not source['resources_restored']:
        raise ValueError('Need a complete restored original bake')
    ops=runpy.run_path(str(Path(__file__).with_name('purge-nexus.py')))
    recipe=json.loads((output/'recipe.json').read_text())
    scene=bpy.data.scenes[recipe['recipe']['name']]
    flags={obj.name:obj.nexus_modifier.enabled for obj in scene.objects
           if obj.get('nexus_modifier_type') in {'NX_FLUIDS','NX_FOAM','NX_SHEETER','NX_TURBULENCE'}}
    guard=ops['cached_playback'](output)
    guard.__enter__()
    try:
        job=nx.start(str(output/revision),cache=False,timeout=900,
                     witness=source['specification']['witness'],memory_policy=memory_policy)
    except BaseException:
        guard.__exit__(*sys.exc_info())
        raise
    def restore():
        if nx._ACTIVE:return .25
        result=json.loads((output/revision/'job.json').read_text())
        errors=[]
        try:guard.__exit__(None,None,None)
        except BaseException as error:errors.append(str(error))
        if any(scene.objects[name].nexus_modifier.enabled!=value for name,value in flags.items()):
            errors.append('Owned generator flags were not restored')
        write_json(output/revision/'generator-restoration.json',{
            'passed':not errors and result['resources_restored'],'errors':errors,'job_id':job['id'],
            'job_state':result['state'],'flags':flags,'resource_restoration':result.get('restoration'),
            'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
        return None
    bpy.app.timers.register(restore,first_interval=.25)
    return {key:job[key] for key in ('id','root','state')}
