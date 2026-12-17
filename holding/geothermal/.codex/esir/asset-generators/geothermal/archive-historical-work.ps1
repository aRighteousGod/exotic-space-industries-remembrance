param([ValidateSet('Plan','Copy','Cutover','Retire','Verify')][string]$Phase='Plan',[switch]$FunctionsOnly)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..')).TrimEnd('\')
. (Join-Path $repo 'scripts/esir-housekeeping.ps1')
Initialize-EsirHousekeepingNative
$archiveRoot='D:\ESIR\archive\geothermal\53d3dd95a778'
$receiptRoot=Join-Path $repo 'output/geothermal-completion-r1/storage-archive-r1'
$pin='User-approved historical geothermal archive on D:; preserve original evidence and C: compatibility paths. See output/geothermal-completion-r1/storage-archive-r1.'
$specs=@(
    @{name='geothermal-nexus-resumed-r1';id='463b7a4dd4524a27ad20997c5faabe22';payload='output/geothermal-nexus-resumed-r1'},
    @{name='geothermal-nexus-ultra-r1';id='66f3213fc20e4efc8ff2d7c3673a41d5';payload='output/geothermal-nexus-ultra-r1/managed'},
    @{name='geothermal-multiplayer-engine-2.1.24';id='31540a22b0b74e31af6dce200ee9dd7d';payload='output/geothermal-multiplayer-engine-2.1.24'}
)

