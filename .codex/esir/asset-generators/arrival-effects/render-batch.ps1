param(
    [string]$OutputRoot='output/arrival-effects/production-v1',
    [int]$Samples=32,
    [string]$Frames='1-288',
    [string]$RenderDirectory='renders',
    [switch]$Resume
)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
Push-Location $repo
try {
    $variants=@(@('witness-engine','sim-witness-v2'),@('palimpsest','sim-palimpsest'),@('black-suture','sim-suture'))
    foreach($variant in $variants) {
        $name=$variant[0]
        $manifestPath=$OutputRoot+'/'+$RenderDirectory+'/'+$name+'/render-manifest.json'
        $resumeWorker=$false
        if($Resume -and (Test-Path -LiteralPath $manifestPath)) {
            $previous=Get-Content -LiteralPath $manifestPath -Raw|ConvertFrom-Json
            if($previous.state -eq 'complete' -and $previous.rendered.Count -eq 288) {
                Write-Output ($name+' already complete; preserved')
                continue
            }
            $resumeWorker=$true
        }
        $arguments=@('--background','--factory-startup','--threads','14','--python',
            '.codex/esir/asset-generators/arrival-effects/render.py','--','--variant',$name,
            '--simulation',($OutputRoot+'/'+$variant[1]),'--output',($OutputRoot+'/'+$RenderDirectory+'/'+$name),
            '--frames',$Frames,'--samples',$Samples)
        if($resumeWorker){$arguments+=@('--resume')}
        $worker=Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' `
            -ArgumentList $arguments -WindowStyle Hidden -PassThru `
            -RedirectStandardOutput ($OutputRoot+'/'+$RenderDirectory+'-'+$name+'.stdout.log') `
            -RedirectStandardError ($OutputRoot+'/'+$RenderDirectory+'-'+$name+'.stderr.log')
        $processHandle=$worker.Handle
        if($worker.PriorityClass -ne 'Idle') { $worker.PriorityClass='BelowNormal' }
        # Preserve inherited affinity; render.py applies the shared 14-worker
        # ceiling without widening an existing stricter process limit.
        Write-Output ($name+' pid='+$worker.Id)
        $worker.WaitForExit()
        if($worker.ExitCode -ne 0) { throw ($name+' exited '+$worker.ExitCode) }
        $receipt=Get-Content ($OutputRoot+'/'+$RenderDirectory+'/'+$name+'/render-manifest.json') -Raw|ConvertFrom-Json
        if($receipt.state -ne 'complete') { throw ($name+' did not complete: '+$receipt.error) }
        Write-Output ($name+' complete; frames='+$receipt.rendered.Count)
    }
} finally { Pop-Location }
