# Fluid rupture pollution attribution

Run through `scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite fluid-rupture-pollution`
or `-Task qc-targeted -Suite fluid-rupture-pollution -Strict` on exact Factorio 2.1.24.

The private adapter retains the production event dispatcher. Native tank deaths
exercise all four fidelity modes on pollution and spore surfaces, plus an empty
pollutant surface. Native fluid-safety registration/service covers lava, chemical,
cryogenic and data cases. A private export exercises the non-lava thermal producer
on a native carrier; a controlled underground effect tests follow-through without
another fuel-bearing entity death. Native fire emissions remain separately owned.

Immediate physical pollution is compared with the existing independent formula;
statistics are checked after ticks advance, never compensated with a second
emission. The checkpoint starts another cinematic rupture after prior totals pass;
ordinary reload drains its remaining rings and checks the saved total exactly once.
The final-data fixture checks the hidden identity, icon/name and unchanged fire
emission fields. This is focused attribution coverage, not a port or acceptance of
the historical general rupture helper, multiplayer, performance or rendered UI.

For the separate native graph inspection, run
`python -B scripts/qc/fluid-rupture-pollution/review.py`. It stages a private
single-player scenario, emits pollution through a real tank death and opens
production statistics. Select Pollution and inspect the Fluid ruptures icon/name.
The client overwrites one native `graph.png` every two seconds while the statistics
window is open. After reviewing the image, write `review-approved.json` with a
`review_note` beside the printed managed evidence path. The script validates the
numeric ready marker, preserves that image and closes only its own client and run.
Without explicit review it times out as failed; this is not an unattended GUI test.

## Verification — 2026-11-16

- Exact Factorio 2.1.24 strict targeted acceptance: **OK**. Scoped static checks,
  final data and native cases passed under parent run
  `2b5e2355bab64e6ea22418913554c783`.
- Native run `c997c7a97a8b4a1fb20145cd630f39bf`: 150 candidate checks, 150 checkpoint
  checks and 80 ordinary reload checks passed. The saved scripted totals were
  22.11111111111111 pollution, 7.407407407407407 spores and zero on the surface
  without a pollutant. These are fixture totals, not new gameplay constants.
- Final-data run `788f9ddb8ba840a59537561aaa38b8c4` returned OK with no errors or
  warnings. All 22 native-runner host checks passed; all eight locale labels match
  their help text. The new identity's final icon/name/hidden fields and the
  inherited fire emission fields passed the native data assertions.
- Managed evidence is retained in each run's `evidence.zip` and
  `evidence-index.json` under `.factorio-qc/managed/`; task-owned runs are closed.
- **Rendered graph review remains unverified.** The Computer Use app-access
  request timed out. Graphical run `d31977f239e7450495c16bf59cebf3af` retained a
  passing numerical ready marker, but no reviewed graph image; it closed as a
  failed visual review. Do not treat that marker as appearance acceptance.
- Separate whole-repository audits reported existing beacon-profiles blueprint
  ownership gaps and a gate-estimator header gap. No touched module had a header
  or blueprint ownership finding. This work does not claim full QC, multiplayer
  or performance acceptance.
