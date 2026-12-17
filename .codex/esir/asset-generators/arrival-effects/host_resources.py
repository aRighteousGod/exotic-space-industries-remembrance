"""Use the existing render policy for task-owned non-Blender workers."""
from pathlib import Path
import ctypes
import os
import subprocess
import sys
import time
from types import SimpleNamespace

REPO=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(REPO/'.codex/skills/meshy-blender-spritesheet/scripts'))
sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
from render_resources import configure_cpu_budget
from nexus_common import GpuLock,gpu_memory


def cpu_policy():
    # This shared function uses render fields only as requested limits; its
    # native process policy also preserves stricter existing affinity/priority.
    budget=SimpleNamespace(render=SimpleNamespace(threads_mode='FIXED',threads=14))
    return configure_cpu_budget(SimpleNamespace(cpu_threads=14,cpu_reserve_percent=10),budget)


def observe_memory():
    rows=gpu_memory()
    if any(row['free']<1024**3 for row in rows):
        raise RuntimeError('Native GPU review fell below the 1 GiB desktop headroom')
    return rows


def enforce_child(process):
    """Keep an owned native worker within the already-applied parent policy."""
    if process.poll() is not None:return None
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32]
    kernel.OpenProcess.restype=ctypes.c_void_p
    kernel.GetCurrentProcess.restype=ctypes.c_void_p
    kernel.GetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
    kernel.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
    kernel.GetPriorityClass.argtypes=[ctypes.c_void_p]
    kernel.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint32]
    kernel.CloseHandle.argtypes=[ctypes.c_void_p]
    handle=kernel.OpenProcess(0x600,False,process.pid)
    if not handle:raise ctypes.WinError(ctypes.get_last_error())
    try:
        parent,child,system=ctypes.c_size_t(),ctypes.c_size_t(),ctypes.c_size_t()
        if not kernel.GetProcessAffinityMask(kernel.GetCurrentProcess(),ctypes.byref(parent),ctypes.byref(system)):
            raise ctypes.WinError(ctypes.get_last_error())
        if not kernel.GetProcessAffinityMask(handle,ctypes.byref(child),ctypes.byref(system)):
            raise ctypes.WinError(ctypes.get_last_error())
        mask=parent.value&child.value
        if not mask:raise RuntimeError('Owned worker has no CPU in the reserved parent affinity')
        if not kernel.SetProcessAffinityMask(handle,mask):raise ctypes.WinError(ctypes.get_last_error())
        priority=kernel.GetPriorityClass(handle)
        if priority!=0x40 and not kernel.SetPriorityClass(handle,0x4000):raise ctypes.WinError(ctypes.get_last_error())
        return {'pid':process.pid,'affinity':hex(mask),'priority':'Idle' if priority==0x40 else 'BelowNormal'}
    finally:kernel.CloseHandle(handle)


def run_gpu_worker(command,output,timeout,observations):
    """GPU benchmark equivalent of the shared runner, with resource monitoring."""
    from runner import FATAL_MARKERS
    started=time.monotonic();timed_out=False;fatal=False
    startup=subprocess.STARTUPINFO();startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    environment=os.environ.copy();environment.update(SteamAppId='427520',SteamGameId='427520')
    with Path(output).open('w',encoding='utf-8') as stream:
        process=subprocess.Popen(list(map(str,command)),stdout=stream,stderr=subprocess.STDOUT,env=environment,
            startupinfo=startup,creationflags=subprocess.CREATE_NO_WINDOW|0x4000)
        try:
            enforce_child(process);last=started
            while process.poll() is None:
                now=time.monotonic()
                if now-last>=5:enforce_child(process);observations.append(observe_memory());last=now
                if now-started>=timeout:timed_out=True;break
                text=Path(output).read_text(errors='replace')
                if any(marker in text.lower() for marker in FATAL_MARKERS):fatal=True;break
                time.sleep(.25)
        finally:
            if process.poll() is None:process.terminate();process.wait(timeout=15)
    return {'exit_code':process.returncode,'timed_out':timed_out,'fatal':fatal,
        'elapsed_seconds':round(time.monotonic()-started,3),'command':list(map(str,command)),'log':str(output)}
