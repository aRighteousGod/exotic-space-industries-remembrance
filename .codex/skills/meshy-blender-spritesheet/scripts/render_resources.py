"""Shared render budget; also installable as the private ESIR resource-policy add-on.

Thread limits govern Cycles. Windows affinity also bounds CPU work done by scene
evaluation, denoising and compositing; priority yields to normal desktop processes.
This is process-local, not a system setting or a guarantee against memory/GPU stalls.
"""
import argparse
import ctypes
import math
import os
import sys

try:
    import bpy
except ImportError:
    bpy = None

bl_info = {"name": "ESIR Render Resources", "author": "ESIR", "version": (1, 0, 0),
           "blender": (5, 3, 0), "category": "Render",
           "description": "GPU defaults, no CPU co-rendering, and a desktop CPU reserve"}


def add_resource_arguments(parser):
    parser.add_argument("--cycles-compute-device", choices=["auto", "cpu", "cuda", "optix", "hip", "oneapi", "metal"], default="auto", help="Prefer an available GPU; CPU co-rendering is disabled.")
    parser.add_argument("--cpu-reserve-percent", type=float, default=10.0, help="Reserve at least this percentage of logical CPUs (default 10).")
    parser.add_argument("--cpu-threads", type=int, help="Optional lower CPU worker limit; cannot exceed the reserved budget.")


def thread_budget(logical_cpus, reserve_percent=10.0, requested=None):
    if not math.isfinite(reserve_percent) or not 0 < reserve_percent < 100:
        raise ValueError("CPU reserve must be greater than zero and less than 100 percent")
    if requested is not None and requested < 1:
        raise ValueError("CPU threads must be positive")
    reserved = max(1, math.ceil(logical_cpus * reserve_percent / 100))
    budget = max(1, logical_cpus - reserved)
    return min(budget, requested) if requested is not None else budget


def blender_cli_threads(argv):
    """Respect Blender's lower -t/--threads setting before the script separator."""
    argv = argv[:argv.index("--")] if "--" in argv else argv
    result = None
    for index, value in enumerate(argv[:-1]):
        if value in ("-t", "--threads"):
            result = int(argv[index + 1])
    return result if result and result > 0 else None


def configure_cpu_budget(args, scene):
    logical = os.cpu_count() or 1
    requested = getattr(args, "cpu_threads", None)
    limits = [n for n in (requested, blender_cli_threads(sys.argv)) if n is not None]
    if scene.render.threads_mode == "FIXED":
        limits.append(scene.render.threads)
    reserve = getattr(args, "cpu_reserve_percent", 10.0)
    threads = thread_budget(logical, reserve, min(limits) if limits else None)
    report = {"logical_cpus": logical, "reserve_percent": reserve,
              "threads": threads, "threads_mode": "FIXED", "priority": None,
              "affinity_mask": None, "affinity_cpus": None}
    if os.name == "nt":
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.GetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t)]
        kernel.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
        kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        kernel.GetPriorityClass.argtypes = [ctypes.c_void_p]
        handle = kernel.GetCurrentProcess()
        process_mask, system_mask = ctypes.c_size_t(), ctypes.c_size_t()
        if not kernel.GetProcessAffinityMask(handle, ctypes.byref(process_mask), ctypes.byref(system_mask)):
            raise ctypes.WinError(ctypes.get_last_error())
        allowed = [i for i in range(ctypes.sizeof(ctypes.c_size_t) * 8) if process_mask.value & (1 << i)]
        threads = min(threads, len(allowed))
        mask = sum(1 << i for i in allowed[:threads])
        if not kernel.SetProcessAffinityMask(handle, mask):
            raise ctypes.WinError(ctypes.get_last_error())
        # Never raise a process that was already intentionally idle.
        priority = kernel.GetPriorityClass(handle)
        if priority != 0x40 and not kernel.SetPriorityClass(handle, 0x4000):
            raise ctypes.WinError(ctypes.get_last_error())
        report.update(threads=threads, affinity_mask=hex(mask), affinity_cpus=threads,
                      priority="IDLE" if priority == 0x40 else "BELOW_NORMAL")
    scene.render.threads_mode = "FIXED"
    scene.render.threads = threads
    return report


def configure_cycles_device(args, scene):
    requested = getattr(args, "cycles_compute_device", "auto")
    report = {"requested": requested, "include_cpu": False, "selected": "CPU",
              "scene_device": "CPU", "devices": [], "warnings": []}
    prefs = bpy.context.preferences.addons.get("cycles")
    if not prefs:
        scene.cycles.device = "CPU"
        report["warnings"].append("Cycles preferences unavailable; using bounded CPU rendering.")
        return report
    prefs = prefs.preferences
    prefs.refresh_devices()
    available_types = [row[0] for row in prefs.get_device_types(bpy.context)]
    candidates = ["OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"] if requested == "auto" else [requested.upper()]
    selected, active_ids = None, set()
    # Preferences retain entries for old hardware. Query currently present devices
    # before choosing a backend or enabling entries from that persistent collection.
    for kind in candidates:
        if kind not in available_types:
            continue
        ids = {d.id for d in prefs.get_devices_for_type(kind) if d.type == kind}
        if ids:
            selected, active_ids = kind, ids
            break
    if requested == "cpu":
        selected = None
    if selected:
        prefs.compute_device_type = selected
        prefs.refresh_devices()
    for device in prefs.devices:
        device.use = bool(selected and device.type == selected and device.id in active_ids)
    scene.cycles.device = "GPU" if selected else "CPU"
    if requested != "cpu" and not selected:
        report["warnings"].append("No requested GPU found; using bounded CPU rendering.")
    report.update(selected=selected or "CPU", scene_device=scene.cycles.device,
                  devices=[{"name": d.name, "type": d.type, "use": bool(d.use)} for d in prefs.devices])
    return report


def configure_render_resources(args, scene):
    report = {"cpu": configure_cpu_budget(args, scene)}
    if scene.render.engine == "CYCLES":
        report["cycles_device"] = configure_cycles_device(args, scene)
    return report


def _load_defaults(_=None):
    args = argparse.Namespace(cpu_reserve_percent=10.0, cpu_threads=None, cycles_compute_device="auto")
    for scene in bpy.data.scenes:
        configure_cpu_budget(args, scene)
        configure_cycles_device(args, scene)


def _render_budget(scene, _=None):
    # Respect a deliberate CPU-only scene selection; never enable hybrid rendering.
    configure_cpu_budget(argparse.Namespace(cpu_reserve_percent=10.0, cpu_threads=None), scene)
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:
        for device in prefs.preferences.devices:
            if device.type == "CPU":
                device.use = False


if bpy:
    _load_defaults = bpy.app.handlers.persistent(_load_defaults)
    _render_budget = bpy.app.handlers.persistent(_render_budget)


def register():
    if _load_defaults not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_load_defaults)
    if _render_budget not in bpy.app.handlers.render_init:
        bpy.app.handlers.render_init.append(_render_budget)
    # Add-on registration runs with restricted bpy.data; defer scene access.
    if not bpy.app.timers.is_registered(_load_defaults):
        bpy.app.timers.register(_load_defaults, first_interval=0.1)


def unregister():
    if bpy.app.timers.is_registered(_load_defaults):
        bpy.app.timers.unregister(_load_defaults)
    for handlers, callback in ((bpy.app.handlers.load_post, _load_defaults),
                               (bpy.app.handlers.render_init, _render_budget)):
        if callback in handlers:
            handlers.remove(callback)
    # Restart Blender to release this process's affinity; no machine setting changed.
