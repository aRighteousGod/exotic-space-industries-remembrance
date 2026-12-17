"""Live Blender: qualify explicit memory policy and restoration without a bake."""
import importlib
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[4]
# Historical ultra receipts are archived; new diagnostics stay in current C: staging.
output=ROOT/'output/meshy/geothermal/resource-qualification-r1.json'
if output.exists():
    raise FileExistsError('Retain the existing qualification receipt')
sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
import nexus_common,nexus_runtime
assert not nexus_runtime._ACTIVE
importlib.reload(nexus_common)
nx=importlib.reload(nexus_runtime)
scene=bpy.context.scene
t=nx.module('libs.theron')


def state():
    import ctypes
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetCurrentProcess.restype=ctypes.c_void_p
    kernel.GetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
    kernel.GetPriorityClass.argtypes=[ctypes.c_void_p]
    handle=kernel.GetCurrentProcess()
    affinity,system=ctypes.c_size_t(),ctypes.c_size_t()
    assert kernel.GetProcessAffinityMask(handle,ctypes.byref(affinity),ctypes.byref(system))
    return {'threads_mode':scene.render.threads_mode,'threads':scene.render.threads,
            'affinity':affinity.value,'priority':kernel.GetPriorityClass(handle),
            'saved_vram_limit':bpy.context.preferences.addons[nx.MODULE].preferences.vram_limit_gb,
            'native_budget':t.get_available_vram()+t.get_allocated_vram()}


rows=[]
for mode in ('reserved','all-available'):
    for failure in (False,True):
        before=state()
        lease=nx.ResourceLease(scene,threads=6,memory_policy=mode)
        try:
            during=dict(lease.record)
            assert during['cpu_threads']<=6 and during['gpu_memory_policy']==mode
            assert during['vram_headroom_gib']==(0 if mode=='all-available' else 1)
            if failure:
                raise ValueError('Expected controlled body failure')
        except ValueError as exc:
            assert failure and str(exc)=='Expected controlled body failure'
        finally:
            lease.close()
        after=state()
        rows.append({'policy':mode,'controlled_failure':failure,'before':before,'during':during,
                     'after':after,'restored':before==after})
        assert before==after,'Resource lease did not restore its original state'
output.parent.mkdir(parents=True,exist_ok=True)
output.write_text(json.dumps({'passed':all(r['restored'] for r in rows),'cases':rows,
                              'limits':'No native particle-allocation or OOM stress test'},indent=2)+'\n')
print(json.dumps({'passed':True,'cases':len(rows),'receipt':str(output)}))
