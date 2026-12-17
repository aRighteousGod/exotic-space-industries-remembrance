#==============================================================================
# ESIR FILE MAP
# owns: pack inventory, ZIP comparison, verification and per-pack replacement
# loaded_by: process-v2.ps1; scripts/test-process-v2.ps1
# cadence: explicit deployment; no persistent comparison cache
# forwarded_events: none
# storage_roots: one uniquely named temporary file beside the destination ZIP
# gui_ids: none
# remote_interfaces: none
# rebuild_on: package policy or shipping content changes
#==============================================================================
Set-StrictMode -Version Latest
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Test-EsirDeployExcluded {
    param([string]$RelativePath)
    foreach ($part in $RelativePath.Split('/')) {
        if ($part -in @('.git', '.idea', '.vscode', '.gitignore', '__pycache__')) { return $true }
    }
    return $false
}

function Assert-EsirDeployPlainPath {
    param([string]$Path)
    # Do not traverse junctions, including through ancestors of a selected root.
    $cursor = [IO.Path]::GetFullPath($Path)
    while ($cursor) {
        if (Test-Path -LiteralPath $cursor) {
            if ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
                throw "Reparse point is not a deployment path: $cursor"
            }
        }
        $parent = [IO.Path]::GetDirectoryName($cursor)
        if ($parent -eq $cursor) { break }
        $cursor = $parent
    }
}

function Get-EsirDeployHash {
    param([IO.Stream]$Stream)
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($sha.ComputeHash($Stream)).Replace('-', '').ToLowerInvariant() }
    finally { $sha.Dispose() }
}

function Get-EsirDeployFileHash {
    param([string]$Path)
    $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    try { return Get-EsirDeployHash $stream } finally { $stream.Dispose() }
}

function Assert-EsirDeployRelativePath {
    param([string]$Path)
    if ([string]::IsNullOrWhiteSpace($Path) -or $Path -match '[\\:*?"<>|\x00-\x1f]' -or $Path.StartsWith('/')) {
        throw "Unsafe package path: $Path"
    }
    foreach ($part in $Path.Split('/')) {
        if ($part -in @('', '.', '..') -or $part.EndsWith('.') -or $part.EndsWith(' ') -or
            $part -match '^(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)') { throw "Unsafe package path: $Path" }
    }
}

