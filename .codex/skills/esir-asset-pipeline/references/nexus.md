# NeXus effects

Use the global `$blender-nexus` skill for simulation, inspection, direct GLSL,
caching and independent transfer. It defaults to `~/.codex/skills/blender-nexus`;
pass --skill for another installation. Its qualification reference lists tested
beta capabilities. Build through normal Blender 5.3's event loop and MCP.

Keep durable recipes in `.codex/esir/asset-generators/`. Register new cache and
qualification output through housekeeping; preserve originals, manifests and review
media outside shipping folders. Do not put the licensed extension in asset bundles.

```powershell
python .codex/skills/esir-asset-pipeline/scripts/nexus/run_nexus.py `
  --input <effect.blend> --output <new-output-directory> `
  --asset-name <no-prefix-name> --passes object,shadow --plan
```

Remove --plan to verify in clean Blender and render the single-direction pose
sequence through factorioRenderingPreset_v4.blend. Choose additional supported
passes explicitly, then use normal render-bundle export and staged QA. The adapter
preserves transforms (--no-normalize), uses shared GPU-only rendering, reserves
10% CPU capacity and leaves CPU co-rendering off.

Pass `--quality ultra` for the shared4096-sample/2x production profile; final and
smoke remain available. Explicit transparency overrides survive quality setup.
With explicit user authorization, `--gpu-memory-policy all-available` removes the
adapter's fixed desktop VRAM reserve for that job. Default `reserved` behavior is
unchanged. Simulation/transfer calls need the matching `memory_policy` argument;
the render option does not silently alter existing caches or native preferences.

Preset framing includes native points/curves/volumes and meshes. Point bounds
include radii; declared empty mesh poses do not distort framing. Material cleanup
stays opt-in. Do not replace points with low-poly spheres to satisfy mesh-only code.

The transfer manifest retains FPS and selected-frame mapping. One selected pose
becomes one sprite frame; this is not necessarily a continuous real-time animation.
Author explicit nonuniform/directional mappings in the asset generator.
Source FPS/base and unit scale are passed to the preset scene and render manifest.
Use --initial-angle and --ortho-scale for reviewed framing; defaults retain the
usual preset 90-degree angle and scale 6. The bounded liquid fixture uses 0 and 2.4
to show its broad impact surface while preserving the source geometry scale.

Solver correctness requires native evidence separately from a successful preset
render. No gameplay edits, promotion, version bump or full Factorio QC accompany
this toolchain workflow.

For procedural presentation derivatives, explicitly seed Blender's
`mathutils.noise` before using `noise_vector`. Its vector offsets depend on the
module seed, whose default is wall-clock time, even with `PERLIN_ORIGINAL`.
Use a recorded nonzero seed (zero also selects time). Check matching source poses
in separate processes and sparse/full preparations before reusing rendered frames.

Layered transparent effects may request `--transparent-bounces` explicitly through
the adapter. Omission preserves the preset; the render manifest records both the
resolved value and override. Compare changed and unchanged settings on identical
poses before attributing dark tail pixels to ray exhaustion. A higher budget is
not an appearance exemption and can increase render cost.

For combined fluid/foam recipes, retain original-bake native witnesses and compare
them with cache playback before transfer. Basic caches omit channels; select All
or qualify the required subset explicitly. See the NeXus skill's current export
limitations, including the purge's guarded generator-disabled playback and native
color-alpha exception. A required attribute merely existing after replay is not
proof it matches the simulation.

Inspect evaluated GeometrySet components rather than inferring them from the
source object's Blender type: a mesh object can produce a point cloud through
geometry nodes. Require meaningful nonempty populations and compare them against
native counts; two empty inspections are not fidelity evidence. Preserve rejected
diagnostics with a clear invalidation record instead of rewriting them as passes.
