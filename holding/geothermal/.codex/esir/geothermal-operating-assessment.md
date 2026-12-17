# Geothermal operational assessment — A → B → C

Factorio 2.1.24; ESIR 1.4.04; default geothermal settings. These are connected
native-machine measurements, with preparation and evidence limits recorded below.
The five balance settings keep the agreed defaults; no numerical baseline was
retuned during this assessment. Initial observations and final acceptance repeats
are distinguished below; only the introductory reference fixes its geological seed.

## Reference progression

Nauvis seed 741926 yielded a confirmed shallow layer at 600 m. Research, initial
construction stock, water, drill fluid and commissioning electricity were supplied
by the fixture; the survey, six bore sections and commissioning ran through native
operations. The survey completed after 62 elapsed seconds, the six sections after
369 seconds, and commissioning after 121 seconds (60/360/120 seconds of nominal
work). Drilling consumed six basic casings, six cutting heads and 1,512.098 units
of drill fluid. The separate retained-fluid and construction ledgers are in the
native measurement artifact; placing and removing infrastructure is not counted
as fluid consumption.

The 300-second operating interval disabled external electricity production and
discarded its residual buffer. The plant delivered 6.848415 MW thermal and
6.708113 MW net electricity, used 68,484.145 units of water and 34.242073 units of
treatment, retained condition 100, and caused no reserve change or stress. No
whole service pack was consumed in this short interval; fractional service debt
remained payable. The recorded reference operating quantities match exactly after
settings integration and again in final acceptance `7de42414af4e487e967e93caa7ea0311`.

## Initial later-age checkpoint measurements

All rows below have 600 seconds of warmup followed by a 300-second observation.
The fixture supplies the documented age prerequisites, constructed plant, casing
and completed depth. Those preparation shortcuts do not count as measured
drilling or research progression. Native recipes, fluid networks, generators,
pumping, reinjection and service perform the measured work. A test electrical
source/load remains connected: calculated geothermal net output is not proof of
autonomous startup or operation after disconnecting every external source.

| Route / planet | Thermal extraction MW | Gross electrical MW | Auxiliary MW | Net electrical MW | Reserve change GJ | Treatment consumed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Brine / Nauvis | 6.966667 | 5.400000 | 0.171667 | 5.228333 | +6.135414 | 34.827870 |
| Binary / Fulgora | 16.297163 | 7.260000 | 0.384277 | 6.875723 | approximately zero | 81.485816 |
| Sealed / Gleba | 38.299525 | 30.415534 | 0.801646 | 29.613888 | +6.186846 | 268.096676 |
| Intrusion / Vulcanus | 88.470795 | 72.000000 | 1.809749 | 70.190251 | +87.272984 | 1,346.030963 |
| Heat export / Aquilo | 84.990195 | 5.820000 | 1.703137 | 4.116863 | +18.174165 | 853.209691 |
| Anomalous / Gaia | 1,001.039961 | 550.733369 | 20.212445 | 530.520924 | +5.000034 | 24,024.959068 |

These sampled fields include their planet and richness modifiers. The finite
consumer layouts draw different fractions of sustainable yield; the table is
not a comparison of equal-size reservoirs or fully optimized plants.

- Brine transfer closes at 80% when the 52 MJ increase in stored steam is included.
  The six engines limit demand to about 25.4% of the field's sustainable output.
- Binary conversion uses the 300°C brine / 250°C working-fluid branch. Extraction
  supplies 4,889.149 MJ and stored brine another 60.851 MJ. The resulting 4,950 MJ
  yields 2,178 MJ of electricity, matching 80% × 55% within about 1.03 J. The lower
  temperature binary branch is not separately measured in this operating run.
  Working-fluid makeup is zero during observation. Production and reinjection
  pumping total 355.943 kW; the remaining auxiliary draw belongs to machinery.
  Native rods protect the plant while lightning remains active. Their 110 MW
  measured output is excluded from geothermal generation. The strike batch proves
  aggregate collection and unchanged machinery health, not individual collection
  at every requested strike position.
- Sealed operation draws about 65% of the field's sustainable output. Gleba's
  treatment multiplier applies; condition remains 100.
