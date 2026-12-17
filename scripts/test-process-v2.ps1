#==============================================================================
# ESIR FILE MAP
# owns: isolated selective deployment regression fixtures
# loaded_by: manual invocation
# cadence: after selective deployment changes
# forwarded_events: none
# storage_roots: registered task-owned .factorio-qc scratch and evidence
# gui_ids: none
# remote_interfaces: none
# rebuild_on: selective deployment contract changes
#==============================================================================
[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$testRepo = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'process-v2-lib.ps1')
. (Join-Path $PSScriptRoot 'esir-housekeeping.ps1')
$script:deployChecks = [Collections.Generic.List[string]]::new()
$testRun = Register-EsirArtifactRun -RepoRoot $testRepo -Workflow 'process-v2-tests' -EngineVersion 'host-only' `
    -Classification scratch -Reproduction 'powershell -NoProfile -ExecutionPolicy Bypass -File scripts/test-process-v2.ps1'
$testPayload = Join-Path $testRepo $testRun.payload_path
$temporaryBoundary = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
$isolatedRepo = [IO.Path]::GetFullPath((Join-Path $temporaryBoundary ('esir-process-v2-' + [guid]::NewGuid().ToString('N'))))
$fixtureRun = $null
$fixture = $null; $sources = $null; $mods = $null; $result = $null
$utf8 = [Text.UTF8Encoding]::new($false)
$main = 'exotic-space-industries-remembrance'
$graphics = $main + '-graphics-1'
$soundtrack = $main + '-soundtrack-1'
$names = @($main, $graphics, $soundtrack)
$testResult = 'failed'; $testError = $null

function Assert-DeployTest {
    param([bool]$Condition, [string]$Message)
    if (-not $Condition) { throw $Message }
    $script:deployChecks.Add($Message)
}

function Write-DeployFixture {
    param([string]$Path, [string]$Text)
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($Path))
    [IO.File]::WriteAllText($Path, $Text, $utf8)
}

function Get-DeployFixtureStamp {
    param([string]$Path)
    return (Get-EsirDeployFileHash $Path) + ':' + (Get-Item -LiteralPath $Path).LastWriteTimeUtc.Ticks
}

function New-DeployFixtureZip {
    param([string]$Name, [switch]$Versioned, [string]$ExtraEntry, [string]$DuplicateEntry, [switch]$WrongIdentity)
    $target = Join-Path $mods ($Name + '_1.0.0.zip')
    # Independent fixture writer: legacy compression, reverse entry order and
    # explicit directory records exercise normalization in the production reader.
    if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target }
    $archive = [IO.Compression.ZipFile]::Open($target, [IO.Compression.ZipArchiveMode]::Create)
    try {
        $prefix = if ($Versioned) { $Name + '_1.0.0/' } else { $Name + '/' }
        [void]$archive.CreateEntry($prefix)
        foreach ($path in @('data.lua', 'info.json')) {
            $entry = $archive.CreateEntry($prefix + $path, [IO.Compression.CompressionLevel]::NoCompression)
            $writer = [IO.StreamWriter]::new($entry.Open(), $utf8)
            try {
                $text = [IO.File]::ReadAllText((Join-Path (Join-Path $sources $Name) $path))
                if ($WrongIdentity -and $path -eq 'info.json') { $text = $text.Replace($Name, 'wrong-pack') }
                $writer.Write($text)
            } finally { $writer.Dispose() }
        }
        if ($ExtraEntry) { [void]$archive.CreateEntry($ExtraEntry) }
        if ($DuplicateEntry) { [void]$archive.CreateEntry($prefix + $DuplicateEntry) }
    } finally { $archive.Dispose() }
}

function Assert-DeployFixtureClean {
    Assert-DeployTest (@(Get-ChildItem -LiteralPath $mods -Force -Filter '.esir-deploy-*').Count -eq 0) 'No deployment temporary files remain.'
}

try {
    # Like the managed-storage regression harness, keep actively rewritten ZIPs
    # outside editor-watched output. Register their isolated ownership before use.
    if (-not $isolatedRepo.StartsWith($temporaryBoundary, [StringComparison]::OrdinalIgnoreCase)) { throw 'Fixture escaped the temporary boundary.' }
    [void][IO.Directory]::CreateDirectory($isolatedRepo)
    & git -C $isolatedRepo init -q
    if ($LASTEXITCODE -ne 0) { throw 'Cannot initialize isolated fixture repository.' }
    Write-DeployFixture (Join-Path $isolatedRepo '.gitignore') ".factorio-qc/`n"
    $fixtureRun = Register-EsirArtifactRun -RepoRoot $isolatedRepo -Workflow 'process-v2-fixtures' -EngineVersion 'host-only' `
        -Classification scratch -Reproduction 'scripts/test-process-v2.ps1 (isolated host fixtures)'
    $fixture = Join-Path (Join-Path $isolatedRepo $fixtureRun.payload_path) 'fixture'
    $sources = Join-Path $fixture 'source'
    $mods = Join-Path $fixture 'mods'
    [void][IO.Directory]::CreateDirectory($mods)
    foreach ($name in $names) {
        $source = Join-Path $sources $name
        Write-DeployFixture (Join-Path $source 'info.json') ('{"name":"' + $name + '","version":"1.0.0"}')
        Write-DeployFixture (Join-Path $source 'data.lua') 'original'
    }
    $mainZip = Join-Path $mods ($main + '_1.0.0.zip')
    $graphicsZip = Join-Path $mods ($graphics + '_1.0.0.zip')
    $soundtrackZip = Join-Path $mods ($soundtrack + '_1.0.0.zip')
    Write-DeployFixture (Join-Path $mods 'unrelated.zip') 'foreign pack sentinel'
    Write-DeployFixture (Join-Path $mods ($main + '_0.9.0.zip')) 'older version sentinel'
    Write-DeployFixture (Join-Path $mods 'mod-list.json') '{"mods":[]}'
    $sentinels = @{}
    foreach ($path in Get-ChildItem -LiteralPath $mods -File) { $sentinels[$path.FullName] = Get-DeployFixtureStamp $path.FullName }

    $result = Invoke-EsirSelectiveDeploy $sources $mods -PlanOnly
    Assert-DeployTest ($result.overall_status -eq 'ok' -and @($result.packs | Where-Object status -eq 'planned').Count -eq 3) 'Missing packs are previewed for installation.'
    Assert-DeployTest (-not (Test-Path -LiteralPath $mainZip)) 'Preview does not create an archive.'
    $result = Invoke-EsirSelectiveDeploy $sources $mods
    Assert-DeployTest ($result.overall_status -eq 'ok' -and @($result.packs | Where-Object status -eq 'deployed').Count -eq 3) "Missing packs deploy successfully: $($result.error)"
    $stamp = Get-DeployFixtureStamp $mainZip
    $result = Invoke-EsirSelectiveDeploy $sources $mods
    Assert-DeployTest ($result.overall_status -eq 'ok' -and @($result.packs | Where-Object status -eq 'unchanged').Count -eq 3) 'Second deployment is a no-op.'
    Assert-DeployTest ((Get-DeployFixtureStamp $mainZip) -ceq $stamp) 'Unchanged archive bytes and timestamp are preserved.'
    foreach ($name in $names) { New-DeployFixtureZip $name -Versioned:($name -eq $soundtrack) }
    (Get-Item -LiteralPath (Join-Path $sources "$main/data.lua")).LastWriteTimeUtc = [DateTime]::UtcNow.AddYears(-1)
    Write-DeployFixture (Join-Path $sources "$main/.gitignore") '*.example'
    Write-DeployFixture (Join-Path $sources "$graphics/__pycache__/cached.bin") 'excluded'
    Write-DeployFixture (Join-Path $sources 'outside-pack.txt') 'outside'
    $result = Invoke-EsirSelectiveDeploy $sources $mods -PlanOnly
    Assert-DeployTest ($result.overall_status -eq 'ok' -and @($result.packs | Where-Object status -eq 'unchanged').Count -eq 3) 'Roots, compression, directory entries, timestamps and exclusions normalize.'

    $stamp = Get-DeployFixtureStamp $mainZip
    Write-DeployFixture (Join-Path $sources "$graphics/data.lua") 'modified'
    $result = Invoke-EsirSelectiveDeploy $sources $mods -PlanOnly
    Assert-DeployTest (@($result.packs | Where-Object status -eq 'planned').Count -eq 1 -and $result.packs[1].modified -eq 1) 'Same-size content changes select exactly one pack.'
    $result = Invoke-EsirSelectiveDeploy $sources $mods
    Assert-DeployTest ($result.overall_status -eq 'ok' -and $result.packs[1].status -eq 'deployed') "One changed pack deploys: $($result.error)"
    Assert-DeployTest ((Get-DeployFixtureStamp $mainZip) -ceq $stamp) 'An unrelated pack stays untouched during deployment.'
    Move-Item -LiteralPath (Join-Path $sources "$graphics/data.lua") -Destination (Join-Path $sources "$graphics/renamed.lua")
    Write-DeployFixture (Join-Path $sources "$main/added.lua") 'addition'
    $result = Invoke-EsirSelectiveDeploy $sources $mods -PlanOnly
    Assert-DeployTest ($result.packs[1].added -eq 1 -and $result.packs[1].removed -eq 1 -and $result.packs[0].added -eq 1) 'Renames, additions and deletions are detected.'
    $result = Invoke-EsirSelectiveDeploy $sources $mods
    Assert-DeployTest ($result.overall_status -eq 'ok' -and @($result.packs | Where-Object status -eq 'deployed').Count -eq 2) 'Multiple changed packs deploy exactly the selected set.'
    $result = Invoke-EsirSelectiveDeploy $sources $mods
    Assert-DeployTest (@($result.packs | Where-Object status -eq 'unchanged').Count -eq 3) 'Deletion and rename deployment converges to a no-op.'

    # Invalid later packs prevent even an earlier valid candidate being written.
    Write-DeployFixture (Join-Path $sources "$main/data.lua") 'pending-change'
    $stamp = Get-DeployFixtureStamp $mainZip
    Write-DeployFixture $soundtrackZip 'not a zip'
    $result = Invoke-EsirSelectiveDeploy $sources $mods
    Assert-DeployTest ($result.overall_status -eq 'failed' -and $result.packs[0].status -eq 'not attempted' -and $result.packs[2].status -eq 'failed') 'Corrupt archive stops the entire comparison phase.'
    Assert-DeployTest ((Get-DeployFixtureStamp $mainZip) -ceq $stamp) 'Comparison failure writes no earlier candidate.'
    foreach ($bad in @(
        @{ ExtraEntry = "$soundtrack/../escape" },
        @{ ExtraEntry = "$soundtrack/CON.txt" },
        @{ DuplicateEntry = 'data.lua' },
        @{ DuplicateEntry = 'DATA.lua' },
        @{ ExtraEntry = "$($soundtrack)_1.0.0/other.lua" },
        @{ WrongIdentity = $true }
    )) {
        New-DeployFixtureZip $soundtrack @bad
        $result = Invoke-EsirSelectiveDeploy $sources $mods -PlanOnly
        Assert-DeployTest ($result.overall_status -eq 'failed' -and $result.packs[2].status -eq 'failed') ('Invalid ZIP is rejected: ' + ($bad | ConvertTo-Json -Compress))
    }
    New-DeployFixtureZip $soundtrack
    $conflict = Join-Path $mods ($main + '_1.0.0')
    [void][IO.Directory]::CreateDirectory($conflict)
    $result = Invoke-EsirSelectiveDeploy $sources $mods -PlanOnly
    Assert-DeployTest ($result.overall_status -eq 'failed' -and $result.packs[0].reason -like '*unpacked*') 'Conflicting unpacked installation is rejected.'
    [IO.Directory]::Delete($conflict)

    # Override a private boundary only within this child scope. No test switches
    # or failure-injection hooks are added to the public deployment interface.
    $archiveWriter = ${function:New-EsirDeployArchive}
    $sourceDrift = & {
        function New-EsirDeployArchive {
            param($State, [string]$Path, [ref]$Created)
            & $archiveWriter $State $Path $Created
            Write-DeployFixture (Join-Path $State.source 'concurrent.lua') 'concurrent source change'
        }
        Invoke-EsirSelectiveDeploy $sources $mods
    }
    Assert-DeployTest ($sourceDrift.overall_status -eq 'failed' -and $sourceDrift.error -like '*inventory changed*') 'Source edits during packaging stop promotion.'
    Assert-DeployTest ((Get-DeployFixtureStamp $mainZip) -ceq $stamp) 'Source drift preserves the installed archive.'
    Remove-Item -LiteralPath (Join-Path $sources "$main/concurrent.lua")
    Assert-DeployFixtureClean

    $destinationDrift = & {
        function New-EsirDeployArchive {
            param($State, [string]$Path, [ref]$Created)
            & $archiveWriter $State $Path $Created
            Write-DeployFixture $State.row.destination 'external replacement'
        }
        Invoke-EsirSelectiveDeploy $sources $mods
    }
    Assert-DeployTest ($destinationDrift.overall_status -eq 'failed' -and $destinationDrift.error -like '*Destination changed*') 'Destination edits after comparison stop promotion.'
    Assert-DeployTest ([IO.File]::ReadAllText($mainZip) -ceq 'external replacement') 'External destination edits are preserved.'
    New-DeployFixtureZip $main
    Assert-DeployFixtureClean

    foreach ($name in $names) { Write-DeployFixture (Join-Path $sources "$name/batch.lua") 'batch edit' }
    $graphicsStamp = Get-DeployFixtureStamp $graphicsZip
    $soundtrackStamp = Get-DeployFixtureStamp $soundtrackZip
    $publisher = ${function:Publish-EsirDeployArchive}
    $batchFailure = & {
        function Publish-EsirDeployArchive {
            param($State, [string]$Temporary, [string]$ModsPath)
            if ($State.row.pack -eq $graphics) {
                $locked = [IO.File]::Open($State.row.destination, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
                try { & $publisher $State $Temporary $ModsPath } finally { $locked.Dispose() }
            } else { & $publisher $State $Temporary $ModsPath }
        }
        Invoke-EsirSelectiveDeploy $sources $mods
    }
    Assert-DeployTest ($batchFailure.overall_status -eq 'failed' -and $batchFailure.packs[0].status -eq 'deployed' -and
        $batchFailure.packs[1].status -eq 'failed' -and $batchFailure.packs[2].status -eq 'not attempted') 'A real replacement lock retains earlier successes and stops later packs.'
    Assert-DeployTest ((Get-DeployFixtureStamp $graphicsZip) -ceq $graphicsStamp -and (Get-DeployFixtureStamp $soundtrackZip) -ceq $soundtrackStamp) 'Failed and not-attempted packs preserve bytes and timestamps.'
    Assert-DeployFixtureClean
    $result = Invoke-EsirSelectiveDeploy $sources $mods
    Assert-DeployTest ($result.overall_status -eq 'ok' -and $result.packs[0].status -eq 'unchanged' -and @($result.packs | Where-Object status -eq 'deployed').Count -eq 2) "Rerun resumes only the packs that still differ: $($result.error)"

    $entryPoint = Join-Path $testRepo 'process-v2.ps1'
    Push-Location $fixture
    try {
        $relativePlan = Invoke-EsirSelectiveDeploy './source' './mods' -PlanOnly
        Assert-DeployTest ($relativePlan.overall_status -eq 'ok' -and $relativePlan.repo_root -eq $sources -and $relativePlan.mods_path -eq $mods) 'Relative path overrides resolve against the PowerShell location.'
        Write-DeployFixture (Join-Path $sources "$main/cli.lua") 'cold-start native helper deployment'
        $text = & powershell -NoProfile -ExecutionPolicy Bypass -File $entryPoint -RepoRoot $sources -ModsPath $mods -AsJson
        $cliExit = $LASTEXITCODE
        $cli = $text | Out-String | ConvertFrom-Json
        Assert-DeployTest ($cliExit -eq 0 -and $cli.packs[0].status -eq 'deployed' -and @($cli.packs | Where-Object status -eq 'unchanged').Count -eq 2) "Fresh CLI process loads native replacement helper: $($cli.error)"
        $text = & powershell -NoProfile -ExecutionPolicy Bypass -File $entryPoint -RepoRoot $sources -ModsPath $mods -PlanOnly -AsJson
        $cliExit = $LASTEXITCODE
        $cli = $text | Out-String | ConvertFrom-Json
        Assert-DeployTest ($cliExit -eq 0 -and $cli.packs.Count -eq 3 -and $cli.plan_only) 'CLI works from another working directory with structured output.'
        $text = & powershell -NoProfile -ExecutionPolicy Bypass -File $entryPoint -RepoRoot $sources -ModsPath (Join-Path $fixture 'missing') -PlanOnly -AsJson
        Assert-DeployTest ($LASTEXITCODE -eq 1 -and ($text | Out-String | ConvertFrom-Json).overall_status -eq 'failed') 'CLI returns nonzero on failure without creating the destination.'
    } finally { Pop-Location }
    foreach ($path in $sentinels.Keys) {
        Assert-DeployTest ((Get-DeployFixtureStamp $path) -ceq $sentinels[$path]) "Sentinel preserved: $([IO.Path]::GetFileName($path))"
    }
    Assert-DeployFixtureClean
    $testResult = 'ok'
} catch { $testError = $_.Exception.Message }
finally {
    $summary = [ordered]@{
        run_id = $testRun.id; workflow = $testRun.workflow; engine_version = $testRun.engine_version
        repo_root = $testRun.repo_root; payload_path = $testRun.payload_path; timestamp = [DateTime]::UtcNow.ToString('o')
        overall_status = $testResult; checks = $script:deployChecks.ToArray(); error = $testError
        last_result = $result; isolated_fixture_repo = $isolatedRepo
    }
    [IO.File]::WriteAllText((Join-Path $testPayload 'summary.json'), ($summary | ConvertTo-Json -Depth 8), $utf8)
    $exitCode = if ($testResult -eq 'ok') { 0 } else { 1 }
    if ($fixtureRun) {
        $fixtureSummary = @{
            run_id = $fixtureRun.id; workflow = $fixtureRun.workflow; engine_version = $fixtureRun.engine_version
            repo_root = $fixtureRun.repo_root; payload_path = $fixtureRun.payload_path; timestamp = [DateTime]::UtcNow.ToString('o')
            overall_status = $testResult; evidence = (Join-Path $testPayload 'summary.json')
        }
        $fixtureCompleted = Complete-EsirArtifactRun -RepoRoot $isolatedRepo -RunId $fixtureRun.id -ExitCode $exitCode -Summary $fixtureSummary
        [void](Set-EsirArtifactRunState -RepoRoot $isolatedRepo -RunId $fixtureRun.id -Action close)
        if ($testResult -eq 'ok' -and $fixtureCompleted.status -ne 'success') { throw 'Isolated fixture completion failed.' }
    }
    # Retain unexpected failures. After success, the canonical registered summary
    # owns the evidence and this exact disposable repository has no more consumers.
    if ($testResult -eq 'ok') {
        if (-not $isolatedRepo.StartsWith($temporaryBoundary, [StringComparison]::OrdinalIgnoreCase)) { throw 'Fixture escaped the temporary boundary.' }
        Assert-EsirDeployPlainPath $isolatedRepo
        if (@(Get-ChildItem -LiteralPath $isolatedRepo -Recurse -Force | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }).Count) { throw 'Fixture contains a reparse point; refusing recursive cleanup.' }
        Remove-Item -LiteralPath $isolatedRepo -Recurse -Force
    }
    $completed = Complete-EsirArtifactRun -RepoRoot $testRepo -RunId $testRun.id -ExitCode $exitCode -Summary $summary
    $closed = Set-EsirArtifactRunState -RepoRoot $testRepo -RunId $testRun.id -Action close
    Write-Host "Selective deployment: $testResult; $($script:deployChecks.Count) assertions; evidence: $testPayload"
    if ($testResult -eq 'ok' -and $completed.status -ne 'success') { throw "Housekeeping completion failed: $($completed.housekeeping_error)" }
}
if ($testError) { throw $testError }
