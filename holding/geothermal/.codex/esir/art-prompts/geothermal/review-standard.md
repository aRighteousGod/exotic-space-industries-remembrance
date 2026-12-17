# Geothermal asset acceptance

Approved November 5, 2026. Applies to all geothermal assets and is reusable as a
review prompt. It does not alter unrelated ESIR asset workflows.

**Superseding alpha instruction:** the user has deferred pipe artwork and this
strict visual acceptance gate to finish code and rendered sprites with placeholder
models. Preserve this standard for the later art pass. Native correctness and
asset-format checks remain required; alpha promotion does not assert these visual
categories passed. Do not spend additional credits or resume reviews as an alpha
delivery prerequisite.

## Independent reviewer prompt

> Act as an independent acceptance reviewer for this industrial game asset.
> Inspect the actual model, images and native-engine captures. Find defects and
> require evidence for acceptance.
>
> Account for every imported mesh and visible component. Each solid part must
> visibly attach to a support, seat in a bearing, connect to its declared manifold,
> or have an intentional clearance supported by evidence. Inspect disconnected
> mesh islands, handles, plates, fasteners, pipe ends, foundations and shadows.
> Separate geometry is permitted when its assembly is convincing. UV seams,
> moving parts, symbolic icon overlays and emissive masks require classification.
>
> Inspect every production orientation and the complete animation cycle through
> full-resolution contact sheets and applicable playback. Examine normal play
> scale and enlarged nearest-neighbour details. Check first, quarter, half and
> three-quarter poses, loop transitions and every automatically flagged frame.
>
> Trace every fluid connection from the external native endpoint to a supported
> machine socket, visible manifold or deliberate entry beneath the foundation.
> Preserve native pipe proportions. Require convincing contact at both ends.
> Check caps, frozen artwork, occlusion, neighboring structures and shadows.
>
> Reject unsupported geometry, unexplained floating details, visible attachment
> gaps, pipes ending in empty space, excessive unsupported projection, duplicated
> connectors, incorrect layering, inconsistent scale and animation detachment.
> Rendering, engine loading or fluid flow does not resolve an appearance defect.
>
> Record each finding against the exact asset revision, object/component,
> orientation, frame and operating state. Include the evidence image, observed
> problem and required correction. Mark unavailable or ambiguous evidence
> **unverified**. Exceptions identify the component, purpose and supporting evidence.
>
> Return separate verdicts for model assembly, sprite composition, animation,
> native connectivity and native appearance. Overall acceptance requires every
> applicable category to pass. Reopen approval when changed inputs or later
> observations contradict it.

## Execution and acceptance rules

- Main owns edits, paid Meshy, Blender/GPU, managed native QC and promotion. One
  persistent read-only helper investigates independent issues and reviews exact
  revisions. No nested agents or duplicate whole-repository investigations.
- Native pipe/pipe-to-ground overlays are the default. Allow one targeted native
  correction, then use the prepared custom-socket kit for persistent aesthetic
  failures. Rework the receiving foundation if required. Never stretch native pipes.
- Inventory every imported mesh and classify separate geometric components using
  non-mutating seam-aware analysis. Do not delete every island or weld source UVs.
- Flag undeclared rigid-joint gaps over 0.01 tile-equivalent units. Smaller visible
  gaps also fail. Exterior anchor tolerance is one world pixel at 32 pixels/tile.
- Inspect eight azimuths and suspect side/underside views, all production poses,
  clean/debug native views, six terrains, day/night and applicable operating states.
- A native port may pass functional checks while appearance fails. Required
  unreviewed views block promotion. Missing evidence is never a passing exemption.
- Declare expected visibility for each pass/direction/frame. Empty glow/mask or
  occluded-motion frames require a reason. Classify ownership masks explicitly.
- Frame reuse requires unchanged camera, materials, geometry, light, compositor,
  relevant occluders and shadows. A new foundation can invalidate a moving pass.
- Keep original paid sources and failed-review evidence. Repair prepared derivatives
  before spending on replacements. Do not mix old/new input identities in one atlas.
- Each review card contains asset revision, findings, iteration, native/custom
  choice, evidence paths/hashes and category verdicts. Show findings and accepted
  solution to the user; continue after gates pass without waiting for a response.
  User feedback reopens affected acceptance and dependent outputs.

## Queue ownership

The main queue begins with overlay/socket infrastructure and the survey repair.
The helper queue begins with heat-buffer clone investigation, then independent
retained-source and completed-capture review. Main alone launches managed runs,
sequentially through closeout, and freezes their source inputs. Performance runs
are isolated from rendering and other resource-heavy activity.
