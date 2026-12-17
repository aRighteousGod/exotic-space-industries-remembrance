#==============================================================================
# ESIR FILE MAP
# owns: explicit deployment wrapper for the geothermal Graphics 7 companion
# loaded_by: manual invocation or scripts/invoke-esir-dev.ps1 -Task pack-deploy
# cadence: explicit packaging and deployment
# forwarded_events: none
# storage_roots: none
# gui_ids: none
# remote_interfaces: none
# rebuild_on: pack metadata and shipping assets
#==============================================================================
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$geothermalPack = 'exotic-space-industries-remembrance-graphics-7'
$geothermalSource = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot $geothermalPack)).Path
$geothermalInfo = Get-Content -LiteralPath (Join-Path $geothermalSource 'info.json') -Raw | ConvertFrom-Json
if ($geothermalInfo.name -ne $geothermalPack) { throw 'Graphics 7 package identity mismatch' }
$geothermalTemporary = Join-Path ([System.IO.Path]::GetTempPath()) ('esir-geothermal-' + [guid]::NewGuid().ToString('N') + '.zip')
$geothermalMods = Join-Path $env:APPDATA 'Factorio/mods'
if (-not (Test-Path -LiteralPath $geothermalMods -PathType Container)) { throw 'Factorio mods directory does not exist' }
try {
    $archive = [System.IO.Compression.ZipFile]::Open($geothermalTemporary, 'Create')
    try {
        foreach ($file in Get-ChildItem -LiteralPath $geothermalSource -File -Recurse) {
            $relative = $file.FullName.Substring($geothermalSource.Length).TrimStart('\','/')
            if (($relative -split '[\\/]') | Where-Object { $_ -in @('.git','.idea','.vscode','__pycache__') }) { continue }
            $entry = ($geothermalPack + '_' + $geothermalInfo.version + '/' + $relative) -replace '\\','/'
            [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive,$file.FullName,$entry,[System.IO.Compression.CompressionLevel]::Optimal) | Out-Null
        }
    } finally { $archive.Dispose() }
    $destination = Join-Path $geothermalMods ($geothermalPack + '_' + $geothermalInfo.version + '.zip')
    Move-Item -LiteralPath $geothermalTemporary -Destination $destination -Force
    Write-Host "Deployed $destination"
} finally {
    if (Test-Path -LiteralPath $geothermalTemporary -PathType Leaf) { Remove-Item -LiteralPath $geothermalTemporary }
}
