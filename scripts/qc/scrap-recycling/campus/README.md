# Fulgora scrap review campus

Private native review tooling for the current complex ESIR scrap system. The
campus uses the actual Fulgora surface and unchanged production prototypes.
The managed helper mod constructs the factory; native machines, inserters,
belts, pipes and pumps move every process ingredient and product.

The nine numbered districts follow the coverage manifest:

1. Scrap reception and primary recycling.
2. Machinery and subassembly dismantling.
3. Water, fuel and refractory rubble.
4. Secondary finds and their usable products.
5. Excavation, holmium preparation, all four solution routes and filter reuse.
6. Both magnet recovery routes and the complete neodymium refining loop.
7. Reclamation plus arc/plasma melting and ingot casting.
8. Holmium products through electromagnetic science.
9. On-site chemical utilities and separately loaded power exhibits.

Only scrap and the explicitly labelled coal, gold-ingot and high-energy-crystal
imports use infinity supply chests. Heavy oil comes from an offshore pump on
Fulgora oil-ocean tiles. Other infinity containers are labelled surplus exports,
after real endpoint stock. No intermediate products are seeded by script.

## Reproduction

Run from the repository root, using the configured Python environment:

```powershell
python -B scripts/qc/scrap-recycling/campus/run.py inspect
python -B scripts/qc/scrap-recycling/campus/run.py connections
python -B scripts/qc/scrap-recycling/campus/layout.py
python -B scripts/qc/scrap-recycling/campus/verify_layout.py
python -B scripts/qc/scrap-recycling/campus/run.py build
python -B scripts/qc/scrap-recycling/campus/run.py probe
python -B scripts/qc/scrap-recycling/campus/run.py warm
python -B scripts/qc/scrap-recycling/campus/run.py verify
python -B scripts/qc/scrap-recycling/campus/run.py open
```

`inspect` reads current final native prototypes from managed staging. The Python
`connections` surveys the native storage groups after selecting each recipe;
multiple physical ports can belong to the same fluid. The Python manifest uses
SciPy to size expected material flows; those calculations are
planning evidence only. `verify_layout` independently follows the emitted belt
and fluid geometry, including underground pairing and pump direction.

`probe` runs a bounded native diagnostic and writes observed status. `warm` uses
a private localhost server to produce a real save and requires native crafting
and stock observations followed by a thirty-minute simulated stability window.
The resulting ready save and acceptance data are separate from construction and
transport checks. A successful build alone does not establish working production.
`verify` reloads that checkpoint, checks a ten-second physical processing pause,
then requires every recipe machine to advance during ten simulated minutes.

The generated context, layout and coverage live under
`output/fulgora-scrap-campus/`. `context.json` records the exact managed run,
engine, private mod directory, evidence directory and ready-save location.
Keep this run leased while the graphical review client is open. Installed mods
and ordinary player saves are not modified.

## Review controls

The left panel jumps between districts and their individual processes, pauses physical intake/processing,
toggles the visible commissioning power and saves a review checkpoint. Machine
labels identify the recipe and planned rate. Stock/export stations show item or
fluid icons. Rate gates change native enable states; they never move material.

Normal speed modules and beacons are infrastructure. Water recovery, sulfur and
sulfuric-acid utilities exchange one speed module for a legendary productivity-3 module
to give shared supplies operating margin. Native module slots and permissions are
respected. The recovered-fuel steam and lightning exhibits have
separate loads so the unlimited commissioning supply cannot mask their output.
Native lightning collectors protect the campus. The steam exhibit uses passive
Fulgoran attractors, keeping lightning generation out of its isolated circuit.
The isolated power boiler has a closed surplus outlet and follows its load.
Shared process steam accepts the lubricant plants' coproduct and can vent surplus;
its standby boiler stops while the steam reserve is stocked, preserving water.

The low-volume pulp, crude-liquor, acidic-water and neodymium-solution buffers use 2,000-unit
insulated tanks; other process buffers use the current 5,000-unit storage tank.
The supervisor reads native capacities and reserves 65 percent. Fluid surplus
exports wait when a connected recipe input needs fluid, preserving pressure for
the production branches. Demand means less than one recipe batch, measured against
the actual ingredient amount. Local transfer pumps likewise supply that working
batch before sending fluid onward. Continuous boilers/generators use a ten-unit
working reserve instead of a discrete crafting batch. Recipe allowances retain
at most thirty seconds of catch-up, bounded between two and twenty crafts, so a
slow alternative cannot monopolize a shared feed after startup starvation.

During startup, a demonstrated downstream recipe waits for its incoming review
reserves, allowing each stage to fill in order. Holmium/neodymium input chests
hold smaller working quantities while their endpoint reserves remain visible.
Machines can fill deficient output reserves and consumer working stocks at full
native speed during commissioning. Native input availability and output backpressure
still govern crafting. Stability and review use the planned rates.
Excavators and drill-fluid production always retain their planned rates; their
extra machine capacity must not overdraw the shared chemistry during prefill.
Holmium/neodymium process fluids and electrolyte retain their surplus during
prefill. Their exports resume for stability and review after the final stocks fill.
The drill-fluid plants wait during initial chemistry priming, giving all four
holmium leaching lines and hydrofluoric-acid production their first ten crafts
before mining draws its full acid supply.

Machine outputs use stack inserters. A native stack-size override releases a
partial hand after two seconds, so rare finds do not wait for a full stack.
The high-volume coproducts, including structural-cage concrete, have loader-fed
reserve/export stations. Every export
retains its review reserve and transfer headroom; surplus random outputs can leave
without blocking other branches.
Exports also wait for consumers' working stocks. Terminal intake stops at its
requested reserve while consumers are short, then collects extra export headroom.
Native belt backpressure feeds items missed
by an intake arm instead of exporting them while that consumer is short.
Charged crystals retain their native fifteen-minute decay. Filtered inserters
remove spent crystals from the import buffers and machine output sorters through
labelled native exports.
These are physical logistics; no script copies, replaces or grants process stock.
Use `python -B scripts/qc/scrap-recycling/campus/run.py status` for the observed
craft counts, unfilled buffers and current commissioning phase.
