# Recycling ownership and Factorio 2.1 parity

<a id="contract"></a>
## Contract

Recycler supplies the native recipe shape, graphics and technology unlocks.
ESIR retains its established reverse-versus-self eligibility, generation-stage
durations and final authored outputs. Quality effects remain 0.03/0.045/0.06.
No runtime scheduler or persistent state belongs to this data-stage policy.

## Implementation sources

- [Recycling policy](../../../exotic-space-industries-remembrance/lib/recycling-policy.lua)
- [Final recipe ownership](../../../exotic-space-industries-remembrance/scripts/data-final-updates/recycling.lua)
- [Salvage definitions](../../../exotic-space-industries-remembrance/lib/scrap-salvage-config.lua)
- [Salvage prototypes](../../../exotic-space-industries-remembrance/prototypes/planet-fulgora/scrap-salvage.lua)
- [Reclamation graphics](../../../exotic-space-industries-remembrance/prototypes/planet-fulgora/reclamation-furnace-graphics.lua)
- [Utility recovery](../../../exotic-space-industries-remembrance/prototypes/planet-fulgora/scrap-utilities.lua)
- [Holmium refining](../../../exotic-space-industries-remembrance/prototypes/planet-fulgora/holmium-processing.lua)

<a id="salvage"></a>
## Scrap salvage and reclamation

The startup string `ei-scrap-recycling-mode` defaults to `complex`; `original`
preserves the effective pre-feature results of scrap and both scrap-asteroid
recipes, including the historical 0..4 planetary ranges, except the retired direct
crushed-neodymium bonus in both asteroid recipes. Asteroid result tables
are independent copies. Both modes retain all salvage prototypes and unlocks.

Complex acquisition uses one shared roll covering [0,1), selecting one main
salvage item per base craft. Twelve identities cover five machinery families,
field hardware, three water carriers, two fuel carriers and refractory rubble.
The five machinery chances remain 15/8/6/2/1 percent on Fulgora; asteroid ordinary
machinery retains its existing 31 percent family distribution and pneumatic 1
percent. Asteroid relay-core and returned-chunk bonuses remain independent
additions; productivity can produce additional outputs. Asteroid neodymium must
pass through damaged magnet-core recovery; neither startup mode drops it directly.

Machinery dismantles into three shared subassemblies; seven subassemblies recover
useful components. Their ordinary planetary recovery remains 1.33 times the
original expected counts. Rare steam quantities remain unchanged. Drive units
also have a 1.5 percent damaged-magnet-core chance. All authored dismantling has
a four-times-slower character-only alternative without quality upgrades. Both
recipes unlock together; the manual duplicate is hidden from the technology panel.

Iron and steel endpoints are sorted scrap, each melted into 10 units of 900 C
metal in the shared arc-furnace category accepted by arc furnaces and plasma
heaters. Existing casters produce ingots. Remelting gains no productivity or
plasma/ore bonus. Fluids discard item quality as in existing ESIR metallurgy.

The holmium-processing Reclamation furnace accepts twenty single-item inputs
and selects recipes natively. Whole assemblies recover 50% of fixed nominal
iron/copper/steel credits plus one slag; subassemblies recover exactly 66%; sorted
scrap, beams and mechanical parts recover 75%. Slag retains its existing separate
value. Credits never recursively depend on changing circuit, battery or steam
recipes. Those crafted products are deliberately not reclamation inputs.

Reclamation preserves input quality, disallows quality upgrades and productivity,
and permits only speed, consumption and pollution modules. It needs no runtime
script or fluids. The 4x4 furnace consumes 18 MW plus 500 kW drain. Manufacturing
requires magnetic field >=99; operation is unrestricted. Stored salvage remains
processable across startup switches. Native prototype/research reconciliation
owns save upgrades; this feature does not reset researched technologies.

The source manufacturer body has 128 frames at 20 FPS. Three baked color layers
use ordinary blending; only emission is additive. The duplicate unfrozen first
sheet is excluded; frozen appearance uses the first frame of the second sheet.

<a id="utilities"></a>
## Utility recovery and rare-earth salvage

Six outer utility carriers dismantle into their corresponding contents. Twenty-two
utility and secondary items bring the complete salvage inventory to thirty-six. They remain outside
the twenty-feedstock Fe/Cu/steel reclamation contract and have no fuel value.

