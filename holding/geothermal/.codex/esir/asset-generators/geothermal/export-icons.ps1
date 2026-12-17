param([switch]$Promote)
$ErrorActionPreference = 'Stop'
$geothermalRepo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$geothermalStage = Join-Path $geothermalRepo 'output/meshy/geothermal'
$geothermalRows = Import-Csv (Join-Path $geothermalRepo '.codex/esir/art-prompts/geothermal/item-sources.csv')
$geothermalHelper = Join-Path $geothermalRepo '.codex/skills/esir-item-icon-prep/scripts/build_factorio_item_icon.py'
foreach ($row in $geothermalRows) {
    $source = Join-Path $geothermalStage ($row.name + '-source.png')
    if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $row.sha256) {
        throw "Source identity changed: $($row.name)"
    }
    $strip = Join-Path $geothermalStage ($row.name + '.png')
    $preview = Join-Path $geothermalStage ($row.name + '-preview.png')
    & python $geothermalHelper --source $source --output $strip --preview $preview
    if ($LASTEXITCODE) { throw "Icon export failed: $($row.name)" }
    if ($Promote) {
        Copy-Item -LiteralPath $strip -Destination (Join-Path $geothermalRepo ('exotic-space-industries-remembrance-graphics-7/graphics/items/geothermal-' + $row.name + '.png'))
    }
}
