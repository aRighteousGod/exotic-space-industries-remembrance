<a id="contract"></a>
# PARALLAX radar integration

ESIR registers its original radar identities and research branches with the PARALLAX data-stage API. PARALLAX owns the bodies, helpers, scanning, wiring, GUI, and the fleet's saved state. ESIR supplies progression, schedules its fleet and publishes its rebuild status to Administration.

## Implementation sources

- [sweeping-radar.lua](../../../exotic-space-industries-remembrance/scripts/control/sweeping-radar.lua)

<a id="tick-flow"></a>
## External scheduling

The ESIR dispatcher tests the fleet's pending scanner and GUI work, then passes the callback tick and current entity update ceiling to the public step call. One allowance counts distinct chassis across the service lanes. PARALLAX owns operation limits and fair rotation across visits. Other consumer fleets have independent scheduling.

<a id="lifecycle"></a>
## Existing saves

The ESIR adapter closes legacy GUI sessions and transfers the saved table graph before discovery. Existing chassis, helper energy, red/green connections, settings, trigger history and paid jobs keep their identities. ESIR clears legacy storage after acknowledgement. On a save adding ESIR, its JSON migration renames the standalone prototypes and the library translates preferences and pending transfers.

<a id="admin-repair"></a>
## Administration and repair

The admin registry reads the public fleet summary and delegates repair to PARALLAX. The ESIR adapter mirrors reconstruction progress and completes the rebuild monitor entry when the companion's cohort is empty.

<a id="verification"></a>
## Verification

The ESIR test-suite: parallax-radar checks the live host allowance with two consumer fleets (test-case: parallax-radar/candidate). The companion fixtures also exercise automatic scheduling, per-chassis opt-out and populated save transitions. Historical 2.0.77 radar receipts retain their original scope.
