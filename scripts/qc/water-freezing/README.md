# Water freezing acceptance

The `water-freezing` native suite checks final recipe/technology declarations,
the coolant equivalence against both existing fluoroketone cooling recipes,
native 300/60-tick crafting intervals, exact water/ice/nitrogen quantities,
gas-output blocking and resumption, research unlock flags, and save/reload.
Machines use normal quality with no modules or beacons. The fixture supplies
electrical energy directly; it does not claim power-grid integration coverage.
Research flags are completed programmatically; native lab/bootstrap coverage
and all four trigger/flatten profiles belong to `research-bootstrap`.

Run from the repository root:

```powershell
& ./scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite water-freezing -PlanOnly
& ./scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite water-freezing
& ./scripts/invoke-esir-dev.ps1 -Task qc-targeted -ChangedPath @(
    'exotic-space-industries-remembrance/scripts/data-updates/vanilla-updates/planets/aquilo.lua',
    'exotic-space-industries-remembrance/locale/en/water-freezing.cfg'
) -Strict
```

The changed Aquilo source routes both suites. The targeted pass also performs
the selected final-data acceptance. The runner registers private staging,
fingerprints the fixture and shipping sources, and preserves compact receipts.
Use the returned run IDs to distinguish functional results from storage closeout
failures. Icon-layer review and locale checks are separate evidence; this suite
does not claim rendered UI, multiplayer, or old-save migration coverage.
