param(
    [Parameter(Mandatory=$true)][int]$RenderProcessId,
    [Parameter(Mandatory=$true)][long]$StartTimeUtcTicks,
    [Parameter(Mandatory=$true)][string]$ReceiptPath
)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$outputRoot=[IO.Path]::GetFullPath((Join-Path $repo 'output'))+[IO.Path]::DirectorySeparatorChar
$receipt=[IO.Path]::GetFullPath($ReceiptPath)
if(-not $receipt.StartsWith($outputRoot,[StringComparison]::OrdinalIgnoreCase)){throw 'Resource receipt must stay in workspace output.'}
$render=Get-Process -Id $RenderProcessId
if($render.ProcessName -ne 'blender' -or $render.StartTime.ToUniversalTime().Ticks -ne $StartTimeUtcTicks){throw 'Renderer identity changed.'}
$record=@{process_id=$RenderProcessId;start_time_utc_ticks=$StartTimeUtcTicks;status='monitoring';threads=14;
    affinity_mask='0x3fff';poll_ms=500;corrections=0;started_utc=[DateTime]::UtcNow.ToString('o');
    scope='Only this Blender process. Reapply the approved14logical-CPU affinity when render dependencies widen it; no scene/source changes.'}
function Save-Record {
    $record.observed_utc=[DateTime]::UtcNow.ToString('o')
    $temporary=$receipt+'.pending'
    $record | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $temporary -Encoding UTF8
    Move-Item -LiteralPath $temporary -Destination $receipt -Force
}
Save-Record
try{
    while(-not $render.HasExited){
        $render.Refresh()
        if($render.ProcessorAffinity.ToInt64() -ne 16383){
            $record.last_previous_mask=('0x{0:x}' -f $render.ProcessorAffinity.ToInt64())
            $render.ProcessorAffinity=[IntPtr]16383
            $record.corrections++
            Save-Record
        }
        Start-Sleep -Milliseconds 500
    }
    $record.status='renderer-exited'
}catch{
    if($render.HasExited){$record.status='renderer-exited'}else{$record.status='failed';$record.error=$_.Exception.Message}
}finally{
    Save-Record
    $render.Dispose()
}
if($record.status -eq 'failed'){throw $record.error}
