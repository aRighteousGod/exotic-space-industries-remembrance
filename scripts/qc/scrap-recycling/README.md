# Scrap salvage acceptance

This focused fixture covers the Original ESIR / Complex ESIR startup choice,
the eighteen original recycler dismantling routes, seventeen utility recovery routes, ten holmium processing routes, two original remelting
routes and twenty reclamation routes. It runs against the exact engine and dependency selection in
`.codex/esir/factorio-development.json`.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite scrap-recycling -PlanOnly
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-targeted -Suite scrap-recycling -Strict
```

`baseline.lua` is an independent transcription of the captured pre-feature
final recipe tables. Original mode must match all three acquisition recipes,
including the historical planetary 0..4 ranges, except for the deliberately retired
direct asteroid crushed-neodymium bonus. Both modes assert that bonus is absent.
Complex mode uses one exclusive
salvage pool totaling 100%, plus the independent asteroid bonuses. `expected.lua`
is the independent utility contract; composed yields include felt residue and
water costs. `data.lua`
checks expected yields, recipe ownership, machine categories, module policy,
quality policy, unlocks, manufacture conditions and all authored recipes.

Secondary finds extend all eleven outer dismantling pairs and five-rubble sorting
with exact independent 20% / 10% results. The oracle separately checks their six
recovery batches (including single-mesh 50% recovery), molten-copper temperature, arc/plasma availability,
hand/recycler parity, all 41 items, and source-specific composed bonus yields.
Only mesh has an authored recycler recipe among the six finds; the other five
must not regain native self/reverse shortcuts. Existing primary recovery,
damaged-core rolls, twelve-entry source pools and twenty reclamation inputs remain
independent regression contracts.

The separate holmium oracle checks 80% flotation, steam at or above 165 C,
cartridge conservation, excluded productivity returns, and expected ore yields
of 50 / 60 / 62.5 / 75 solution. The utility fixture contains 27 jobs. Washed
6.65 / 26.6 holmium quantities are concentrate; net water is measured before
downstream holmium refining.

For explicitly requested prototype-only verification, stage `data.lua`,
`expected.lua` and `baseline.lua` in a private data-final-fixes helper, pin the
startup and research modes as in `adapter.py`, and run the managed
`scripts/qc/factorio-2.1/invoke-core.ps1 -Task create` for Original/Complex crossed
with `ei-no-triggers` true/false, with Quality enabled. Append an assertion-count
completion log marker in the private helper and retain it before closing each
managed run. A full data dump is not necessary for these four prototype profiles.
This does not execute the native crafting, save/reload or graphical fixtures.

`runtime.lua` executes every reclamation input at normal quality and, when the
Quality mod is enabled, rare quality. It checks native automatic recipe
selection, integral/fractional output bounds, preserved quality, accepted and
rejected modules, and both metal scraps in arc furnaces and plasma heaters.
The reload phase consumes a real checkpoint and checks entity identities,
inventories and research availability. The required matrix contains both
startup modes with Quality enabled and disabled.
An additional Complex/Quality profile enables trigger research and requires the
first native concentrate recovery to unlock holmium processing. Default science profiles
require the same concentrate before that research, without unlocking it automatically.
The felt test seeds documented bonus progress, then observes one native bonus
cycle: water doubles while refractory residue stays at one.
Complex profiles execute sixteen isolated crafts from each acquisition source
and require exactly one main output on every draw; rare bonuses are classified
separately without asserting a sampled frequency.
Retained outputs use medium containers with an explicit capacity check, including
the returned asteroid chunks that each occupy their own slot. Transition storage
likewise accounts for every seeded stack before creating the checkpoint.
Frozen honeycomb crushing also has a 25% iron-scrap coproduct per two-core batch;
the independent oracle checks its additional ten expected iron scrap per 1,000
source crafts. Private checkpoint servers run at accelerated simulation speed;
all crafting bounds and deadlines still use native ticks.

The additional transition driver needs a complete pre-feature main-pack
snapshot. It leaves the source mod and helper versions unchanged, builds a
real before-save, and loads current code with the target startup selection:

```powershell
python -B scripts/qc/scrap-recycling/transitions.py --engine .factorio-qc/engine-2.1.25/bin/x64/factorio.exe --baseline <pre-feature-main-pack> --pre-utility-baseline <fourteen-item-main-pack> --quality enabled --transition all
python -B scripts/qc/scrap-recycling/transitions.py --engine .factorio-qc/engine-2.1.25/bin/x64/factorio.exe --baseline <pre-feature-main-pack> --pre-utility-baseline <fourteen-item-main-pack> --quality disabled --transition all
```

Each matrix stages once and tests four independent saves: legacy to each mode,
Original to Complex, and Complex to Original. Supplying the optional pre-utility
snapshot adds two fourteen-to-thirty-item upgrade cases. Individual pre-utility
cases can use that snapshot as their baseline argument. It verifies genuine absence of
the feature in legacy sources. For the utility extension alone, use
`--transition utility-upgrades --baseline <fourteen-item-main-pack>` to run both
upgrade targets and both current mode switches. All transitions verify
preserved startup values and research, existing
inventories and machine identities, unlocks for a researched force and continued
locks for an unresearched force. No fixture code repairs unlocks after loading.
Each case has separate configuration, output and evidence directories. INI path
keys use Factorio's unpadded `key=value` format; the engine's logged paths must
match the private output directory and the canonical engine-data junction.
The matrix stops on its first failed case and remains failed if cases are missing.

```powershell
python -B scripts/qc/scrap-recycling/visual.py --engine .factorio-qc/engine-2.1.25/bin/x64/factorio.exe
```

Before loading graphics, the same fixture checks its crafting and blocking
mechanics through a headless test save. The graphical fixture then uses a
connected native character with cheat crafting
disabled for five handcraft cases. It also executes the eighteen real recycler
recipes, blocks and unblocks furnace outputs, captures active and genuinely
frozen bodies and all forty-one belt items, then opens the actual Factoriopedia.
An independent witness inside the authored simulation must observe sustained
crafting. Five hashed PNGs and identity-bound receipts are retained. Screenshot
review remains separate from native assertion success. These fixtures do not
claim manual mouse interaction, multiplayer, performance or package acceptance.
