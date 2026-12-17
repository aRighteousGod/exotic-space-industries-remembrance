# Recycling conservation

Run the maintained native fixture from the ESIR root:

```powershell
./scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite recycling-conservation -PlanOnly
./scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite recycling-conservation
./scripts/invoke-esir-dev.ps1 -Task qc-targeted -Suite recycling-conservation -Strict
```

The Quality-enabled and Quality-disabled rows check loaded product expectations,
recycling research, the standard +300% ceiling and the limiting input at zero, break-even
and one percentage point above break-even. They craft five batches of each route
under an excess force bonus in a private fast plant, including the unrestricted
water and wafer controls. A four-module shipping bio-reactor and a separate
beacon-fed test plant exercise the combined effect path. A shipping recycler
processes the odd-plating parts and counts ordinary fuel.

## Economy-wide diagnostic

Use a current, completed `qc-fast` data dump while the managed run is available.
The first command extracts economic fields and hashes each full recipe. The
second writes the per-ingredient results for every route with a recyclable item.

```powershell
python -B scripts/qc/recycling-conservation/extract.py <data-raw-dump.json> <economy.json>
python -B scripts/qc/recycling-conservation/audit.py <economy.json> <audit.json> --depth 4
```

For a single target ingredient, the scan compares keeping each output with
recycling it through each available single-input recycling recipe. It includes
batch size, zero-yield rolls, shared probability intervals, independent gates,
variable amounts, integer item amounts, extra-count fractions and productivity
exclusions. Input and output identities include their material type. Per-target
maxima can require different choices about the same intermediate.

`at_zero` and `at_limit` include at most one recycling operation per product.
`kept_without_recycling` identifies output already obtained from manufacturing.
`absent_returns` identifies different materials that a reverse route can supply.
`chain_at_limit` allows up to the specified number of recycling operations on
each branch. These are expected quantities per production craft. Random outcomes
vary. Heat, energy cost, quality value, tech reachability and competing consumers
need separate review. A recipe whose outputs are all fluids has no recyclable product.

Productivity-enabled recipes are stressed to their declared maximum (default 3).
For other recipes the diagnostic accounts for eligible machine base productivity
and targeted research. Generated recyclers are checked by the same rule. Category
membership and a theoretical cap alone do not demonstrate attainability in a
particular machine or save. A positive balance can be ordinary growth, a paid
material substitution or an unresolved loop. Follow the material losses and the
progression before changing a shipping recipe.
