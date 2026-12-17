# FLIP 1.8.9 / Blender 5.3 build and rollback

Validated on Windows x64 on 2026-11-10. This is a private workstation toolchain
upgrade; it changes no Factorio gameplay, mod version or shipping graphics.

## Pinned inputs

- Public FLIP source: [`838988ed13ad46114fec2168d7a94723bdfc4d9a`](https://github.com/rlguy/Blender-FLIP-Fluids/tree/838988ed13ad46114fec2168d7a94723bdfc4d9a), labelled **1.8.9 GitHub Release 2026-11-10**.
  Original ZIP SHA-256: `ecd7a40c76ee7cec26608f8a6785db64dd2006a7c4831e02e35d9cdab3fb851b`.
  The `v1.8.9` tag is the separate demo, not this source revision.
- Blender 5.3.0 Windows x64 ZIP: `3ac567a63d59d9934f7b9213bfb27ba05760e1fb366f8f55c381573ec3eabfa8`.
  Official download host returned HTTP 403; the published checksum agreed across
  Berkeley, RWTH Aachen and dotsrc mirrors. The Berkeley download matched it.
  Installed executable SHA-256: `6670c69fbb562c0fd1fae1e35f5413a90781cdf7d44af151ee4c9c3b82a38174`, with valid Blender Foundation Authenticode signature.
- MSYS2 base `2026-09-27`: `ea2f31a0b6ade63914ce441ffb022f0f6aa96982bfefa2326460a26d5fb01322`.
- UCRT64 packages: GCC **16.2.0-6**, OpenMP/libgomp **16.2.0-6**, CMake **4.4.5-1**,
  Make **4.4.1-5**, Alembic **1.8.12-1**, Imath **3.2.3-3**. Full resolved versions
  and cached package hashes are in `output/flip189/evidence/toolchain-packages.json`.
- MCP server **mcp-for-blender 2.2.7**. Matching add-on source commit:
  `2e4b0bc294694b1570d76ed01be657c22e6d02a0` (add-on version 1.8, protocol 15).
  The add-on's version differs from the Python server package version by design.

Original downloads, source, toolchain and build logs are retained under
`output/flip189/`. The native compiler uses upstream AVX2/FMA release flags.

## Reproduce the build

Use an isolated MSYS2 UCRT64 prefix. Initialize/populate its package keyring,
perform the core update, restart MSYS2, then finish the update. Install:

```text
pacman -S --needed mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-libgomp mingw-w64-ucrt-x86_64-cmake mingw-w64-ucrt-x86_64-make mingw-w64-ucrt-x86_64-alembic mingw-w64-ucrt-x86_64-imath
```

`libgomp` is a separate optional GCC package in this toolchain and is required by
upstream FLIP's OpenMP link. For an exact-version rebuild, restore the retained
base archive and use the cached packages matching the package receipt, verifying
their hashes/signatures. Do not substitute whatever versions a later `-Syu` resolves.

Run from the repository root, choosing a new build directory:

```powershell
$builder = '.codex/skills/esir-asset-pipeline/scripts/flip/build_source.py'
$source = 'output/flip189/source/Blender-FLIP-Fluids-838988ed13ad46114fec2168d7a94723bdfc4d9a'
$prefix = 'output/flip189/toolchain/msys64'
$build = 'output/flip189-rebuild/build'
$evidence = 'output/flip189-rebuild/evidence'
python $builder --source $source --msys $prefix --output $build --evidence $evidence --stage configure
python $builder --source $source --msys $prefix --output $build --evidence $evidence --stage compile
python $builder --source $source --msys $prefix --output $build --evidence $evidence --stage package
```

The helper invokes upstream CMake in Release mode with `WITH_ALEMBIC=ON`,
`WITH_MIXBOX=OFF`, `DISTRIBUTE_SOURCE=ON` and six parallel compiler jobs. It changes
only the child process PATH, records the commands, resolves DLL imports recursively,
and includes dependency notices. Upstream generates a random support identifier
and timestamps, so replay is reproducible in inputs/options, not guaranteed to be
byte-for-byte identical.

Final ZIP: `output/flip189/artifacts/flip-fluids-1.8.9-GitHub-windows-x64.zip`.
SHA-256: `b0a81c85ed8224a01dfb88901383636a86392e75aa220c3fb07a06a58581338b`.
It contains both native engines, eight required dependency DLLs, public source
and license notices. Private legacy materials/presets are not included.

Some raw preset setting files are byte-identical to the legacy install because
upstream also publishes them under MIT. The custody audit checks those against
the original pinned source ZIP. It excludes all private-only material files and
converted material/preset scenes from the add-on ZIP.

Windows Controlled Folder Access required manual application allowances during
this build. The user granted those through Windows Security; no Defender setting
was disabled or changed by the scripts. `evidence/` retains the failed attempts
and successful retries. A zero pacman exit alone was insufficient: certificate
and help-index hooks were checked and rerun after their executables were allowed.

## Installation and verification

Blender is installed beside 5.1 at `C:\Program Files\Blender Foundation\Blender 5.3`.
The verified ZIP passed isolated install/enable, native version/load checks with a
clean PATH, restart and reopen before installation in the separate regular 5.3
profile. The profile copies 5.1 preferences/extensions; it does not modify 5.1.

The generic asset pipeline and maintained sniper preview launcher now default to
5.3. The preview launcher accepts `-BlenderExe` for historical reproduction.
Asset-specific dated/revisioned generator dossiers retain their original engine
pins, as do receipts and historical reproduction instructions; they are not a
substitute for the updated generic rendering defaults.

Native evidence includes bounded 24-frame impact and 40-frame fluid-lifetime
fixtures, full cache inventories, selected empty/nonempty pose transfer, named
attribute hashes, clean Blender verification and a four-pose Factorio preset
render with separate passes. The cube/procedural smoke checks and animated
Alembic/USD reopen checks passed. The bundled FLIP Alembic engine also exported
three cache frames and Blender reopened the resulting geometry.

Transfer verification passed 137 checks for each fixture; separate negative
checks rejected both changed and missing `flip_lifetime` attributes. Five native
render checks verified GPU-only selection, CPU-only rendering, default 14-thread
limits and an explicit four-thread limit. The selected GPU is the GTX 1080 using
OptiX. All maintained render paths use the [shared resource policy](../../meshy-blender-spritesheet/references/render-resources.md),
including Windows process affinity and Below Normal priority. The regular 5.3
profile also enables the private ESIR Render Resources add-on; a separate-process
reopen verified its defaults and preservation of deliberate CPU-only selection.

MCP uses `%USERPROFILE%\.codex\tools\blender-mcp.cmd`, pinned to
`uvx mcp-for-blender==2.2.7`, localhost 9876 and disabled telemetry. The 5.3 add-on
owns startup; the old custom autostart file was excluded from the copied profile.
The live client checked protocol agreement, inspected the disposable 5.3 scene
and retrieved a viewport image. Meshy 0.6.0 registered, imported a local GLB and
answered its local bridge status endpoint; no generation service was called.

Private materials/preset results and limits are described in [FLIP fluids](flip-fluids.md).
The per-preset templates were checked for saved settings and shader dependencies,
not baked as new production effects. Existing third-party extensions copied from
5.1 remain installed; UI-only extensions can log GPU-context errors in background
mode. Deterministic ESIR jobs use factory startup and isolated profile directories.

All 19 private materials rendered and received a contact-sheet review. Eighteen
rendered without a shader-limit warning; `FF Water (ocean volumetric)` exceeds
Cycles' closure limit (67 > 64), so its production use is deferred pending shader
revision. Its converted copy and original remain available. This does not affect
the tested liquid engine or the new pipeline's own validation materials.

Final artifact hashes and the native-cache archive are indexed in
`output/flip189/delivery-manifest.json`. Standalone frozen scenes and render scenes
live in `artifacts/`; selected images, manifests, logs and comparisons live in
`evidence/`. Extract `artifacts/validation-scenes.zip` into
`output/flip189-work` to restore the native fixtures' recorded cache paths.
Private licensed material review and per-preset results are in
`output/flip189/private-assets/README.md`.

## Rollback

1. Close the new 5.3 session after saving any new work you want to keep.
2. Start the preserved `C:\Program Files\Blender Foundation\Blender 5.1\blender.exe`.
   Its original user profile and legacy MCP autostart remain intact.
3. Restore only the MCP launcher/cache if needed from
   `output/flip189/evidence/blender-mcp-original.cmd` and
   `blender-mcp-original-addon.py` to their matching `.codex/tools/` files.
4. Select the original `output/flip109-review/toolchain-profile.json` for the
   legacy FLIP backend. It still uses Blender 2.93.18 for baking/freezing and
   Blender 5.1.1 for rendering. Set an asset spec's explicit Blender executable
   to 5.1 when reproducing an old render; historical receipts were not rewritten.
5. Keep new 5.3 scenes as copies. Do not overwrite old scenes/profiles to attempt
   a downgrade. The private originals and all license notices remain available.

Do not run two MCP listeners on port 9876 simultaneously. Blender's new add-on
detects an occupied port and skips startup rather than replacing the listener.