- Intrusion operation is limited by the exchanger/consumer layout, with periodic
  safe output blocking. It draws about 23.3% of field sustainability and retains
  condition 100. A missing initial carrier ledger previously caused a startup
  crash; the repaired well now waits for real reinjection before extraction.
  Steam stock falls by 540.000 MJ while hot-carrier stock rises by 216.239 MJ;
  including both closes the 80% transfer balance. The measured 72 MW therefore
  includes stored steam discharge and is not a steady output attributable solely
  to extraction during this interval.
- Aquilo's heat network is still warming after the warmup. It stores another
  21.165 GJ during observation, about 70.549 MW, in addition to supplying the
  native exchanger/turbine. The electrical net figure alone must not be described
  as the heat-export efficiency. Frozen equipment thaws through native heating.
- Anomalous operation returns 7,600 units of carrier and removes 76 residue items
  through native purification in 300 seconds. Dedicated geothermal fluids retain
  their separate energy economy; the plant maintains condition 100.
  Gross electricity combines 550.433369 MW from anomalous converters and
  0.300000 MW from the quench-steam turbine; it is not a pure converter-efficiency
  measurement against production-head extraction alone.

Fluid inventories count connected segments once. Recipe ingredients already
withdrawn into an in-progress native craft are explicitly excluded from endpoint
fluid snapshots. Consequently, water supply withdrawal at those endpoints is not
an independent measurement of condensate loss. Generation-derived 2%
condensing-turbine losses are
recorded separately; they must not be presented as measured closed mass balances.
Treatment paid during an interval can include earlier admitted service, and whole
packs are separate from fractional debt.

## Operating disruptions

The nine-phase native cycle covers deliberate 150% overdrive, blocked output,
return recovery, a 600-second blackout, restart, service starvation, servicing,
late overdrive and closed-field recovery. All 71 checks pass. Each phase closes
thermal balance within 0.001 J and pumping balance within 1.53 J after accounting
for steam and electrical buffers. The 150% request applies exactly 11× service
intensity; the normal loss-of-power path stops safely. Servicing settles earned
debt and restores condition; closed recovery replenishes the reserve.

Generation above current extraction during recovery comes from stored steam.
Pumping network intake includes buffer charging. The historical `external_grid_j`
field aggregates both electric-energy-interface bodies and cannot isolate startup
imports. The configured native startup rate's units were not independently
verified, so it is not reported as MW or a derived imported-energy total.

## Balance conclusions and next measurements

The sampled default introductory loop produces useful net power with its agreed
costs, and post-settings parity holds. Later routes convert and circulate through
native machinery, with reservoir recovery under reduced demand and higher service
costs for deeper completions. No demonstrated result justifies changing the
approved default constants.

Further balancing should separately measure low-temperature binary operation,
autonomous later-age startup, a thermally settled Aquilo heat load, and expanded
consumer layouts for the currently bottlenecked routes. These are qualifications
on balance recommendations, not claims of completed measurements. Construction
quantities, recipe ingredients, retained fluids, source revisions and detailed
phase snapshots remain in the retained native evidence.

## Final acceptance operating observations

The final profiles preserve the same default settings and native layouts. They
admitted different reservoir yields, so these later-age rows are additional
observations, not controlled same-reservoir parity comparisons. For example, the
brine reservoir's sustainable yield changed from 27.418 to 21.811 MW and the binary
reservoir from 16.297 to 18.587 MW. The fixed-seed introductory reference still
matches every recorded operating quantity exactly. All transient-storage,
external-supply and incomplete-craft qualifications above apply to these rows too.

| Route / planet | Thermal extraction MW | Gross electrical MW | Auxiliary MW | Net electrical MW | Reserve change GJ | Treatment consumed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Brine / Nauvis | 6.672704 | 5.400000 | 0.165787 | 5.234213 | +4.541561 | 33.000000 |
| Binary / Fulgora | 18.587077 | 8.228000 | 0.435408 | 7.792592 | approximately zero | 92.935383 |
| Sealed / Gleba | 37.843093 | 30.180867 | 0.792195 | 29.388672 | +6.113115 | 264.901653 |
| Intrusion / Vulcanus | 88.477305 | 72.000000 | 1.809879 | 70.190121 | +86.978096 | 1,346.079785 |
| Heat export / Aquilo | 77.275296 | 5.820000 | 1.548839 | 4.271161 | +21.937304 | 776.315482 |
| Anomalous / Gaia | 957.814651 | 525.475035 | 19.342261 | 506.132773 | +4.780245 | 22,987.551620 |

