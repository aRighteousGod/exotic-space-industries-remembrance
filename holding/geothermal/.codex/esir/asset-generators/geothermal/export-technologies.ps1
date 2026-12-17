param([switch]$Promote)
$ErrorActionPreference = 'Stop'
$geothermalRepo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$geothermalStage = Join-Path $geothermalRepo 'output/meshy/geothermal'
$geothermalRows = Import-Csv (Join-Path $geothermalRepo '.codex/esir/art-prompts/geothermal/technology-sources.csv')
$geothermalHelper = Join-Path $geothermalRepo '.codex/skills/esir-factorio-asset-export/scripts/export_factorio_asset.py'
foreach ($row in $geothermalRows) {
    $source = Join-Path $geothermalStage ($row.name + '-source.png')
    if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $row.sha256) {
        throw "Source identity changed: $($row.name)"
    }
    $destination = Join-Path $geothermalStage ('technologies/' + $row.name)
    & python $geothermalHelper icon --asset-name ('geothermal-' + $row.name) --source $source --output-dir $destination --canvas-size 512 --fit-size 464 --mip-sizes 256,128,64,32 --prototype-kind technology --target-prototype-name ('ei-geothermal-' + $row.name)
    if ($LASTEXITCODE) { throw "Technology export failed: $($row.name)" }
    if ($Promote) {
        $shipping = Join-Path $geothermalRepo 'exotic-space-industries-remembrance-graphics-7/graphics/techs/geothermal'
        New-Item -ItemType Directory -Force -Path $shipping | Out-Null
        Copy-Item -LiteralPath (Join-Path $destination ('geothermal-' + $row.name + '.png')) -Destination $shipping
    }
}
$symbolRows = Import-Csv (Join-Path $geothermalRepo '.codex/esir/art-prompts/geothermal/symbol-sources.csv')
$symbolHelper = Join-Path $geothermalRepo '.codex/skills/esir-item-icon-prep/scripts/build_factorio_item_icon.py'
foreach ($row in $symbolRows) {
    $source = Join-Path $geothermalStage ('symbol-' + $row.name + '-source.png')
    if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $row.sha256) {
        throw "Symbol source identity changed: $($row.name)"
    }
    $strip = Join-Path $geothermalStage ('symbol-' + $row.name + '.png')
    & python $symbolHelper --source $source --output $strip --preview (Join-Path $geothermalStage ('symbol-' + $row.name + '-preview.png'))
    if ($LASTEXITCODE) { throw "Symbol export failed: $($row.name)" }
    if ($Promote) {
        Copy-Item -LiteralPath $strip -Destination (Join-Path $shipping ('symbol-' + $row.name + '.png'))
    }
}
