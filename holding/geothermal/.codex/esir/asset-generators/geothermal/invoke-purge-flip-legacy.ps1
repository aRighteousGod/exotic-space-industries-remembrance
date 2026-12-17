param(
    [ValidateSet('Bake','Freeze')][string]$Mode='Bake',
    [Parameter(Mandatory=$true)][string]$Output,
    [string]$InputBlend,
    [int]$Resolution=64,
    [int]$Frames=48,
    [string]$Poses='8,16,24,40',
    [switch]$DrainingTail,
    [string]$Profile=$env:ESIR_FLIP_PROFILE,
    [ValidateSet('early','spread')][string]$DrainProfile='early',
    [ValidateSet('box','oval')][string]$Emitter='box',
    [ValidateSet('splash','spine','particle')][string]$Family='splash',
    [ValidateSet('baseline','dense')][string]$Style='baseline',
    [ValidateSet('straight','broken')][string]$FlowProfile='straight',
    [switch]$PlanOnly
)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
if(-not $Profile){$Profile=Join-Path $repo 'output/flip109-review/toolchain-profile.json'}
if(-not [IO.Path]::IsPathRooted($Profile)){$Profile=Join-Path $repo $Profile}
$Profile=[IO.Path]::GetFullPath($Profile)
$destination=[IO.Path]::GetFullPath((Join-Path $repo $Output))
$localProfile=Get-Content -LiteralPath $Profile -Raw | ConvertFrom-Json
$addon=$localProfile.addon_root
if(-not [IO.Path]::IsPathRooted($addon)){$addon=Join-Path (Split-Path -Parent $Profile) $addon}
$runner=Join-Path $repo '.codex/skills/esir-asset-pipeline/scripts/flip/run_flip.py'
if($Mode -eq 'Bake'){
    $script=Join-Path $PSScriptRoot 'bake-purge-flip.py'
    $jobArgs=@('--addon-root',$addon,'--backend','legacy-1.0.9b','--output',$destination,
        '--resolution',"$Resolution",'--frames',"$Frames",'--family',$Family,
        '--emitter',$Emitter,'--drain-profile',$DrainProfile,'--flow-profile',$FlowProfile,'--bake')
    if($DrainingTail){$jobArgs+='--draining-tail'}
}else{
    if(-not $InputBlend){throw 'Freeze requires InputBlend'}
    $script=Join-Path $PSScriptRoot 'freeze-purge-flip-legacy.py'
    $jobArgs=@('--addon-root',$addon,'--input',([IO.Path]::GetFullPath((Join-Path $repo $InputBlend))),
        '--output',$destination,'--poses',$Poses,'--style',$Style)
}
$launchArgs=@($runner,'--profile',$Profile,'--script',$script,'--output',$destination,'--stage',$Mode.ToLowerInvariant())
if($PlanOnly){$launchArgs+='--plan'}
& python @launchArgs -- @jobArgs
if($LASTEXITCODE -ne 0){throw "Purge $Mode failed; see retained shared-launcher receipt"}