Final Aquilo heat storage increases by 19.082 GJ during observation; the electrical
column remains only part of delivered energy. The final intrusion checkpoint
removes six existing enemy segmented units once, then confirms zero remaining and
keeps the plant destructible. This follows a retained failed run in which a native
big demolisher destroyed a substation; it is a prepared operating assessment, not
a demolisher-defense test. No production balance code changed for this recovery.

Current receipts: brine `31f64312f2d440f7911c00bd5d5c2721`, binary
`ad9da8cbc0584776b63fc37a3fd6b86d`, sealed `2b5dece7e5e744c587f7f17e4f4a8b20`,
intrusion `e904d4de2fed40a39fd96635afc540d4`, heat
`5b395770b0484d07b9348a4bf477ff61`, anomalous `9fedfbc6eee0473c928afe9370b78830`.
The final nine-phase disruption cycle `55257714997c4cce8c5d3cf9c293b718` passes
71 checks. Exact extracted comparisons are retained in
`output/geothermal-abc/final-operating-comparison.json`.

## Dispatcher performance

Strict parent `5235ce5e055a44189f0ed0a06990e3af` passes all three budgets with
154 checks each. Each cell is the mean geothermal dispatcher time in milliseconds
per tick across 600 measured ticks, after 120 warmup ticks. External fixture
supplies/observations, native engine simulation and GPU rendering are excluded.
Later phases retain earlier installations; differences between rows are not exact
marginal costs. Separate process measurements do not establish a speed ranking
between budget presets or a whole-game UPS guarantee.

| Workload | Lean ms | Normal ms | Responsive ms |
| --- | ---: | ---: | ---: |
| Empty / closed UI | 0.020492 | 0.021495 | 0.020037 |
| 100 well pairs | 0.257345 | 0.252793 | 0.279642 |
| 1,000 well pairs | 2.905687 | 2.607785 | 2.514663 |
| Dashboard open | 3.026639 | 2.652672 | 2.693071 |
| Dashboard closed | 2.731314 | 2.582401 | 2.512625 |
| Placement overlays | 2.830705 | 2.666079 | 2.614410 |
| Saturated group commands | 3.138341 | 2.875983 | 2.823978 |
| Active critical colonies | 2.868963 | 2.598056 | 2.615316 |
| Saturated settings reconciliation | 3.240725 | 2.991231 | 3.005343 |
| Capped hazards and rescue overlays | 3.212432 | 3.136241 | 2.994413 |

All budgets retain 1,000 pairs and independently progressing field owners; closed
dashboards admit no summary refreshes. The hazard workload retains 40 surviving,
currently visible cocoons, 32 markers, 96 rendering objects within the shared 512
cap and one omission panel. Settings-event dispatch is measured separately: ten
samples total 2.1779 / 1.8565 / 1.7088 ms for lean / normal / responsive.

Children: lean `71d469a1f834442f9753823fa0b5dbfa`, normal
`aa128476effd41deb8727b64527766f0`, responsive `d7300d58073a4f1aad5ce472655ec544`.
`output/geothermal-abc/final-performance.json` retains native hashes and workload
metrics. An earlier responsive fixture lost an entity without sufficient death
evidence. Its cause remains unproven. These accepted runs use one-time enemy
clearance for the prepared pair field and explicit head/pump custody diagnostics;
they never skip invalid pairs or silently reduce the load. No rendering jobs ran
concurrently with performance measurements.

## Initial evidence provenance

- Reference: child `1c7fbd3ddd0747f7a4c0183f0953ff36`; post-settings default
  `f880df552fcc437480cb0a758acd1b1f`; brine `8ebb081683d04031b7af6de0143e8385`.
- Cycle `8a14b2c068ff4823b37d9d642c26a7bd`; sealed
  `36974a26dc2740799e3306fdbb53df77`.
- Heat `e1395fd7b2c04021a00e2f43caca96aa`; anomalous
  `0ca0fd802b4e488c876e511ac8c37a85`.
- Carrier regression `47213fd72dc74655aa8f0259e10f04ac`; binary
  `1992682f621e4f018fe11519eac77097`; intrusion
  `a5fdb6e261e54b09a3b73a620a2eb3e3`.

Earlier measurements retain their actual source revisions. Final operating and
performance receipts are identified separately above; none substitutes for
physical-input, multiplayer or package acceptance. Failed fixtures and confirmed
gameplay failures remain retained in the implementation ledger.
