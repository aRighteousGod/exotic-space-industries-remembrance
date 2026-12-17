"""Sequential main-thread native jobs and isolated GPU renders; stop on failure.

Call start from normal Blender after all previous GPU work has finished. This
runner selects no assets: each completed render still needs independent review.
"""
from pathlib import Path
import importlib
import json
import subprocess
import time
import traceback

import bpy
import nexus_simulate as sim

HERE=Path(__file__).resolve().parent
PYTHON=Path.home()/'AppData/Local/Programs/Python/Python313/python.exe'
ACTIVE=None


def save():
    state={k:v for k,v in ACTIVE.items() if k not in {'process','log'}}
    state['updated']=time.time()
    (Path(ACTIVE['root'])/'batch.json').write_text(json.dumps(state,indent=2)+'\n')


def launch(arguments,stage):
    path=Path(ACTIVE['root'])/f'{ACTIVE["index"]:02d}-{stage}.log'
    log=path.open('w')
    ACTIVE['process']=subprocess.Popen([str(PYTHON),'-B',*map(str,arguments)],
        cwd=HERE.parents[3],stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW)
    ACTIVE['log']=log;ACTIVE['stage']=stage
    ACTIVE['command']=list(map(str,arguments));save()


def launch_render(task,root):
    arguments=[HERE/'nexus_revision.py','--source',root,'--output',task['render']]
    if task.get('poses'):
        assert all(isinstance(index,int) and index>=0 for index in task['poses'])
        arguments+=['--poses',','.join(map(str,task['poses']))]
    launch(arguments,'render')


def tick():
    try:
        tasks=ACTIVE['tasks'];index=ACTIVE['index']
        if index>=len(tasks):
            ACTIVE.update(state='complete',stage='complete');save();return None
        task=tasks[index];root=Path(task['source'])
        stage=ACTIVE['stage']
        if stage=='start':
            assert not sim.nx._ACTIVE and sim.nexus_witness.ACTIVE is None
            if task.get('reuse_source'):
                assert (root/'components.json').exists() and task.get('render')
                launch_render(task,root)
                return .5
            importlib.reload(sim)
            job=sim.start(root,task['family'],period=task.get('period',48),
                kind=task.get('kind','flight'),tier=task.get('tier'),variant=task.get('variant'),
                component_mode=task.get('component_mode','primary'))
            ACTIVE.update(stage='native',job_id=job['id']);save()
        elif stage=='native':
            job=json.loads((root/'cache/job.json').read_text())
            if job['state']=='running':return 1.
            assert job['state']=='complete' and job['resources_restored'],job['state']
            if sim.nexus_witness.ACTIVE is not None:return .5
            ACTIVE['stage']='freezing';save()
            sim.freeze_components(root);sim.release_pipeline(root)
            if task.get('supplement'):
                launch([HERE/'nexus_combine.py','--primary',root,'--supplement',task['supplement']],'combine')
            elif task.get('render'):
                launch_render(task,root)
            else:
                launch([HERE/'nexus_revision.py','--source',root,'--verify-only'],'verify')
        elif stage in {'combine','render','verify','quality'}:
            code=ACTIVE['process'].poll()
            if code is None:return 2.
            ACTIVE['log'].close();ACTIVE.pop('process');ACTIVE.pop('log')
            assert code==0,f'{stage} failed with exit code {code}'
            if stage=='combine':
                launch_render(task,root)
            elif stage=='render' and not task.get('poses'):
                launch([HERE/'nexus_quality.py','--root',root.parents[1],
                    '--source',root,'--render',task['render']],'quality')
            else:
                # Bounded diagnostic renders are complete as diagnostics only.
                # The packer still rejects their incomplete source-frame set.
                ACTIVE['completed'].append(task)
                ACTIVE.update(index=index+1,stage='start');save()
        return .5
    except Exception:
        ACTIVE.update(state='failed',error=traceback.format_exc())
        if ACTIVE.get('log'):ACTIVE['log'].close()
        save();return None


def start(root,tasks):
    global ACTIVE
    assert ACTIVE is None or ACTIVE['state'] in {'complete','failed'}
    assert not sim.nx._ACTIVE and sim.nexus_witness.ACTIVE is None
    root=Path(root).resolve();assert not root.exists();root.mkdir(parents=True)
    (root/'runner-source.py').write_bytes(Path(__file__).read_bytes())
    ACTIVE={'root':str(root),'tasks':tasks,'index':0,'stage':'start',
        'state':'running','started':time.time(),'completed':[]}
    save();bpy.app.timers.register(tick,first_interval=1.)
    return {k:v for k,v in ACTIVE.items() if k!='tasks'}
