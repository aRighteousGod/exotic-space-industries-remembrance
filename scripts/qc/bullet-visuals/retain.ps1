param([Parameter(Mandatory)][string]$RepoRoot,[Parameter(Mandatory)][string]$Request)
$ErrorActionPreference='Stop'
. (Join-Path $RepoRoot 'scripts/esir-housekeeping.ps1')
$selected=Get-Content -LiteralPath $Request -Raw | ConvertFrom-Json
foreach ($path in $selected.paths) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing selected evidence: $path" }
}
Set-EsirQcSelectedEvidence -RepoRoot $RepoRoot -RunId $selected.run_id -Paths @($selected.paths)
