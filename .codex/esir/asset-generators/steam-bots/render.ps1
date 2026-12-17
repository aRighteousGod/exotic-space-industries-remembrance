param(
    [string]$SourceDirectory = "$env:USERPROFILE/Documents/Development",
    [string]$Blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe',
    [ValidateSet('final','ultra')][string]$Quality = 'final'
)
# Blender writes ordinary diagnostics to stderr under Windows PowerShell.
# Check its exit code and expected artifacts after each invocation.
$ErrorActionPreference = 'Continue'
$root = (Resolve-Path "$PSScriptRoot/../../../..").Path
$stage = Join-Path $root 'output/meshy/steam-bots'
$preset = Join-Path $root 'factorioRenderingPreset_v4.blend'
$renderer = Join-Path $root '.codex/skills/meshy-blender-spritesheet/scripts/render_factorio_preset.py'
New-Item -ItemType Directory -Force -Path $stage | Out-Null
foreach ($role in 'logistic','construction') {
    $name = "steam-$role-robot"
    $states = if ($role -eq 'logistic') {4} else {6}
    $model = Join-Path $stage "$name.blend"
    $frames = Join-Path $stage "$role-frames"
    & $Blender --background --factory-startup --python-exit-code 1 --python "$PSScriptRoot/prepare.py" -- (Join-Path $SourceDirectory "$name.glb") $model *> "$stage/$role-prepare.log"
    if ($LASTEXITCODE -or !(Test-Path -LiteralPath $model)) {throw "Preparation failed. See $stage/$role-prepare.log"}
    $options = @('--preset-blend',$preset,'--input',$model,'--asset-name',$name,'--output-dir',$frames,
        '--quality',$Quality,'--directions','16','--animation-frames',$states,'--frames',(16*$states),
        '--initial-angle','90','--passes','object,shadow','--resolution','144','--ortho-scale','4.2',
        '--no-normalize','--lighting-profile','rail-fill','--cycles-compute-device','optix','--fail-framing-risk')
    & $Blender --background --factory-startup --python-exit-code 1 --python $renderer -- @options --preflight-only *> "$stage/$role-preflight.log"
    $manifest = Join-Path $frames 'factorio-preset-render-manifest.json'
    if ($LASTEXITCODE -or !(Test-Path -LiteralPath $manifest)) {throw "Preflight failed. See $stage/$role-preflight.log"}
    $preflight = Get-Content -Raw -LiteralPath $manifest | ConvertFrom-Json
    if (!$preflight.preflight.passed -or $preflight.scene.cycles_device.scene_device -ne 'GPU') {throw "Framing or GPU unavailable. See $manifest"}
    & $Blender --background --factory-startup --python-exit-code 1 --python $renderer -- @options *> "$stage/$role-render.log"
    if ($LASTEXITCODE) {throw "Render failed. See $stage/$role-render.log"}
}