| Main pool | Planetary | Basic asteroid | Advanced asteroid |
| --- | --- | --- | --- |
| Drive/regulator/cabinet/carriage | 15/8/6/2% | 31% split 15:8:0:0 | 31% split 0:8:6:2 |
| Pneumatic controller | 1% | 1% | 1% |
| Field assembly | 1% | 0% | 4% |
| Coolant/insulation/cold-store | 12/10/8% | 12/10/8% | 9/10/8% |
| Filter drum/reserve cartridge | 8/4% | 9/4% | 8/4% |
| Refractory rubble | 25% | 25% | 25% |

Each column totals 100%. Basic remains holmium-free; advanced intentionally gains
water and stone. Original retains its historical source tables apart from the
removed direct asteroid crushed-neodymium bonus.

Field hardware passes through dismantling, ceramic crushing, and a purifier wash:
two fines and two water produce expected 1.33 holmium concentrate and two dirty water.
Ordinary water, fuel, holmium and rubble recovery unlocks with recycling.
Damaged-core crushing and refurbishment retain their later neodymium technology
gates. First concentrate can be recovered before holmium processing; when trigger research
is enabled, producing that concentrate completes its research trigger.
No holmium-dependent building is required for first water or concentrate.

Coolant wicks release 12 water each. Ten mineral felt release 95.2 water plus one
rubble; that rubble alone is excluded from productivity. Two frozen cores crush
to one ice with a 25 percent chance of one iron scrap from the honeycomb backing.
This is an additional coproduct, not a reduction of the ice yield; its scrap uses
the existing arc/plasma melting or sorted-metal reclamation paths.
Existing ice melting remains authoritative. One filter cake releases
4.5 residual oil for the existing fuel recipe. Five degraded charges and five
water stabilize five cakes; five cakes compact into expected 2.25 solid fuel.
Five rubble sort into expected 133/104 stone and 133/130 slag. Fractional item
means use an integer amount plus extra_count_fraction, never a second 0..1 roll.

| Primary recovery per 1,000 crafts, before productivity | Planetary | Basic | Advanced |
| --- | --- | --- | --- |
| Holmium concentrate | 6.65 | 0 | 26.6 |
| Gross water equivalent | 3192 | 3192 | 2832 |
| Stone / slag | 66.5 / 53.2 | 66.5 / 53.2 | 66.5 / 53.2 |
| Solid fuel | 30 | 31.5 | 30 |
| Damaged magnet cores | 3.75 | 3.032608695652174 | 6 |
| Additional honeycomb iron scrap | 10 | 10 | 10 |

The gross +33% water target precedes new wash/stabilization consumption: planetary
net is 3142 before secondary recovery and other downstream uses. Mineral targets include 250 directly
selected rubble plus ten insulation residues. The honeycomb's additional iron
scrap is separate from the existing machinery component and reclamation credits.
Subsequent slag/wastewater recovery and independent asteroid bonuses are separate.

Field dismantling has a 15 percent damaged-core chance. One damaged core crushes
to three crushed neodymium after neodymium refining research. After magnet
research, two cores plus the canonical two gold, 25 wire and one high-energy
crystal refurbish one magnet. This preserves quality without upgrades or
productivity and never changes the canonical magnet recycling recipe. Arc/plasma
metallurgy remains the alternative material path.

The utility owner restores authored recipes after final normalization, grants
their explicit technology unlocks, and removes generated recycling shortcuts for
machine-processed contents. Final water release and fuel production support
productivity; dismantling, crushing, washing, stabilization and repair do not.
There is no runtime state or explicit migration, and all processing remains
available across startup-mode switches.

<a id="secondary-finds"></a>
## Secondary finds

Every initial salvage identity has two additional independent finds: one item at
20% and one at 10%. Both may occur in the same craft. Machinery and utility
carriers retain their complete primary contents and damaged-core rolls; hand
and recycler dismantling use identical product tables. Rubble rolls once per
five-item sorting batch, including rubble recovered from mineral felt.

| Initial salvage | 20% find | 10% find |
| --- | --- | --- |
| Seized drive unit | Spent carbon media | Fused contact strips |
| Burnt storm regulator | Cracked ceramic spacers | Fused contact strips |
| Crushed control cabinet | Scored glass scrap | Fused contact strips |
| Buckled traverse carriage | Fouled steel mesh | Carbonized sealant |
| Stalled pneumatic controller | Carbonized sealant | Spent carbon media |
| Fractured field assembly | Cracked ceramic spacers | Fused contact strips |
| Sealed coolant cassette | Fused contact strips | Carbonized sealant |
| Ruptured insulation pack | Cracked ceramic spacers | Fouled steel mesh |
| Damaged cold-store cartridge | Scored glass scrap | Carbonized sealant |
| Clogged fuel-filter drum | Fouled steel mesh | Spent carbon media |
| Sealed reserve-fuel cartridge | Carbonized sealant | Fouled steel mesh |
| Fused refractory rubble | Scored glass scrap | Cracked ceramic spacers |

