[CmdletBinding()]
param([Parameter(Mandatory)][string]$Request)
$ErrorActionPreference = 'Stop'
$data = Get-Content -LiteralPath $Request -Raw -Encoding UTF8 | ConvertFrom-Json
. (Join-Path $PSScriptRoot '../esir-housekeeping.ps1')
if ($data.action -eq 'register') {
    $result = Register-EsirArtifactRun -RepoRoot $data.repo -Workflow 'media-review' `
        -EngineVersion $data.engine -Scenario $data.scenario -Classification $data.classification `
        -PayloadPath $data.payload -RetainedPaths @($data.retained) -Reproduction $data.reproduction
} elseif ($data.action -eq 'complete') {
    $run = Read-EsirArtifactRun -RepoRoot $data.repo -RunId $data.run_id
    $summary = @{
        run_id=$run.id; workflow=$run.workflow; engine_version=$run.engine_version
        repo_root=$run.repo_root; payload_path=$run.payload_path
        timestamp=[DateTime]::UtcNow.ToString('o'); overall_status='ok'
        boundary='Media tooling and retained capture review; not a new native-engine verdict'
    }
    $result = Complete-EsirArtifactRun -RepoRoot $data.repo -RunId $run.id -ExitCode 0 -Summary $summary
    if ($result.status -ne 'success') { throw $result.housekeeping_error }
} elseif ($data.action -eq 'close') {
    $result = Set-EsirArtifactRunState -RepoRoot $data.repo -RunId $data.run_id -Action close
} elseif ($data.action -eq 'status') {
    $result = Read-EsirArtifactRun -RepoRoot $data.repo -RunId $data.run_id
} else { throw 'Unknown storage action' }
$result | ConvertTo-Json -Depth 16 -Compress
