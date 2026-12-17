# Private Fulgora scrap review campus

<a id="contract"></a>
## Contract

This development scenario demonstrates the current complex scrap graph on the
native Fulgora surface. It is private QC/review tooling, not shipping gameplay.
The manifest owns route coverage and expected material rates; the native engine
owns crafting, random results, inventories, belts, inserters, pipes and power.

## Implementation sources

- [Prototype survey](../../../scripts/qc/scrap-recycling/campus/inspect.lua)
- [Recipe port survey](../../../scripts/qc/scrap-recycling/campus/connections.lua)
- [Scenario control](../../../scripts/qc/scrap-recycling/campus/control.lua)

## Data and lifecycle

`manifest.py` checks the exact-version final-prototype survey and sizes all
required routes. `layout.py` and `router.py` generate physical native entities.
`connections.lua` reads each recipe's native merged fluid storage before routing;
prototype fluidbox indexes alone do not identify distinct recipe fluids.
`run.py` uses managed private staging, creates a cold save, commissions it and
opens the warmed checkpoint. Shipping prototypes and installed mods are untouched.

`storage.campus` owns entity references, construction identity, commissioning
phase, navigation state, counters and checkpoints. Initial construction is
followed by idempotent infrastructure commissioning: small empty tank swaps,
power coverage/isolation, ash and spoilage outlets, and bulk transport upgrades.
Native collectors cover lightning exposure; passive Fulgoran attractors protect
the steam exhibit without contributing energy to its isolated circuit.
Replacements wait for empty hands/containers. Reload preserves all native
inventory and transport state.
Per-player district selection owns the review panel's recipe jump list; navigation
teleports only the reviewer and never moves production material.

The private 30-tick supervisor reads stock/craft counters and gates physical
intake arms, process machines and final exports. It never inserts, removes,
teleports or synthesizes process products. Only the explicit scrap/import
infinity chests supply materials. Speed modules are placed as infrastructure.
Normal recipes and module restrictions remain authoritative. Water recovery,
sulfur and sulfuric-acid machines use one permitted legendary productivity-3 module alongside
their speed modules and beacons, providing utility supply margin.
The isolated power-steam reserve never vents. Shared steam can vent lubricant
coproduct, while its standby boiler stops whenever the steam reserve is stocked.
This preserves water without blocking lubricant manufacture.
Recipe allowances retain thirty seconds of catch-up, bounded between two and
twenty crafts; slow alternatives cannot accumulate a long burst of shared-feed
demand. Commissioning can fill deficient output reserves and consumer
working stocks at native speed, subject to native input supply and backpressure.
Excavation and drill-fluid production always retain the planned utility budget.
Holmium/neodymium process fluids and electrolyte do not vent during prefill;
ordinary surplus export resumes in stability/review.
Demonstrated consumers wait for incoming review reserves. Smaller rare-material
input stocks avoid hoarding the first recovered holmium and neodymium. Local
transfer pumps and fluid export gates retain pressure while native recipe inputs
hold less than one ingredient batch; raw storage capacity is not a demand target.
Continuous boilers/generators use a ten-unit working reserve.
Stack-size overrides release partial hands after a short wait.
Item exports likewise wait for consumer working stocks; bounded terminal intake
allows native belt backpressure instead of exporting items missed by an intake arm.
Hungry consumers take priority over collecting export headroom above the requested
terminal reserve.
Drill-fluid production waits for the four leaching variants and hydrofluoric-acid
production to demonstrate ten crafts each, then permanently releases that startup
gate. This gives the low-volume chemistry its initial acid supply.
Fifteen-minute charged-crystal spoilage is handled by physical
filtered outlets at input buffers and machine output sorters, not by resetting
item age or replacing inventory contents.

## Verification

Commissioning requires observed production, stocked buffers and a sustained
stability window, followed by ordinary save/reload and a graphical walkthrough.
The existing isolated scrap fixtures do not establish connected campus operation.
`output/fulgora-scrap-campus/context.json` identifies the private run; acceptance
is recorded separately from planning and source/prototype surveys. A run remains
leased while its interactive review client is open.