| Recovery batch | Machine | Base seconds |
| --- | --- | --- |
| 2 contact strips -> 10 molten copper at 900 C | Arc furnace / plasma heater | 0.5 |
| 2 glass scrap -> 5 molten glass | Arc furnace / plasma heater | 1 |
| 2 ceramic spacers + 2 water -> 1 ceramic + 2 dirty water | Purifier | 2 |
| 5 sealant + 5 water -> 1 plastic bar + 5 dirty water | Chemical plant | 5 |
| 2 carbon media + 2 water -> 1 ordinary carbon + 2 dirty water | Purifier | 2 |
| 1 steel mesh -> 1 steel scrap at 50% probability | Recycler | 0.5 |

All six recipes unlock with recycling and disallow productivity. Solid recovery
supports quality; fluid remelting loses item quality. Existing casting remains
authoritative: ten molten copper yield one ingot and five molten glass yield one
industrial glass. Ordinary carbon is `carbon`, not carbon-fiber plate `ei-carbon`.
The six finds have no direct fuel value or reclamation credits. Their recipes
never return a parent or rubble. Final reconciliation deletes generated recycler
shortcuts before restoring the sole intentional new recycler recipe, mesh separation.

Per 1,000 planetary source crafts, processing all branches adds 240.6 expected
finds: 27 copper ingots, 19.2 glass, 21.6 ceramic, 6.4 plastic, 19.5 carbon and
17 steel scrap before productivity. Recovery consumes another 114.2 water and
returns 114.2 dirty water, leaving 3027.8 water before other downstream uses.
This is additional value beyond the primary recovery
table above; direct reclamation still sacrifices these finds. The cold-store
finds represent the outer enclosure, separate from honeycomb backing scrap.

The independent `scrap-recycling` data oracle asserts the exact probability
fields, both acquisition modes, all 17 utility recipes, unchanged reclamation
credits, and composed secondary yields. Data-only checks do not establish native
crafting, reload or graphical acceptance. The maintained diagram generator is
`.codex/esir/asset-generators/scrap-salvage/render_flow.py`.

<a id="holmium-refining"></a>
## Holmium refining

Both acquisition modes share five new item and two fluid identities. Geological
holmium ore and excavator output remain unchanged; washed magnetic fines now
yield richer concentrate directly. Ore preparation unlocks with recycling:
one ore crushes in one second, then its crushed mineral combines with ten water
and one kerosene in a chemical plant for two seconds to make ten conditioned pulp.
Three seconds in a purifier returns one concentrate with an independent 80% chance,
one sand and ten dirty water. This is a stochastic recovery, not a fixed 5:4 batch.

Holmium processing unlocks the remaining seven recipes. Optional thermal
conditioning uses an arc furnace or plasma heater, converting one concentrate to
one conditioned concentrate in two seconds. Leaching four concentrate with eight
sulfuric acid and twenty water takes ten seconds in a chemical plant: 300 crude
liquor normally, or 375 for conditioned concentrate, plus two acidic water and
one crushed slag. The existing `holmium-solution` recipe identity now clarifies
120 crude liquor into 100 solution and twenty dirty water in a purifier over
ten seconds. No stone is consumed by holmium refining.

Alternatively, a purifier filters 120 crude liquor with one clean cartridge into
120 solution and one fouled cartridge in ten seconds. Manufacture one cartridge
from two ceramic, one steel mechanical part and two ordinary `carbon` in advanced
crafting over four seconds. Regeneration takes four seconds in a purifier:
one fouled cartridge, one carbon and 100 steam at minimum 165 C return one clean
cartridge and nine dirty water. New fluids intentionally cannot be barrelled.

| Recovery path | Solution per ore, expected | Solution per concentrate |
| --- | --- | --- |
| Basic clarification | 50 | 62.5 |
| Filtration | 60 | 75 |
| Thermal preparation | 62.5 | 78.125 |
| Thermal preparation and filtration | 75 | 93.75 |

