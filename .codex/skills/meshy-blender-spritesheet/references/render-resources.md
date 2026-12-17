# Rendering without exhausting the desktop

The maintained preset, procedural and diagnostic renderers share
`scripts/render_resources.py`. They select an available Cycles GPU (OptiX, CUDA,
HIP, oneAPI or Metal), with **CPU co-rendering disabled**. Explicit
`--cycles-compute-device cpu` uses the CPU alone. Check manifest
`render_resources` and `cycles_device` records for the selected device; choosing
the Cycles engine by itself does not select a GPU.

The default CPU reserve is 10%, rounded up to whole logical CPUs, with at least
one left available where the machine has more than one. On this workstation's
16 logical CPUs, rendering uses at most **14**. `--cpu-reserve-percent 25` leaves
four available; `--cpu-threads 6` requests a lower limit. Lower existing fixed
scene limits and Blender `--threads`/`-t` limits are preserved. The same options
are available as `cpu_reserve_percent`, `cpu_threads` and
`cycles_compute_device` in each asset-pipeline render section.

Windows render processes also receive a startup affinity assignment and
Below Normal scheduling priority. Affinity can change inside the process; it is
not proof of the number of workers currently executing. The fixed Blender thread
setting controls render parallelism. These settings affect that Blender process
only; they do not change Windows power plans, security policy or other applications.
Other platforms receive the Blender thread limit without this Windows process policy.
CPU headroom does not guarantee freedom from GPU saturation, paging or excessive
scene memory use. Run expensive jobs sequentially; multiple processes can still
compete for the same resources.

The user explicitly rejected continuous affinity monitoring on November16.
Do not launch an external watcher or repeatedly force a mask. The installed
Blender build's [Cycles task scheduler](https://github.com/blender/blender/blob/02f0899d78e374b63e7181d9061e1f7ab03419cc/intern/cycles/util/task.cpp)
uses the configured thread count as TBB's maximum parallelism. A full process
affinity mask does not establish that this worker budget was ignored.

No machine-wide environment changes or CPU co-rendering are introduced. Keep
active render inputs frozen; apply implementation changes to subsequent jobs.

The private Blender 5.3 profile enables the same file as the **ESIR Render
Resources** add-on. It applies GPU-only defaults when loading a file and enforces
the CPU budget at render initialization. A deliberate CPU-only selection after
loading remains CPU-only. It has no MCP listener or server startup behavior.
Original scene files and other Blender profiles are preserved. To remove the
interactive policy, disable that add-on and restart Blender to release its
process affinity. Command-line renderers still apply their own explicit budgets
even with factory preferences.

For MCP/manual work outside the installed profile, import `render_resources`
from this skill's `scripts` directory and call
`configure_render_resources(argparse.Namespace(cpu_reserve_percent=10,
cpu_threads=None, cycles_compute_device="auto"), bpy.context.scene)` before a
heavy render. Do not turn CPU co-rendering back on unless the user changes that
choice. Manifests and fresh render checks are the authority for actual device use.

Blender documents [fixed rendering thread counts](https://docs.staging.blender.org/manual/en/latest/render/cycles/render_settings/performance.html)
as a way to retain computer responsiveness during rendering.
