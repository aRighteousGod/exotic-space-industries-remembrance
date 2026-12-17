# Foam research and revised construction — November 8, 2026

**Selected route:** adapt FLIP Fluids' established foam/spray examples. The user
approved a simulation bake, superseding the earlier no-bake constraint. Blender
5.1.1 has no discovered installed FLIP addon. The official 1.8.8 demo runs from
isolated staging with no saved Blender preferences or global installation.

Official source archives are retained under
`output/meshy/geothermal/purge-foam-flip/sources/`, with URL/SHA-256/size receipts.
`FoamINTRO.blend` and `FF_OrangeSprinkler.blend` load successfully after the
addon's in-memory migration. Neither archive contains a license or text-block
license. Use them as settings references, not shipping geometry/material sources.
The demo's bundled material library and basic preset data carry MIT notices.

The [demo restrictions](https://github.com/rlguy/Blender-FLIP-Fluids/wiki/FLIP-Fluids-Demo-Addon)
include mesh-baked watermarks, unavailable Mixbox and excluded supplementary
premium example/preset packs. Preserve watermarks in evaluation evidence; a final
full/source-built addon needs a fresh bake. The official public source build is
documented; the packaged full addon currently starts at USD 79. No purchase is
authorized by the Meshy credit ceiling or has been made.

Current trial **`purge-flip-r4`** bakes all 48 frames at resolution 144 in 14.79
seconds. Four Factorio-preset poses render successfully with no preflight errors
(`render-reviewed`, exit 0). Hidden domain dependencies remain available to the
native point modifiers but are excluded from visible framing. Eight point-cloud
records include copied point counts/position hashes and conservative radii; their
empty evaluated mesh bounding boxes are explicitly not treated as evidence.
The initial r4 render wrote images but failed manifest serialization; use only
the corrected `render-reviewed` receipt for the passing tool verdict.

Appearance remains **not accepted**: the impact has connected flow, but its center
is too plate-like and its late decay becomes granular. The widened domain and
shorter spray lifetime remove the prior square boundary. A four-pose trial does
not prove a production loop, native radius, rescue visibility or completed tail.
All demo watermarks remain visible; no trial art was promoted.

The user supplied a legacy 1.0.9b ZIP and requested a thorough malware check.
[Security/compatibility report](flip-legacy-security-review.md): Defender finds
no threats in the archive or all 509 extracted files; 217/223 Python files match
official legacy source, with six version/preset differences. Native DLLs remain
unauthenticated. Registration in Blender 5.1 fails on missing `bgl`, before any
DLL is loaded. The user subsequently selected the scanned package in isolated
legacy Blender. Official portable 2.93.18 passes checksum, archive/extracted
malware scans and executable-signature checks. No paid software was purchased.

**Current full-package pilot:** `purge-flip-legacy-r3` bakes 48 original frames at
resolution 144 in 12.78 seconds. Legacy whitewater uses vertex instancing, not
geometry nodes. `freeze-purge-flip-legacy.py` realizes each native instance using
its evaluated world matrix and checks counts and coordinates. Thirty-two sampled
poses reopen without FLIP in Blender 5.1.1 and pass 513 transfer/visibility checks.
The current Factorio-preset temporal render completes 32 frames in 354.41 seconds
with exit 0 and clean preflight. All 13 declared empty tail frames are transparent.
Main review rejects the rectangular source remnant and early speckled decay;
do not call the bake, transfer checks or completed render final art acceptance.

The legacy engine lacks per-fluid lifetime and clamps spray speed/drag to 1/5.
These effective values are explicit in the generator and manifest. Optional
`--draining-tail` consumes the landed liquid sheet through an animated offline
outflow; whitewater expires through its native lifetime. This replaces the
indefinite puddle in low-resolution r2, which also failed framing at its old
auto-ortho maximum. No gameplay effect, fluid accounting or attack timing changes.

Historical trial `purge-flip-r2` uses a short slit-nozzle inflow, real impact floor,
64-cell resolution, six CPU threads and 48 frames at 30 fps. FoamINTRO informs
the 300/s wavecrest/turbulence rates and .2-1.5 energy-speed range. Its geometry
and materials are not copied. All 48 surface files were baked in 9.26 seconds;
its first four Factorio-camera poses were rejected. This is evaluation only,
not a complete sprite cycle or native appearance acceptance.

**Earlier user review:** the connected-surface pilot also reads as microbes.
Stop tuning invented bubble/cellular patterns. Surface r2 was prepared but not
rendered; no further full-cycle admission until an established source is chosen
and its baseline appearance is inspected. All local foam art remains rejected
or unverified staging, never shipping art.

## Established-source shortlist

1. [FLIP Fluids complete guide](https://flipfluids.com/complete-guide/): actual
   downloadable `FoamINTRO` example, Mastering FOAM tutorial and spray/bubble
   tutorial. Strongest motion baseline; requires verifying addon access and
   source-pack license, and changes the earlier no-simulation-bake constraint.
   The [official FAQ](https://flipfluids.com/faq/) permits commercial use of
   created content but distinguishes code licenses from example/media licenses.
2. [Soap Foam by DJ SOLANA](https://www.blendkit.com/asset-gallery-detail/217d7c37-554b-493a-9662-d9bd7cc1c12c/):
   listed free, 94.4 KiB procedural material, royalty-free, published July 2025.
   The [licensing FAQ](https://www.blendkit.com/docs/licenses/licensing-faq/)
   explicitly permits rendered 2D derivatives. Keep the downloaded material out
   of shipping; verify exact package terms before integration. Material alone
   does not establish splash motion or useful small-scale readability.
3. [Brackeys VFX bundle](https://brackeysgames.itch.io/brackeys-vfx-bundle):
   established CC0 particle/flipbook library (Kenney, Picster, Thomas Iche,
   CodeManu). A supplementary mist/spray candidate; no specific finished foam
   sprite has been verified in the downloaded files, which are not yet acquired.

[SideFX Whitewater](https://www.sidefx.com/docs/houdini/shelf/whitewater.html)
provides an established alternative with clumping, erosion and adhesion driven
by the liquid simulation; the vendor explicitly recommends starting from its
shelf tool. Not a reason to install or purchase another tool speculatively.
The selected official archives have now been downloaded and inspected as above.
No third-party example asset has been approved for shipping or promoted.

## Earlier technique research (not accepted artwork)

The user rejects r1–r3 sphere-based landing artwork as dots. Do not promote or
describe these revisions as accepted foam, even though r2 fixes empty endpoints.

Primary references consulted:

- [Blender Voronoi node](https://docs.blender.org/manual/en/4.5/modeling/geometry_nodes/texture/voronoi.html): distance-to-edge describes connected cell boundaries. The documentation explicitly covers the shader-node equivalent.
- [Blender Noise node](https://docs.blender.org/manual/en/4.5/compositing/types/texture/noise.html): multiple noise scales and extra coordinates permit evolving irregular fields.
- [Meta North Star foam implementation](https://github.com/oculus-samples/Unity-NorthStar/blob/main/Documentation/OceanShader.md#foam): separate broad coverage from detailed foam modulation.
- [Yingst, Alford and Parberry, 2011](https://ianparberry.com/research/seafoam/): foam dissipation should retain natural clusters rather than only uniformly fading.

Application here is an authored artistic inference, not an ocean simulation:
use a shallow continuous sheet, large connected coverage, distorted small cell
walls/pores, fine relief and eroding coverage. Expand a ragged splash boundary
within radius 2.5. Avoid isolated circles, a regular honeycomb or a uniform white
disc. Broad opacity and small porous detail serve different scales. Produce and
review four poses before another full native animation batch. Sources are used
for technique; no third-party art or shader code is copied.

`prepare-purge-foam-surface.py` owns this pilot. Earlier sphere sources/receipts
remain rejected evidence. Native action-preservation code is independent of this
visual revision; focused quick child `be4305cd960146958ded997bb826c364` passes
987 checks at tick 2200. This is not native foam appearance acceptance.
