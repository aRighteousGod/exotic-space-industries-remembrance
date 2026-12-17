#==============================================================================
# ESIR FILE MAP
# owns: content-based selective deployment of all ESIR source packs
# loaded_by: manual invocation; legacy deploy commands remain separate
# cadence: explicit comparison and deployment
# forwarded_events: none
# storage_roots: caller-selected Factorio mods directory; transient sibling files
# gui_ids: none
# remote_interfaces: none
# rebuild_on: shipping file contents or pack metadata changes
#==============================================================================
<#
.SYNOPSIS
Deploy only ESIR packs whose shipping contents differ from their installed ZIP.
.EXAMPLE
.\process-v2.ps1 -PlanOnly
.EXAMPLE
.\process-v2.ps1 -ModsPath 'D:\Factorio\mods' -AsJson
.NOTES
Windows PowerShell 5.1 or PowerShell 7 on Windows. No Python or Git dependency.
Missing current-version ZIPs are installed. Older versions and mod-list.json stay
untouched. A failed pack stops deployment; earlier successful packs stay installed.
#>
[CmdletBinding()]
param(
    [string]$RepoRoot,
    [string]$ModsPath = (Join-Path $env:APPDATA 'Factorio\mods'),
    [switch]$PlanOnly,
    [switch]$AsJson
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not $RepoRoot) { $RepoRoot = $PSScriptRoot }
. (Join-Path $PSScriptRoot 'scripts/process-v2-lib.ps1')

$result = Invoke-EsirSelectiveDeploy -RepoRoot $RepoRoot -ModsPath $ModsPath -PlanOnly:$PlanOnly
if ($AsJson) {
    $result | ConvertTo-Json -Depth 8
} else {
    Write-Host "ESIR selective deployment: $($result.mods_path)"
    $result.packs | Select-Object pack, version, status, added, removed, modified, reason | Format-Table -AutoSize | Out-Host
    foreach ($pack in $result.packs) {
        if ($pack.status -in @('planned', 'deployed', 'failed')) {
            Write-Host "$($pack.status): $($pack.destination)"
        }
    }
    if ($result.error) { Write-Host $result.error -ForegroundColor Red }
    elseif (@($result.packs | Where-Object { $_.status -ne 'unchanged' }).Count -eq 0) { Write-Host 'Nothing to deploy.' }
    elseif ($PlanOnly) { Write-Host 'Preview only; nothing was written.' }
    else { Write-Host 'Deployment complete.' }
}
if ($result.overall_status -eq 'failed') { exit 1 }
exit 0
