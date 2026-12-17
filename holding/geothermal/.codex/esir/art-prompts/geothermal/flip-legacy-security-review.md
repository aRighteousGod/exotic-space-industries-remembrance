# FLIP Fluids 1.0.9b package review

Reviewed November 8, 2026 at the user's request, before using the Downloads ZIP.
This is a scoped malware/compatibility assessment, not a guarantee of safety or
an authentication of third-party binaries. No full-system scan was requested.

## Identity and scans

- File: `C:/Users/Theorun/Downloads/DesignOptimal.com - Blender Market - Flip Fluids v1.0.9b.zip`
- SHA-256: `6710914ab5752e7bd2559927a049f08b137bb9872a19e9dbeeb12eb02b269666`
- Size: 24,706,825 bytes.
- Microsoft Defender 4.18.26100.4; verified Microsoft-signed scanner.
- Signature update completed; definitions 1.463.191.0, updated
  `2026-11-08T06:38:16Z`; real-time protection and antivirus enabled.
- Custom archive scan returned exit 0 and explicitly reported no threats.
- Complete extraction: 509 files, 62,510,924 bytes. Every member was read with
  CRC validation; no encrypted members, symlinks or escaping paths were allowed.
- Custom scan of all extracted files returned exit 0 and no threats.
- `-DisableRemediation` makes this Defender custom scan include archives and
  ignore file exclusions while retaining findings without modifying files.

An initial long-path extraction stopped partway. Its partial scan is explicitly
marked incomplete and superseded by the complete short-path payload scan. Do not
cite the partial receipt as complete coverage.

Receipts, inventories and comparisons:
`output/meshy/geothermal/purge-foam-flip/security-1.0.9b/`.
Complete staged payload: `output/flip109-review/payload/`.
The original Downloads ZIP is unchanged. Promotional URL shortcuts were never
opened. No addon was installed into the user's Blender directories.

## Source and native-code assessment

Compared all 223 Python files (active code plus bundled source) with official
[legacy tag 0.0.9b](https://github.com/rlguy/Blender-FLIP-Fluids/tree/6977ed7c2b7abc938935b4515185637ec14a59fe).
217 match exactly after newline normalization. Six differ: two generated version
substitutions and two preset-enablement changes, each duplicated in bundled
source. All 111 active Python files match their bundled source counterparts.
Independent AST/static review found no credential harvesting, startup
persistence, encoded payload decoding or downloaded-code execution.

The old addon has an explicit HTTP update-information request and user-invoked
Blender/batch launchers. They are not evidence of hidden malware, but should not
be invoked on untrusted network responses or existing batch files.

Both Windows engine DLLs are unsigned; no authentic vendor checksum was found:

- `libblpyfluidrelease.dll`:
  `4c6aa7819834b1e0007c5a31da94f6c2b5594790e1f8241aae7a9d490cd27ea4`
- `libblpyfluiddebug.dll`:
  `52abb994a74e0f8c61e72d02256ecc89eb61af9ba5738a1261b6a202e807a6b0`

Defender scanned these files. Python/source agreement does not prove that the
compiled DLLs were built from that source. Native binary authenticity remains
unverified. After the user's explicit legacy-route selection, the release DLL
was executed in the isolated portable setup described below. The earlier scan
and guarded 5.1 probe preceded that authorization and execution.

## Compatibility verdict

A disposable factory-startup Blender 5.1.1 process attempted registration with
automatic embedded scripts disabled and audit guards against native DLL loading,
network connection and process launch. It failed at
`operators/draw_grid_operators.py:17`: `ModuleNotFoundError: No module named 'bgl'`.
No guarded action occurred and no preferences were saved. The diagnostic is not
a general-purpose security sandbox.

The [official release history](https://github.com/rlguy/Blender-FLIP-Fluids/wiki/Release-Notes)
dates 1.0.9b to April 6, 2021. This package cannot run unchanged in the current
Blender 5.1 pipeline. A current official source build is preferred; using this
legacy package requires a separate compatible Blender environment. The user has
explicitly selected the scanned 1.0.9b package in isolated legacy Blender after
being informed of the remaining binary provenance uncertainty. Proceed with
official portable Blender 2.93.18, task-local configuration/scripts/data paths,
factory startup and embedded scripts disabled. This separates installations and
preferences; it is not an operating-system security sandbox. Preserve the scanned
source payload and use a disposable working copy for the addon's local markers.
No paid software was purchased and no shipping art was promoted.

## Selected legacy execution

Official portable Blender 2.93.18 comes from
[Blender's release archive](https://download.blender.org/release/Blender2.93/).
Its 220,561,183-byte Windows ZIP matches the published SHA-256:
`93ba8c88fd31c21378efa30242450c12d7f6420a3f66f9c6bcf99abfa6020e08`.
Defender reports no threats in the ZIP and all 4,496 extracted files, using
definitions 1.463.191.0 with exclusions ignored. `blender.exe` has a valid
Authenticode signature. Receipts live under `output/flip109-review/toolchain/`.

The task-local addon copy contains 500 hash-matched source/payload files. Nine
promotional URL shortcuts and 57 generated 5.1 bytecode-cache files are excluded.
No downloaded source is patched. The portable launch wrapper uses separate
`BLENDER_USER_CONFIG`, `BLENDER_USER_SCRIPTS` and `BLENDER_USER_DATAFILES`, factory
startup and disabled embedded scripts; no preferences are saved. Legacy save
thumbnails are disabled after the first trial's blocked home-cache write attempt.

The VS Code interruption happened before a solver job or bake receipt existed.
The first retry exposed PowerShell's stop-on-native-stderr behavior; the wrapper
now retains the full diagnostic stream and checks the process exit code.
`purge-flip-legacy-r2` then completed 48 native solver frames in 7.31 seconds.
The refined r3 completed 48 frames at resolution 144 in 12.78 seconds. Its
32 sampled poses pass 513 geometry/visibility checks in factory Blender 5.1.1
without loading the addon. This establishes the tool bridge, not final appearance.