# This adapter is deliberately limited to three legacy protected-evidence roots.
# It does not relax managed storage's reparse-point rules or rewrite old receipts.
function Assert-Plain([string]$Path) {
    $cursor=[IO.Path]::GetFullPath($Path)
    while($cursor){
        try{
            if([IO.File]::GetAttributes([EsirArtifactFile]::ExtendedPath($cursor)) -band [IO.FileAttributes]::ReparsePoint){throw "Unexpected reparse point: $cursor"}
        }catch [IO.FileNotFoundException]{}catch [IO.DirectoryNotFoundException]{}
        $parent=[IO.Path]::GetDirectoryName($cursor)
        if($parent -eq $cursor){break};$cursor=$parent
    }
}
function Write-Record([string]$Path,$Value) {
    Assert-Plain $Path
    $temporary=$Path+'.writing'
    [IO.File]::WriteAllText($temporary,($Value | ConvertTo-Json -Depth 30),[Text.UTF8Encoding]::new($false))
    [EsirArtifactFile]::Replace($temporary,$Path)
}
function Read-Record([string]$Path) { Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json }
function Hash-File([string]$Path) { (Get-FileHash -LiteralPath ([EsirArtifactFile]::ExtendedPath($Path)) -Algorithm SHA256).Hash.ToLowerInvariant() }
function Get-Tree([string]$Root) {
    Assert-Plain $Root
    if(-not [IO.Directory]::Exists([EsirArtifactFile]::ExtendedPath($Root))){throw "Missing directory: $Root"}
    $pending=[Collections.Generic.Stack[string]]::new();$pending.Push($Root)
    $files=[Collections.Generic.List[object]]::new();$directories=[Collections.Generic.List[string]]::new()
    while($pending.Count){
        $directory=$pending.Pop();$directories.Add($directory.Substring($Root.Length))
        foreach($entry in [IO.DirectoryInfo]::new([EsirArtifactFile]::ExtendedPath($directory)).EnumerateFileSystemInfos()){
            $entryPath=Join-Path $directory $entry.Name
            if($entry.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Unexpected link: $($entry.FullName)"}
            if($entry.Attributes -band [IO.FileAttributes]::Directory){$pending.Push($entryPath);continue}
            $files.Add([pscustomobject]@{relative=$entryPath.Substring($Root.Length+1);bytes=$entry.Length;
                identity=[EsirArtifactFile]::Identity($entryPath,$true);write_ticks=$entry.LastWriteTimeUtc.Ticks})
        }
    }
    [pscustomobject]@{files=@($files.ToArray() | Sort-Object relative);directories=@($directories.ToArray() | Sort-Object)}
}
function Assert-Tree($Expected,[string]$Root,[switch]$Original,[switch]$Hashes,[switch]$ReturnTree) {
    $tree=Get-Tree $Root
    if(($tree.directories | ConvertTo-Json -Compress) -cne ($Expected.directories | ConvertTo-Json -Compress)){throw "Directory set changed: $Root"}
    if($tree.files.Count -ne $Expected.files.Count){throw "File count changed: $Root"}
    for($index=0;$index -lt $tree.files.Count;$index++){
        $actual=$tree.files[$index];$before=$Expected.files[$index]
        if($actual.relative -cne $before.relative -or $actual.bytes -ne $before.bytes){throw "File set/size changed: $Root"}
        if($Original -and $actual.identity -cne $before.identity){throw "Original identity changed: $($actual.relative)"}
        if($Hashes -and (Hash-File (Join-Path $Root $actual.relative)) -cne $before.sha256){throw "File hash changed: $($actual.relative)"}
    }
    if($ReturnTree){$tree}
}
function Get-CurrentInputs {
    $dossier=Join-Path $repo 'output/geothermal-completion-r1'
    $paths=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    $current=Read-Record (Join-Path $dossier 'lance-recovery-current.json')
    $active=Read-Record (Join-Path $dossier $current.active_state)
    foreach($property in $active.bindings.PSObject.Properties){
        if((Hash-File $property.Name) -cne $property.Value){throw "Active render binding changed: $($property.Name)"}
        [void]$paths.Add($property.Name)
    }
    foreach($argument in $active.command){if([IO.Path]::IsPathRooted($argument) -and (Test-Path -LiteralPath $argument -PathType Leaf)){[void]$paths.Add($argument)}}
    $prior=Read-Record (Join-Path $dossier 'lance-recovery-r2-interrupted.json')
    foreach($field in @('prepared','completed_base_manifest','frozen_renderer')){
        if($prior.PSObject.Properties.Name -contains $field -and $prior.$field){[void]$paths.Add($prior.$field)}
    }
    foreach($planName in @('bloom-pulse-r2/plan.json','machinery-motion-r5-plan.json')){
        $plan=Read-Record (Join-Path $dossier $planName)
        foreach($row in $plan.rows){
            foreach($field in @('source','metadata','prior_manifest')){
                if($row.PSObject.Properties.Name -contains $field -and $row.$field){
                    $hashField=$field+'_sha256'
                    if((Hash-File $row.$field) -cne $row.$hashField){throw "Queued input changed: $($row.$field)"}
                    [void]$paths.Add($row.$field)
                }
            }
        }
    }
    foreach($path in @($paths | Sort-Object)){
        foreach($spec in $specs){if(Test-EsirArtifactWithin $path (Join-Path $repo ('output/'+$spec.name))){throw "Active input overlaps archive: $path"}}
        [pscustomobject]@{path=$path;sha256=Hash-File $path}
    }
}
function Assert-Inputs($Inputs) {
    foreach($inputFile in $Inputs){if((Hash-File $inputFile.path) -cne $inputFile.sha256){throw "Current input changed during archive: $($inputFile.path)"}}
}
function Assert-LegacyRun($Spec,[switch]$Released) {
    $run=Read-EsirArtifactRun -RepoRoot $repo -RunId $Spec.id
    if((Test-EsirCompactQcRun $run) -or $run.classification -ne 'protected-evidence' -or $run.payload_path -cne $Spec.payload){throw 'Only exact legacy protected-evidence registrations may be archived.'}
    $owner=Get-Process -Id $run.creator_pid -ErrorAction SilentlyContinue
    if($owner -and $owner.StartTime.ToUniversalTime().ToString('o') -eq $run.creator_started_at){throw 'Original owner is still live.'}
    if($Released -and ($run.status -ne 'released' -or $run.task_open -or $run.pins -notcontains $pin)){throw 'Archive ownership must be released and pinned.'}
    $run
}
function Assert-CompatibilityLink([string]$Source,[string]$Destination) {
    $link=Get-Item -LiteralPath $Source -Force
    if($link.LinkType -ne 'Junction' -or @($link.Target).Count -ne 1 -or
        [IO.Path]::GetFullPath($link.Target[0]).TrimEnd('\') -cne $Destination){throw "Unexpected compatibility link: $Source"}
}
function Get-FreeSpace {
    [pscustomobject]@{observed_utc=[DateTime]::UtcNow.ToString('o');
        c_bytes=[IO.DriveInfo]::new('C:\').AvailableFreeSpace;d_bytes=[IO.DriveInfo]::new('D:\').AvailableFreeSpace}
}

if($FunctionsOnly){return}
Assert-Plain $repo;Assert-Plain $archiveRoot;Assert-Plain $receiptRoot
if($repo -cne 'C:\Users\Theorun\Documents\github\exotic-space-industries-remembrance'){throw 'This archive plan belongs to the verified ESIR checkout only.'}
if($Phase -eq 'Plan'){
    $inputs=@(Get-CurrentInputs)
    $rows=@(foreach($spec in $specs){
        $source=Join-Path $repo ('output/'+$spec.name);$destination=Join-Path $archiveRoot $spec.name
        $run=Assert-LegacyRun $spec
        $tree=Get-Tree $source
        [pscustomobject]@{name=$spec.name;run_id=$spec.id;source=$source;destination=$destination;
            files=$tree.files.Count;bytes=($tree.files | Measure-Object bytes -Sum).Sum;legacy_status=$run.status;
            destination_exists=(Test-Path -LiteralPath $destination);compatibility='C: junction after verified copy; legacy registration released and pinned'}
    })
    [pscustomobject]@{phase='Plan';rows=$rows;current_inputs=$inputs.Count;free_space=Get-FreeSpace;mutated=$false} | ConvertTo-Json -Depth 6
    exit 0
}

[void][IO.Directory]::CreateDirectory($receiptRoot)
$lock=[IO.File]::Open((Join-Path $receiptRoot 'archive.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
try {
    $inputsPath=Join-Path $receiptRoot 'current-inputs.json'
    if(-not (Test-Path -LiteralPath $inputsPath)){Write-Record $inputsPath @(Get-CurrentInputs)}
    $inputs=Read-Record $inputsPath;Assert-Inputs $inputs
    $spacePath=Join-Path $receiptRoot 'free-space-before.json'
    if(-not (Test-Path -LiteralPath $spacePath)){Write-Record $spacePath (Get-FreeSpace)}
    foreach($spec in $specs){
        $source=Join-Path $repo ('output/'+$spec.name);$destination=Join-Path $archiveRoot $spec.name
        $quarantine=$source+'.archive-r1-original'
        if([IO.Path]::GetDirectoryName($quarantine) -cne (Join-Path $repo 'output') -or
            [IO.Path]::GetDirectoryName($destination) -cne $archiveRoot){throw 'Archive containment failed.'}
        $manifestPath=Join-Path $receiptRoot ($spec.name+'.manifest.json')
        $destinationSnapshotPath=Join-Path $receiptRoot ($spec.name+'.destination-identities.json')
        $statePath=Join-Path $receiptRoot ($spec.name+'.state.json')
        $state=if(Test-Path -LiteralPath $statePath){Read-Record $statePath}else{[pscustomobject]@{
            name=$spec.name;source=$source;destination=$destination;quarantine=$quarantine;run_id=$spec.id;phase='new';manifest_sha256=$null;deleted_files=0;deleted_bytes=0}}
        if($state.source -cne $source -or $state.destination -cne $destination -or $state.quarantine -cne $quarantine -or $state.run_id -cne $spec.id){throw 'Archive journal identity mismatch.'}
        if($state.manifest_sha256 -and (Hash-File $manifestPath) -cne $state.manifest_sha256){throw 'Archive manifest changed after binding.'}
        Write-Output "$Phase $($spec.name): $($state.phase)"
        if($Phase -eq 'Copy'){
            if($state.phase -in @('copied','linked','retired','verified')){continue}
            Assert-Plain $source;Assert-Plain $destination;Assert-Plain $quarantine
            if(Test-Path -LiteralPath $quarantine){throw 'Unexpected retained original; investigate before copy.'}
            if($state.phase -eq 'new' -and (Test-Path -LiteralPath $destination)){throw 'Refusing to adopt an existing destination.'}
            $run=Assert-LegacyRun $spec
            $priorPath=Join-Path $receiptRoot ($spec.id+'.registration-before.json')
            if(-not(Test-Path -LiteralPath $priorPath)){Copy-Item -LiteralPath (Join-Path $repo ('.factorio-qc/housekeeping/'+$spec.id+'.json')) -Destination $priorPath}
            if($run.pins -notcontains $pin){[void](Set-EsirArtifactRunState -RepoRoot $repo -RunId $spec.id -Action pin -Reason $pin)}
            if($run.status -eq 'running'){
                [void](Set-EsirArtifactRunState -RepoRoot $repo -RunId $spec.id -Action release -Reason 'Original owner is absent; exclusive file checks passed. User authorized archival on D:. This releases stale ownership only; it does not assert render/native success or alter historical result files.')
            }
            [void](Assert-LegacyRun $spec -Released)
            if(-not (Test-Path -LiteralPath $manifestPath)){
                $tree=Get-Tree $source
                foreach($file in $tree.files){$file | Add-Member -NotePropertyName sha256 -NotePropertyValue (Hash-File (Join-Path $source $file.relative))}
                Assert-Tree $tree $source -Original
                Write-Record $manifestPath $tree
            }
            $manifest=Read-Record $manifestPath
            Assert-Tree $manifest $source -Original
            $required=($manifest.files | Measure-Object bytes -Sum).Sum
            if([IO.DriveInfo]::new('D:\').AvailableFreeSpace -lt ($required+10GB)){throw 'Insufficient D: archive headroom.'}
            $state.manifest_sha256=Hash-File $manifestPath
            $state.phase='copying';Write-Record $statePath $state
            [void][IO.Directory]::CreateDirectory($destination)
            foreach($directory in $manifest.directories){[void][IO.Directory]::CreateDirectory($destination+$directory)}
            $index=0
            foreach($file in $manifest.files){
                $from=Join-Path $source $file.relative;$to=Join-Path $destination $file.relative
                if(-not (Test-Path -LiteralPath $to)){[IO.File]::Copy($from,$to,$false)}
                if((Hash-File $to) -cne $file.sha256){throw "Copied bytes differ: $($file.relative)"}
                if([EsirArtifactFile]::Identity($from,$true) -cne $file.identity){throw "Source changed while copying: $from"}
                $index++;if($index%1000 -eq 0){Write-Output "  verified $index / $($manifest.files.Count) copied files"}
            }
            Assert-Tree $manifest $source -Original
            Assert-Tree $manifest $destination -Hashes
            $state.phase='copied';Write-Record $statePath $state
        } elseif($Phase -eq 'Cutover'){
            if($state.phase -in @('linked','retired','verified')){Assert-CompatibilityLink $source $destination;continue}
            if($state.phase -notin @('copied','cutover-prepared')){throw 'Copy/verification must finish before cutover.'}
            [void](Assert-LegacyRun $spec -Released)
            $manifest=Read-Record $manifestPath
            Assert-Tree $manifest $destination -Hashes;Assert-Inputs $inputs
            if($state.phase -eq 'copied'){
                Assert-Tree $manifest $source -Original -Hashes
                if(Test-Path -LiteralPath $quarantine){throw 'Unexpected retained original.'}
                $state.phase='cutover-prepared';Write-Record $statePath $state
            }
            if(-not(Test-Path -LiteralPath $quarantine)){
                Assert-Plain $source;Assert-Plain $quarantine
                [IO.Directory]::Move($source,$quarantine)
            }
            Assert-Tree $manifest $quarantine -Original
            if(-not(Test-Path -LiteralPath $source)){
                [void](New-Item -ItemType Junction -Path $source -Target $destination)
            }
            Assert-CompatibilityLink $source $destination
            foreach($file in $manifest.files){if((Hash-File (Join-Path $source $file.relative)) -cne $file.sha256){throw 'Historical path readback failed.'}}
            $state.phase='linked';Write-Record $statePath $state
        } elseif($Phase -eq 'Retire'){
            if($state.phase -in @('retired','verified')){continue}
            if($state.phase -notin @('linked','retiring')){throw 'Verified compatibility link required before original retirement.'}
            [void](Assert-LegacyRun $spec -Released)
            Assert-CompatibilityLink $source $destination
            $manifest=Read-Record $manifestPath
            if($state.phase -eq 'linked'){
                $destinationTree=Assert-Tree $manifest $destination -Hashes -ReturnTree
                Write-Record $destinationSnapshotPath $destinationTree
                $state | Add-Member -NotePropertyName destination_snapshot_sha256 -NotePropertyValue (Hash-File $destinationSnapshotPath) -Force
                Assert-Tree $manifest $quarantine -Original
            } else {
                if((Hash-File $destinationSnapshotPath) -cne $state.destination_snapshot_sha256){throw 'Destination snapshot changed.'}
                $destinationTree=Read-Record $destinationSnapshotPath
                Assert-Tree $destinationTree $destination -Original
            }
            Assert-Inputs $inputs
            $destinationIdentities=@{}
            foreach($file in $destinationTree.files){$destinationIdentities[$file.relative]=$file.identity}
            Assert-Plain $quarantine
            $state.phase='retiring';Write-Record $statePath $state
            $deleted=0;$deletedBytes=0L
            foreach($file in $manifest.files){
                $target=[IO.Path]::GetFullPath((Join-Path $quarantine $file.relative))
                if(-not(Test-EsirArtifactWithin $target $quarantine)){throw 'Retirement containment failed.'}
                Assert-Plain $target
                if([IO.File]::Exists([EsirArtifactFile]::ExtendedPath($target))){
                    if([EsirArtifactFile]::Identity($target,$true) -cne $file.identity -or (Hash-File $target) -cne $file.sha256){throw "Original changed before retirement: $target"}
                    if([EsirArtifactFile]::Identity((Join-Path $destination $file.relative),$true) -cne $destinationIdentities[$file.relative]){throw 'Verified destination changed before original retirement.'}
                    # Exact verified files only. Never recursively delete the compatibility link.
                    [IO.File]::Delete([EsirArtifactFile]::ExtendedPath($target))
                }
                $deleted++;$deletedBytes+=$file.bytes
                if($deleted%1000 -eq 0){Write-Output "  retired $deleted / $($manifest.files.Count) originals"}
            }
            foreach($directory in @($manifest.directories | Sort-Object Length -Descending)){
                $target=[IO.Path]::GetFullPath($quarantine+$directory);Assert-Plain $target
                if(-not(Test-EsirArtifactWithin $target $quarantine)){throw 'Directory retirement containment failed.'}
                if([IO.Directory]::Exists([EsirArtifactFile]::ExtendedPath($target))){[IO.Directory]::Delete([EsirArtifactFile]::ExtendedPath($target),$false)}
            }
            $state.deleted_files=$deleted;$state.deleted_bytes=$deletedBytes;$state.phase='retired';Write-Record $statePath $state
        } else {
            if($state.phase -notin @('retired','verified')){throw 'Archive has not finished original retirement.'}
            [void](Assert-LegacyRun $spec -Released)
            Assert-CompatibilityLink $source $destination
            if(Test-Path -LiteralPath $quarantine){throw 'Retained original still exists.'}
            if((Hash-File $destinationSnapshotPath) -cne $state.destination_snapshot_sha256){throw 'Destination snapshot changed.'}
            # Full destination SHA-256 validation precedes retirement. Its exact
            # file identities/timestamps are checked before each unlink and here.
            Assert-Tree (Read-Record $destinationSnapshotPath) $destination -Original
            $state.phase='verified';Write-Record $statePath $state
        }
    }
    Assert-Inputs $inputs
    $report=[pscustomobject]@{schema=1;phase=$Phase;timestamp=[DateTime]::UtcNow.ToString('o');current_inputs_verified=$inputs.Count;
        adapter_sha256=Hash-File $PSCommandPath;
        archive_root=$archiveRoot;free_space=Get-FreeSpace;rows=@($specs | ForEach-Object {Read-Record (Join-Path $receiptRoot ($_.name+'.state.json'))});
        boundary='Historical archive only. Original evidence bytes preserved; no native/render result relabeled. Current managed runs, source mod folders and active render inputs unchanged.'}
    Write-Record (Join-Path $receiptRoot ($Phase.ToLowerInvariant()+'-receipt.json')) $report
    $report | ConvertTo-Json -Depth 6
} finally {$lock.Dispose()}