Only the two final solution recipes support productivity. Clarification waste and
returned cartridges are excluded from that bonus. All ten routes disallow quality
upgrades and automatic recycling. There is no reverse concentrate-to-ore route,
new reclamation input or quality-module permission. Scrap's direct concentrate
has a 25% solution premium; both upgrades add 50% on top, for 87.5% more solution
than the prior washed-ore route. Upstream water totals above exclude this refining.

The declaration changes the existing technology trigger to craft concentrate
before `set-age-packs` can convert trigger research into science research. Final
recipe reconciliation never restores a trigger. Unlocks use the shared idempotent
helper. Existing research identities and state are preserved, with no runtime
conversion or technology reset. Existing solution plants require rebuilding and
new piping because clarification now belongs in a purifier.

The independent oracle covers exact recipes, machine capacity, steam temperature,
cartridge conservation, yield arithmetic and all four combinations of acquisition
mode and research mode with Quality enabled. Prototype-only evidence does not
establish native crafting or existing-save unlock reconciliation.

## Lifecycle and invariants

The final pass explicitly regenerates ceramic from the water route and green
and red circuits from their wafer routes. This preserves their established
durations and the returns of 3/8 sand per ceramic, 1/80 wafer per green circuit
and 1/16 wafer per red circuit independently of source insertion order.
The other multi-route winners retain their existing generation order.
See [alternative manufacturing](recipe-economy.md#recycling-conservation) for the break-even thresholds.

At the end of ESIR `data.lua`, the policy temporarily opts excluded recipes out
of the first native generation and records only durations. Items retain their
25% self-recycling fallback. At the start of ESIR `data-updates.lua`, it restores
those generation-stage durations and removes its own temporary opt-outs before
ESIR rewrites recipes. Existing authored `auto_recycle = false` remains intact.

Final regeneration calls the native helper with ESIR's eligibility predicate.
Only a successful replacement of the target recipe receives the winning source's
`(energy_required or 0.5) / 16` duration. This preserves multiple-route winner
semantics, including neutron-container production in the neutron activator.
Explicit self regeneration uses the same-name source duration at that point.

The old singleton chemistry, smelting, organic and crushing categories remain
excluded. Metallurgy and cryogenics retain the old named machine exceptions.
The former chemistry-or-cryogenics union excludes everything except battery;
other former unions remain eligible. A category list must not be rejected merely
because one member belonged to an excluded singleton category. Empty barrels,
science-pack names, tungsten carbide, superconductor and biolab retain exclusions.

The native 2.1 pistol opt-out and hazard-concrete redirections are cleared before
generation to preserve the established outputs. New unrelated recipe identities
retain their native authored data. Final ESIR overrides for scrap, crystals,
processing units, crushed items and neutron containers remain authoritative.

Recycler now adds unlock effects and disables generated recipes until research.
Final cleanup removes missing/duplicate unlocks in place because the native helper
retains a reference to the effects table. ESIR's 1.4.0 runtime migration enables
only current recycling unlocks for forces that already researched recycling.
Optional technologies, including Cerys nuclear-scrap recycling, can hold the same
retired unlocks. The final owner records exactly which recipes it removes and
prunes those unlock effects from all technologies. This does not suppress unrelated
missing-recipe errors or change any surviving recipe's unlock, cost or output.

## Verification and limits

Compare preserved 2.0.77 final data with the exact 2.1.23 merged selection,
normalizing product field names and fractional integer representation. Check
eligibility, results, duration, quality and research reachability separately.
Static policy review does not prove native probability behavior or migration.
The upgrade synopsis records actual run receipts and any remaining differences.

The salvage suite targets the current 2.1.25 development profile. Its four default rows
cover Original/Complex acquisition with Quality enabled/disabled, all twenty
automatic reclamation inputs, both scraps in arc furnaces and plasma heaters,
and real save/reload checkpoints. Independent before/after fixtures test legacy
saves into either mode and mode switches in both directions, without changing
mod versions or repairing research in the after phase. The utility extension adds
an independent recipe/pool oracle, composed yield checks, native utility crafting,
and a pre-utility fourteen-item save upgrade into either acquisition mode.
A fifth profile enables trigger research to verify the first-concentrate unlock;
default profiles verify concentrate recovery before science-based holmium research.

The graphical fixture executes all eighteen recycler recipes, five native API
handcraft cases and output blocking/recovery. It captures belts, active/frozen
bodies and the actual Factoriopedia; a separate simulation witness observes
continued crafting. These checks do not establish manual mouse interaction,
multiplayer, performance or package acceptance. Reproduction and evidence
boundaries are maintained in the [salvage QC guide](../../../scripts/qc/scrap-recycling/README.md).
