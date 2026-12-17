param(
    [Parameter(Mandatory=$true)][string]$PlanPath,
    [switch]$PlanOnly
)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$plan=Get-Content -LiteralPath $PlanPath -Raw | ConvertFrom-Json
$dossier=Join-Path $repo 'output/geothermal-completion-r1'
$statePath=Join-Path $dossier 'lance-to-bloom-queue-r2-state.json'
$cancelPath=Join-Path $dossier 'lance-to-bloom-queue-r2.cancel'
function Test-Bindings {
    foreach($entry in $plan.bindings.PSObject.Properties){
        if((Get-FileHash -LiteralPath $entry.Name -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value){
            throw ('Queued input changed: '+$entry.Name)
        }
    }
}
Test-Bindings
$launcher=Get-Process -Id $plan.lance_launcher_pid -ErrorAction Stop
if($launcher.ProcessName -ne 'powershell' -or $launcher.StartTime.ToUniversalTime().Ticks -ne $plan.lance_launcher_start_ticks){
    throw 'Lance launcher identity changed; reconcile instead of repeating work.'
}
$null=$launcher.Handle
if($PlanOnly){
    @{passed=$true;bindings=@($plan.bindings.PSObject.Properties).Count;
        scope='Exact live predecessor and frozen next-job inputs. No render launched or process setting changed.'} | ConvertTo-Json
    $launcher.Dispose()
    exit 0
}
if(Test-Path -LiteralPath $statePath){throw 'Preserve the existing queue receipt; reconcile before another launch.'}
$state=@{status='waiting-for-lance';queue_pid=$PID;queue_start_ticks=(Get-Process -Id $PID).StartTime.ToUniversalTime().Ticks;
    plan_sha256=(Get-FileHash -LiteralPath $PlanPath -Algorithm SHA256).Hash.ToLowerInvariant();
    lance_run_id=$plan.lance_run_id;lance_launcher_pid=$plan.lance_launcher_pid;
    started_utc=[DateTime]::UtcNow.ToString('o');affinity_monitor=$false;
    cancellation='Create lance-to-bloom-queue-r2.cancel before Bloom admission. Waiting uses the predecessor handle; cancellation never kills rendering.'}
function Save-State {
    $state.observed_utc=[DateTime]::UtcNow.ToString('o')
    $temporary=$statePath+'.pending'
    $state | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $temporary -Encoding UTF8
    Move-Item -LiteralPath $temporary -Destination $statePath -Force
}
function Test-Cancelled {
    if(Test-Path -LiteralPath $cancelPath){$state.status='cancelled-before-bloom';Save-State;return $true}
    return $false
}
Save-State
try{
    if(Test-Cancelled){return}
    # Wait on the retained process handle. No affinity polling, corrections or
    # repeated process-settings queries occur while the predecessor renders.
    $launcher.WaitForExit()
    if($launcher.ExitCode -ne 0){throw ('Lance launcher exited '+$launcher.ExitCode+'; no automatic retry.')}
    if(Test-Cancelled){return}
    Test-Bindings
    $active=Get-Content -LiteralPath $plan.lance_state -Raw | ConvertFrom-Json
    if($active.run_id -ne $plan.lance_run_id -or $active.status -ne 'success' -or $active.task_open){
        throw 'Lance did not close successfully; preserve its partial output.'
    }
    if(Get-Process -Name blender,factorio -ErrorAction SilentlyContinue){throw 'Heavy lane occupied after lance exit.'}
    $state.status='validating-completed-lance';Save-State
    & python -B $plan.validator --active $plan.lance_state --receipt $plan.completion_receipt
    if($LASTEXITCODE -ne 0){throw 'Full lance inventory/identity validation failed; Bloom not started.'}
    if(Test-Cancelled){return}
    Test-Bindings
    if(Test-Path -LiteralPath (Join-Path $dossier 'bloom-pulse-r2-active.json')){throw 'Bloom already has a run; no duplicate admission.'}
    $state.status='starting-bloom';Save-State
    $arguments=@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$plan.bloom_launcher+'"'))
    $bloom=Start-Process -FilePath 'powershell.exe' -ArgumentList $arguments -WorkingDirectory $repo -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $dossier 'bloom-pulse-r2-launcher.log') `
        -RedirectStandardError (Join-Path $dossier 'bloom-pulse-r2-launcher.stderr.log')
    $null=$bloom.Handle
    $state.status='bloom-running';$state.bloom_launcher_pid=$bloom.Id
    $state.bloom_launcher_start_ticks=$bloom.StartTime.ToUniversalTime().Ticks;Save-State
    try{
        $bloom.WaitForExit()
        if($bloom.ExitCode -ne 0){throw ('Bloom launcher exited '+$bloom.ExitCode+'; no automatic retry.')}
    }finally{$bloom.Dispose()}
    $bloomState=Get-Content -LiteralPath (Join-Path $dossier 'bloom-pulse-r2-active.json') -Raw | ConvertFrom-Json
    if($bloomState.status -ne 'success' -or $bloomState.task_open){throw 'Bloom batch needs reconciliation.'}
    $state.status='bloom-closed-awaiting-review';$state.bloom_run_id=$bloomState.run_id
    $state.next='Inspect raw pulses, pack reviewed frames, native day/night capture and OpenRV/user review. No machinery admission or promotion by this queue.'
    Save-State
}catch{
    $state.status='failed-needs-reconciliation';$state.error=$_.Exception.Message;Save-State
    throw
}finally{$launcher.Dispose()}
