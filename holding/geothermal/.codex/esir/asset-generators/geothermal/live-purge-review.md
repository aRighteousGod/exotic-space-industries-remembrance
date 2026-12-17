# Live purge inspection

`live-purge-review.py` opens a private managed Factorio session for visual inspection
of an unpromoted purge catalogue. It validates the catalogue's source/media hashes,
uses the production registrar in the private helper and asserts that both impact
intensities contain three top-facing variations. No shipping catalogue is changed.

The helper creates one turret and one enemy bloom root on a daylight surface.
It replenishes fluid and restores target health so native firing can continue.
The **Fire / Stop** button toggles firing; restarting uses ordinary native stream
behavior. The helper never selects an impact variation or creates splash entities.
The engine chooses from the complete variation inventory. Repeated choices remain
possible. The fixture records actual damage, loaded variation counts, sustained
creation probability/opacity and the resolved spine shift and scale.

Run the driver in a hidden background process; its Factorio child is deliberately
visible. Pass `--catalogue <native-catalogue.json>` and a fresh `--status <path>`.
The status progresses through preparing, loading, firing and closed/error. The
driver leaves the managed view active until the user exits Factorio, then validates
inputs and attempts normal managed closeout. Do not close or clean the live view
while the client uses it. A protected closeout failure must remain visible.

This is an unlimited-supply inspection fixture, not finite-supply balance,
performance, multiplayer or shipping acceptance. Human appearance findings must
be recorded separately from its native firing marker.
