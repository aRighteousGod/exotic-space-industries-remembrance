"""One fresh, normal Blender process for each native impact source.

Run with system Python, --root RUN --tasks explicit-list.json --batch NAME.
The regular Blender event loop performs simulation and transfer. Its existing
isolated verifier and GPU Ultra renderer run in sequence.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback


HERE=Path(__file__).resolve().parent
SKILL=Path.home()/'.codex/skills/blender-nexus/scripts'
BLENDER=Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe')


def write(path,data):
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    deadline=time.monotonic()+5
    while True:
        try:
            temporary.replace(path)
            return
        except PermissionError as exc:
            # A Windows progress reader may briefly hold the destination
            # without delete sharing. Keep the previous complete JSON visible.
            if getattr(exc,'winerror',None) not in (5,32) or time.monotonic()>=deadline:
                raise
            time.sleep(.10)


def run(root,task_list,batch,after=None):
    assert Path(batch).name==batch
    directory=root/'batches'/batch
    tasks=json.loads(task_list.read_text())
    assert tasks and all(t['kind']=='impact' for t in tasks)
    for task in tasks:
        for field in ('render','source','supplement'):
            if field in task and task[field]:
                assert Path(task[field]).resolve().is_relative_to(root),task[field]
    directory.mkdir(parents=True,exist_ok=False)
    write(directory/'tasks.json',tasks)
    state=dict(state='running',index=0,completed=[],started=time.time())
    try:
        if after:
            assert Path(after).name==after and after!=batch
            predecessor=root/'batches'/after/'batch.json'
            assert predecessor.is_file(),predecessor
            state.update(stage='waiting',after=after)
            write(directory/'batch.json',state)
            while True:
                previous=json.loads(predecessor.read_text())
                if previous['state']=='complete':
                    break
                assert previous['state']=='running',previous.get('error')
                time.sleep(3.)
        for index,task in enumerate(tasks):
            unit=directory/f'{index:02d}-{Path(task["source"]).name}'
            unit.mkdir()
            state.update(index=index,current=str(unit),stage='launch')
            write(directory/'batch.json',state)
            assert not Path(task['source']).exists() or task.get('reuse_source')
            write(unit/'request.json',dict(root=str(root),task=task))
            scratch=unit/'temp'
            scratch.mkdir()
            # The skill's cross-process GPU lock lives in the OS temp folder.
            # Isolate Blender recovery files below and omit the user's MCP
            # auto-start script in this private process.
            scripts=unit/'scripts'
            scripts.mkdir()
            environment=dict(os.environ,BLENDER_USER_SCRIPTS=str(scripts))
            command=[str(BLENDER),'--disable-autoexec','--threads','14','-noaudio','--no-window-focus',
                     '--python-exit-code','1','--python',str(Path(__file__).resolve()),'--','--worker',str(unit)]
            startup=subprocess.STARTUPINFO()
            startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow=subprocess.SW_HIDE
            with (unit/'process.log').open('w') as log:
                with subprocess.Popen(command,env=environment,stdin=subprocess.DEVNULL,
                        stdout=log,stderr=subprocess.STDOUT,startupinfo=startup) as child:
                    state.update(stage='worker',pid=child.pid)
                    write(directory/'batch.json',state)
                    code=child.wait()
            result=json.loads((unit/'result.json').read_text())
            assert code==0 and result['state']=='complete',result
            state['completed'].append(task)
        state.update(state='complete',stage='complete',index=len(tasks))
    except Exception:
        state.update(state='failed',error=traceback.format_exc())
        raise
    finally:
        write(directory/'batch.json',state)


def worker(unit):
    import bpy
    import addon_utils
    sys.path[:0]=[str(HERE),str(SKILL)]
    import nexus_batch
    import nexus_runtime
    from nexus_common import gpu_memory
    assert not bpy.app.background and bpy.context.window and not bpy.data.filepath
    assert '--python' in sys.argv and Path(sys.argv[sys.argv.index('--python')+1]).resolve()==Path(__file__).resolve()
    prefs=bpy.context.preferences
    prefs.use_preferences_save=False
    prefs.filepaths.use_auto_save_temporary_files=False
    prefs.filepaths.temporary_directory=str(unit/'temp')
    request=json.loads((unit/'request.json').read_text())
    original=bpy.context.scene.name
    started=time.monotonic()
    active=False
    def monitor():
        nonlocal active
        try:
            if not active:
                if not addon_utils.check(nexus_runtime.MODULE)[1]:
                    addon_utils.enable(nexus_runtime.MODULE,default_set=False,persistent=False)
                if not nexus_runtime.module('libs.theron').is_initialized():
                    assert time.monotonic()-started<60,'Isolated NeXus engine did not initialize'
                    return 1.
                if any(g['free']<1280*1024**2 for g in gpu_memory()):
                    return 5.
                info=nexus_runtime.doctor()
                assert info['initialized'] and info['version_supported']
                write(unit/'worker.json',dict(original_scene=original,blender=info['blender'],
                      nexus=info['version'],normal_gui=True,pid=os.getpid()))
                nexus_batch.start(unit/'native-batch',[request['task']])
                active=True
                return 1.
            batch=nexus_batch.ACTIVE
            if batch['state']=='running':
                return 2.
            assert batch['state']=='complete',batch.get('error')
            assert bpy.context.scene.name==original and not nexus_runtime._ACTIVE
            result=dict(state='complete',original_scene=original,resources_restored=True)
        except Exception:
            result=dict(state='failed',error=traceback.format_exc())
        write(unit/'result.json',result)
        bpy.ops.wm.quit_blender()
        return None
    bpy.app.timers.register(monitor,first_interval=1.)


if __name__=='__main__':
    if '--worker' in sys.argv:
        worker(Path(sys.argv[sys.argv.index('--worker')+1]).resolve())
    else:
        cli=argparse.ArgumentParser(description=__doc__)
        cli.add_argument('--root',type=Path,required=True)
        cli.add_argument('--tasks',type=Path,required=True)
        cli.add_argument('--batch',required=True)
        cli.add_argument('--after',help='Wait for completion of a preceding run-owned batch.')
        args=cli.parse_args()
        run(args.root.resolve(),args.tasks.resolve(),args.batch,args.after)