function Get-EsirDeploySourceFiles {
    param([string]$Source)
    $files = [Collections.Generic.Dictionary[string,object]]::new([StringComparer]::Ordinal)
    $caseNames = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    $pending = [Collections.Generic.Stack[string]]::new()
    $pending.Push($Source)
    while ($pending.Count) {
        foreach ($item in Get-ChildItem -LiteralPath $pending.Pop() -Force -ErrorAction Stop) {
            $relative = $item.FullName.Substring($Source.Length).TrimStart('\', '/').Replace('\', '/')
            if (Test-EsirDeployExcluded $relative) { continue }
            Assert-EsirDeployRelativePath $relative
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Reparse point in pack: $($item.FullName)" }
            if (-not $caseNames.Add($relative)) { throw "Duplicate package path: $relative" }
            if ($item.PSIsContainer) { $pending.Push($item.FullName); continue }
            $files.Add($relative, [pscustomobject]@{
                path = $item.FullName; length = $item.Length; hash = (Get-EsirDeployFileHash $item.FullName)
            })
        }
    }
    return ,$files
}

function Compare-EsirDeployFiles {
    param($SourceFiles, $InstalledFiles)
    $added = 0; $removed = 0; $modified = 0
    foreach ($name in $SourceFiles.Keys) {
        if (-not $InstalledFiles.ContainsKey($name)) { $added++; continue }
        if ($SourceFiles[$name].length -ne $InstalledFiles[$name].length -or
            $SourceFiles[$name].hash -cne $InstalledFiles[$name].hash) { $modified++ }
    }
    foreach ($name in $InstalledFiles.Keys) { if (-not $SourceFiles.ContainsKey($name)) { $removed++ } }
    return [pscustomobject]@{ added = $added; removed = $removed; modified = $modified; equal = ($added + $removed + $modified -eq 0) }
}

function Assert-EsirDeployInfo {
    param($Info, [string]$Name, [string]$Version)
    if ($Info.PSObject.Properties.Name -notcontains 'name' -or $Info.name -cne $Name -or
        $Info.PSObject.Properties.Name -notcontains 'version' -or $Info.version -notmatch '^\d+\.\d+\.\d+$') {
        throw "Invalid pack identity or version for $Name"
    }
    if ($Version -and $Info.version -cne $Version) { throw "Installed metadata version does not match $Name $Version" }
}

function Get-EsirDeployZipInventory {
    param([string]$Path, [string]$Name, [string]$Version)
    Assert-EsirDeployPlainPath $Path
    $files = [Collections.Generic.Dictionary[string,object]]::new([StringComparer]::Ordinal)
    $entries = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    $root = $null; $info = $null
    $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    try {
        $archive = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Read, $true)
        try {
            foreach ($entry in $archive.Entries) {
                $entryName = $entry.FullName.Replace('\', '/')
                $directory = $entryName.EndsWith('/')
                $entryName = $entryName.TrimEnd('/')
                Assert-EsirDeployRelativePath $entryName
                if (-not $entries.Add($entryName)) { throw "Duplicate ZIP entry: $entryName" }
                $parts = $entryName -split '/', 2
                if ($parts[0] -cne $Name -and $parts[0] -cne "${Name}_${Version}") { throw "Unexpected ZIP root in $Path" }
                if ($root -and $root -cne $parts[0]) { throw "Multiple ZIP roots in $Path" }
                $root = $parts[0]
                if ($directory) { continue }
                if ($parts.Count -ne 2) { throw "File outside ZIP pack root: $entryName" }
                $relative = $parts[1]
                if (Test-EsirDeployExcluded $relative) { continue }
                $content = $entry.Open()
                try { $hash = Get-EsirDeployHash $content } finally { $content.Dispose() }
                $files.Add($relative, [pscustomobject]@{ length = $entry.Length; hash = $hash })
                if ($relative -ceq 'info.json') {
                    $reader = [IO.StreamReader]::new($entry.Open(), [Text.Encoding]::UTF8, $true)
                    try { $info = $reader.ReadToEnd() | ConvertFrom-Json } finally { $reader.Dispose() }
                }
            }
            if (-not $info) { throw "Missing root info.json in $Path" }
            Assert-EsirDeployInfo $info $Name $Version
        } finally { $archive.Dispose() }
        # Hash the exact archive under the same read lock for later drift detection.
        $stream.Position = 0
        $archiveHash = Get-EsirDeployHash $stream
    } finally { $stream.Dispose() }
    return [pscustomobject]@{ files = $files; archive_hash = $archiveHash }
}

function Assert-EsirDeployNoFolderConflict {
    param([string]$ModsPath, [string]$Name)
    foreach ($folder in Get-ChildItem -LiteralPath $ModsPath -Directory -Force -ErrorAction Stop) {
        if ($folder.Name -ieq $Name -or $folder.Name -imatch ('^' + [regex]::Escape($Name) + '_\d+\.\d+\.\d+$')) {
            throw "Conflicting unpacked installation: $($folder.FullName)"
        }
    }
}

function Get-EsirSelectiveDeployPlan {
    param([string]$RepoRoot, [string]$ModsPath)
    $rows = [Collections.Generic.List[object]]::new()
    $states = [Collections.Generic.List[object]]::new()
    $errors = [Collections.Generic.List[string]]::new()
    $folders = @(Get-ChildItem -LiteralPath $RepoRoot -Directory -Force -ErrorAction Stop |
        Where-Object { $_.Name -cmatch '^exotic-space-industries-remembrance(?:-(?:graphics|soundtrack)-[1-9][0-9]*)?$' } |
        Sort-Object Name)
    if (-not $folders.Count) { throw 'No ESIR source packs were found.' }
    foreach ($folder in $folders) {
        $row = [pscustomobject]@{
            pack = $folder.Name; version = $null; status = 'not attempted'; added = 0; removed = 0; modified = 0
            reason = $null; destination = $null
        }
        $rows.Add($row)
        try {
            Assert-EsirDeployPlainPath $folder.FullName
            $infoPath = Join-Path $folder.FullName 'info.json'
            $infoHash = Get-EsirDeployFileHash $infoPath
            $info = Get-Content -LiteralPath $infoPath -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json
            Assert-EsirDeployInfo $info $folder.Name
            $row.version = $info.version
            $row.destination = Join-Path $ModsPath ("{0}_{1}.zip" -f $info.name, $info.version)
            Assert-EsirDeployNoFolderConflict $ModsPath $info.name
            Assert-EsirDeployPlainPath $row.destination
            $sourceFiles = Get-EsirDeploySourceFiles $folder.FullName
            if ($sourceFiles['info.json'].hash -cne $infoHash) { throw 'Source metadata changed during comparison.' }
            $installedHash = $null
            if (Test-Path -LiteralPath $row.destination) {
                $installed = Get-EsirDeployZipInventory $row.destination $info.name $info.version
                $installedHash = $installed.archive_hash
                $difference = Compare-EsirDeployFiles $sourceFiles $installed.files
                $row.added = $difference.added; $row.removed = $difference.removed; $row.modified = $difference.modified
                $row.status = if ($difference.equal) { 'unchanged' } else { 'planned' }
                $row.reason = if ($difference.equal) { 'Identical shipping contents' } else { 'Shipping contents differ' }
            } else {
                $row.added = $sourceFiles.Count; $row.status = 'planned'; $row.reason = 'Current-version ZIP is missing'
            }
            $states.Add([pscustomobject]@{ row = $row; source = $folder.FullName; files = $sourceFiles; installed_hash = $installedHash })
        } catch {
            $row.status = 'failed'; $row.reason = $_.Exception.Message
            $errors.Add("$($folder.Name): $($_.Exception.Message)")
        }
    }
    return [pscustomobject]@{ rows = $rows.ToArray(); states = $states.ToArray(); errors = $errors.ToArray() }
}

function New-EsirDeployArchive {
    param($State, [string]$Path, [ref]$Created)
    # The caller exclusively owns this random sibling path. CreateNew refuses a
    # collision; ZIP verification compares the bytes actually written to the plan.
    $stream = [IO.File]::Open($Path, [IO.FileMode]::CreateNew, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
    $Created.Value = $true
    try {
        $archive = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Create, $true)
        try {
            foreach ($relative in @($State.files.Keys | Sort-Object)) {
                $path = $State.files[$relative].path
                Assert-EsirDeployPlainPath $path
                $originStream = [IO.File]::Open($path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
                try {
                    $entry = $archive.CreateEntry("$($State.row.pack)_$($State.row.version)/$relative", [IO.Compression.CompressionLevel]::Optimal)
                    $entry.LastWriteTime = [DateTimeOffset]::new(1980, 1, 1, 0, 0, 0, [TimeSpan]::Zero)
                    $output = $entry.Open()
                    try { $originStream.CopyTo($output) } finally { $output.Dispose() }
                } finally { $originStream.Dispose() }
            }
        } finally { $archive.Dispose() }
        $stream.Flush($true)
    } finally { $stream.Dispose() }
}

function Publish-EsirDeployArchive {
    param($State, [string]$Temporary, [string]$ModsPath)
    Assert-EsirDeployPlainPath $ModsPath
    Assert-EsirDeployNoFolderConflict $ModsPath $State.row.pack
    Assert-EsirDeployPlainPath $State.row.destination
    if ($State.installed_hash) {
        if (-not (Test-Path -LiteralPath $State.row.destination -PathType Leaf)) {
            throw 'Destination changed after comparison; rerun to compare the new installation.'
        }
        if ((Get-EsirDeployFileHash $State.row.destination) -cne $State.installed_hash) {
            throw 'Destination changed after comparison; rerun to compare the new installation.'
        }
        # Reuse the repository's same-volume atomic rename primitive. File.Replace
        # additionally merges ACLs and can require rights beyond ordinary Modify.
        # Loading this native helper does not register runs or invoke Python/Git.
        if (-not ('EsirArtifactFile' -as [type])) {
            . (Join-Path $PSScriptRoot 'esir-housekeeping.ps1')
            Initialize-EsirHousekeepingNative
        }
        [EsirArtifactFile]::Replace($Temporary, $State.row.destination)
    } else {
        # File.Move without overwrite also rejects a destination created meanwhile.
        [IO.File]::Move($Temporary, $State.row.destination)
    }
}

function Invoke-EsirDeployPack {
    param($State, [string]$ModsPath)
    $temporary = Join-Path $ModsPath ('.esir-deploy-' + [guid]::NewGuid().ToString('N') + '.tmp')
    $created = $false
    try {
        New-EsirDeployArchive $State $temporary ([ref]$created)
        $verified = Get-EsirDeployZipInventory $temporary $State.row.pack $State.row.version
        if (-not (Compare-EsirDeployFiles $State.files $verified.files).equal) { throw 'Packaged contents differ from the comparison snapshot.' }
        Assert-EsirDeployPlainPath $State.source
        $current = Get-EsirDeploySourceFiles $State.source
        if (-not (Compare-EsirDeployFiles $State.files $current).equal) { throw 'Source inventory changed during packaging.' }
        Publish-EsirDeployArchive $State $temporary $ModsPath
    } finally {
        # Only this exact transient file is owned here. No recursive cleanup, old
        # versions or unrelated temporary files are included in deployment cleanup.
        if ($created -and (Test-Path -LiteralPath $temporary -PathType Leaf)) {
            Assert-EsirDeployPlainPath $temporary
            Remove-Item -LiteralPath $temporary -Force -ErrorAction Stop
        }
    }
}

function Invoke-EsirSelectiveDeploy {
    [CmdletBinding()]
    param([string]$RepoRoot, [string]$ModsPath, [switch]$PlanOnly)
    $result = [pscustomobject]@{
        overall_status = 'ok'; plan_only = [bool]$PlanOnly; repo_root = $RepoRoot; mods_path = $ModsPath
        packs = @(); error = $null
    }
    $mutex = $null; $acquired = $false
    try {
        # Resolve explicit relative overrides against PowerShell's location,
        # which can differ from the process working directory used by .NET.
        $RepoRoot = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($RepoRoot)
        $ModsPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ModsPath)
        if ($RepoRoot -ne [IO.Path]::GetPathRoot($RepoRoot)) { $RepoRoot = $RepoRoot.TrimEnd('\', '/') }
        if ($ModsPath -ne [IO.Path]::GetPathRoot($ModsPath)) { $ModsPath = $ModsPath.TrimEnd('\', '/') }
        $result.repo_root = $RepoRoot; $result.mods_path = $ModsPath
        foreach ($path in @($RepoRoot, $ModsPath)) {
            Assert-EsirDeployPlainPath $path
            if (-not (Test-Path -LiteralPath $path -PathType Container)) { throw "Directory does not exist: $path" }
        }
        # Serialize v2 writers without leaving a lock file or writing in preview.
        $bytes = [Text.Encoding]::UTF8.GetBytes($ModsPath.ToUpperInvariant())
        $nameStream = [IO.MemoryStream]::new($bytes, $false)
        try { $mutexName = 'Local\ESIR-process-v2-' + (Get-EsirDeployHash $nameStream) } finally { $nameStream.Dispose() }
        $mutex = [Threading.Mutex]::new($false, $mutexName)
        try { $acquired = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $acquired = $true }
        if (-not $acquired) { throw 'Another v2 deployment is using this mods directory.' }
        $plan = Get-EsirSelectiveDeployPlan $RepoRoot $ModsPath
        $result.packs = $plan.rows
        if ($plan.errors.Count) {
            foreach ($row in $result.packs) { if ($row.status -eq 'planned') { $row.status = 'not attempted' } }
            throw ('Comparison failed; no packs were deployed. ' + ($plan.errors -join '; '))
        }
        if (-not $PlanOnly) {
            $pending = @($plan.states | Where-Object { $_.row.status -eq 'planned' })
            foreach ($state in $pending) { $state.row.status = 'not attempted' }
            foreach ($state in $pending) {
                try {
                    Invoke-EsirDeployPack $state $ModsPath
                    $state.row.status = 'deployed'
                } catch {
                    $state.row.status = 'failed'; $state.row.reason = $_.Exception.Message
                    throw "Deployment stopped at $($state.row.pack): $($_.Exception.Message)"
                }
            }
        }
    } catch { $result.overall_status = 'failed'; $result.error = $_.Exception.Message }
    finally {
        if ($acquired) { $mutex.ReleaseMutex() }
        if ($mutex) { $mutex.Dispose() }
    }
    return $result
}
