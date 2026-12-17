[CmdletBinding()]
param(
    [string]$RepoRoot,
    [switch]$VerifyCache
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not $RepoRoot) { $RepoRoot = Split-Path -Parent $PSScriptRoot }
. (Join-Path $PSScriptRoot 'factorio-lua-docs-lib.ps1')
$script:checks = 0

function Assert-DocsTest {
    param([bool]$Condition, [string]$Message)
    if (-not $Condition) { throw $Message }
    $script:checks++
}

function Assert-DocsThrows {
    param([scriptblock]$Action, [string]$Pattern)
    $caught = $null
    try { & $Action | Out-Null } catch { $caught = $_.Exception.Message }
    Assert-DocsTest ($null -ne $caught -and $caught -like $Pattern) "Expected failure '$Pattern'; got '$caught'."
}

$baseUrl = 'https://lua-api.factorio.com/2.1.25'
$defineFixture = @'
[
  {"name":"control", "description":"", "subkeys":[
    {"name":"first", "description":"", "subkeys":[
      {"name":"mode", "description":"", "values":[{"name":"hold", "description":"first hold"}]}
    ]},
    {"name":"second", "description":"", "subkeys":[
      {"name":"mode", "description":"", "values":[{"name":"hold", "description":"second hold"}]}
    ]}
  ]}
]
'@ | ConvertFrom-Json

foreach ($stage in @('runtime', 'prototype')) {
    $entries = [System.Collections.Generic.List[object]]::new()
    Add-FactorioLuaDocsDefineEntries -Defines $defineFixture -Stage $stage -Entries $entries -CanonicalBaseUrl $baseUrl
    Assert-DocsTest ($entries.Count -eq 7) "$stage nested define coverage"
    foreach ($branch in @('first', 'second')) {
        $group = @($entries | Where-Object { $_.symbol -eq "control.$branch.mode" })
        $value = @($entries | Where-Object { $_.symbol -eq "control.$branch.mode::hold" })
        Assert-DocsTest ($group.Count -eq 1 -and $group[0].url -eq "$baseUrl/defines.html#defines.control.$branch.mode") "$stage group content anchor"
        Assert-DocsTest ($value.Count -eq 1 -and $value[0].name -eq 'hold' -and $value[0].url -eq "$baseUrl/defines.html#defines.control.$branch.mode.hold") "$stage duplicate leaf identity"
    }
}
foreach ($operator in @('index', 'length', 'call')) {
    $url = Get-FactorioLuaDocsRuntimeUrl -Kind operator -Name $operator -Parent LuaCustomTable -CanonicalBaseUrl $baseUrl
    Assert-DocsTest ($url -eq "$baseUrl/classes/LuaCustomTable.html#${operator}_operator") "$operator anchor"
}

# Deliberately reverse owner/property order; literals must not claim inline names.
$prototypeFixture = @'
{
  "prototypes":[
    {"name":"Zulu", "description":"", "properties":[{"name":"first", "description":"", "type":"Shared"}]},
    {"name":"Alpha", "description":"", "properties":[
      {"name":"d_cycle", "description":"", "type":"CycleA"},
      {"name":"c_outer", "description":"", "type":{"complex_type":"dictionary", "key":"string", "value":"Outer"}},
      {"name":"b_shared", "description":"", "type":{"complex_type":"union", "options":["string", "Shared"]}},
      {"name":"a_literal", "description":"", "type":{"complex_type":"literal", "value":"Shared"}}
    ]}
  ],
  "types":[
    {"name":"Shared", "description":"", "inline":true, "type":{"complex_type":"struct"}, "properties":[{"name":"mode", "description":"", "type":"string"}]},
    {"name":"Outer", "description":"", "inline":true, "type":{"complex_type":"struct"}, "properties":[{"name":"child", "description":"", "type":{"complex_type":"array", "value":"Nested"}}]},
    {"name":"Nested", "description":"", "inline":true, "type":{"complex_type":"tuple", "values":["Deep", "double"]}},
    {"name":"Deep", "description":"", "inline":true, "type":"string"},
    {"name":"CycleA", "description":"", "inline":true, "type":"CycleB"},
    {"name":"CycleB", "description":"", "inline":true, "type":"CycleA"},
    {"name":"AType", "description":"", "inline":false, "type":"Shared", "properties":[]}
  ],
  "defines":[]
}
'@ | ConvertFrom-Json
$entries = @(Get-FactorioLuaDocsPrototypeEntries -PrototypeDoc $prototypeFixture -CanonicalBaseUrl $baseUrl)
foreach ($case in @(
    @{ symbol = 'Shared'; anchor = 'b_shared' },
    @{ symbol = 'Shared::mode'; anchor = 'b_shared' },
    @{ symbol = 'Outer'; anchor = 'c_outer' },
    @{ symbol = 'Outer::child'; anchor = 'c_outer' },
    @{ symbol = 'Nested'; anchor = 'c_outer' },
    @{ symbol = 'Deep'; anchor = 'c_outer' },
    @{ symbol = 'CycleA'; anchor = 'd_cycle' },
    @{ symbol = 'CycleB'; anchor = 'd_cycle' }
)) {
    $entry = @($entries | Where-Object { $_.symbol -eq $case.symbol })
    Assert-DocsTest ($entry.Count -eq 1 -and $entry[0].url -eq "$baseUrl/prototypes/Alpha.html#$($case.anchor)") "Inline owner for $($case.symbol)"
}
$typeOnlyFixture = $prototypeFixture | ConvertTo-Json -Depth 20 | ConvertFrom-Json
$typeOnlyFixture.prototypes = @()
$typeOnlyFixture.types = @($typeOnlyFixture.types | Where-Object { $_.name -in @('Shared', 'AType') })
$typeUrls = Get-FactorioLuaDocsInlineTypeUrls -PrototypeDoc $typeOnlyFixture -CanonicalBaseUrl $baseUrl
Assert-DocsTest ($typeUrls.Shared -eq "$baseUrl/types/AType.html") 'Non-inline type alias owner'
$typeOnlyFixture.types = @($typeOnlyFixture.types | Where-Object { $_.name -eq 'Shared' })
Assert-DocsThrows { Get-FactorioLuaDocsInlineTypeUrls -PrototypeDoc $typeOnlyFixture -CanonicalBaseUrl $baseUrl } '*has no documented non-inline owner*'

# Missing installed docs must fail before any cache write or hosted fallback.
# Mock network access in this script scope; remove it before optional cache checks.
$script:networkCalls = 0
function Invoke-WebRequest { $script:networkCalls++; throw 'Unexpected network call' }
try {
    $absentRoot = Join-Path $RepoRoot ('.factorio-lua-docs-cache/absent-test-' + [guid]::NewGuid().ToString('N'))
    $paths = Get-FactorioLuaDocsPaths -RepoRoot $RepoRoot -Source installed -DocsRoot $absentRoot
    Assert-DocsThrows { Invoke-FactorioLuaDocsRefresh -Paths $paths } '*No hosted fallback was attempted*'
    Assert-DocsTest ($script:networkCalls -eq 0 -and -not (Test-Path -LiteralPath $absentRoot)) 'Missing installed docs stayed read-only and offline'
    $blank = Invoke-FactorioLuaDocsQuery -Paths $paths
    Assert-DocsTest ($blank.overall_status -eq 'failed') 'Blank query rejected'
    Assert-DocsThrows { Get-FactorioLuaDocsPaths -RepoRoot $RepoRoot -Version latest } '*does not match*'
    $doc = [pscustomobject]@{ stage = 'runtime'; application_version = '2.1.25' }
    Assert-FactorioLuaDocsDocument -Document $doc -ExpectedStage runtime -ExpectedVersion 2.1.25 -SourceDescription fixture
    Assert-DocsThrows { Assert-FactorioLuaDocsDocument -Document $doc -ExpectedStage prototype -ExpectedVersion 2.1.25 -SourceDescription fixture } '*does not describe*'
    Assert-DocsThrows { Assert-FactorioLuaDocsDocument -Document $doc -ExpectedStage runtime -ExpectedVersion 2.0.77 -SourceDescription fixture } '*expected 2.0.77*'
    $profileFixture = [pscustomobject]@{ schema_version = 2; source = 'installed'; requested_version = '2.1.25'; resolved_version = '2.1.25' }
    Assert-DocsTest (Test-FactorioLuaDocsIndexProfile -Index $profileFixture -Paths $paths) 'Matching profile accepted'
    $profileFixture.source = 'hosted'
    Assert-DocsTest (-not (Test-FactorioLuaDocsIndexProfile -Index $profileFixture -Paths $paths)) 'Different source rejected'
    $profileFixture.source = 'installed'
    $profileFixture.resolved_version = '2.0.77'
    Assert-DocsTest (-not (Test-FactorioLuaDocsIndexProfile -Index $profileFixture -Paths $paths)) 'Different resolved version rejected'
} finally {
    Remove-Item Function:\Invoke-WebRequest
}

if ($VerifyCache) {
    $profile = Read-FactorioLuaDocsJson -Path (Join-Path $RepoRoot '.codex/esir/factorio-development.json')
    $engine = Join-Path $RepoRoot $profile.engine_path
    $factorioRoot = Split-Path (Split-Path (Split-Path $engine))
    $docsRoot = Join-Path $factorioRoot 'doc-html'
    $paths = Get-FactorioLuaDocsPaths -RepoRoot $RepoRoot -Version $profile.engine_version
    $cacheHashes = @{}
    Get-ChildItem -LiteralPath $paths.cache_base_root -File -Recurse | ForEach-Object {
        $cacheHashes[$_.FullName] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
    }
    $status = Get-FactorioLuaDocsStatus -Paths $paths
    Assert-DocsTest ($status.overall_status -eq 'ok' -and $status.resolved_version -eq $profile.engine_version) 'Current cache profile'
    $index = Get-FactorioLuaDocsIndex -Paths $paths
    $duplicates = @($index.entries | Group-Object stage, kind, symbol | Where-Object Count -gt 1)
    Assert-DocsTest ($duplicates.Count -eq 0) 'Unique stage/kind/symbol records'

    function Get-ExpectedDefineSymbols {
        param($Nodes, [string]$Parent)
        foreach ($node in $Nodes) {
            $name = if ($Parent) { "$Parent.$($node.name)" } else { [string]$node.name }
            "define|$name"
            if ($node.PSObject.Properties.Name -contains 'values') {
                foreach ($value in $node.values) { "define-value|${name}::$($value.name)" }
            }
            if ($node.PSObject.Properties.Name -contains 'subkeys') { Get-ExpectedDefineSymbols -Nodes $node.subkeys -Parent $name }
        }
    }
    foreach ($stage in @('runtime', 'prototype')) {
        $rawPath = Join-Path $paths.cache_root "$stage-api.json"
        $bundledPath = Join-Path $docsRoot "$stage-api.json"
        Assert-DocsTest ((Get-FileHash $rawPath).Hash -eq (Get-FileHash $bundledPath).Hash) "$stage cache matches bundled docs"
        $document = Read-FactorioLuaDocsJson -Path $rawPath
        Assert-FactorioLuaDocsDocument -Document $document -ExpectedStage $stage -ExpectedVersion $profile.engine_version -SourceDescription $rawPath
        $expected = @(Get-ExpectedDefineSymbols -Nodes $document.defines -Parent '' | Sort-Object)
        $actual = @($index.entries | Where-Object { $_.stage -eq $stage -and $_.kind -in @('define', 'define-value') } | ForEach-Object { "$($_.kind)|$($_.symbol)" } | Sort-Object)
        Assert-DocsTest (@(Compare-Object $expected $actual).Count -eq 0) "$stage complete recursive define coverage"
        if ($profile.engine_version -eq '2.1.25') {
            Assert-DocsTest (@($actual | Where-Object { $_.StartsWith('define|') }).Count -eq 149) "$stage 149 define groups"
            Assert-DocsTest (@($actual | Where-Object { $_.StartsWith('define-value|') }).Count -eq 1415) "$stage 1415 define values"
        }
    }

    # Validate actual HTML IDs, excluding the sidebar that repeats define names.
    $htmlIds = @{}
    $linkCount = 0
    $idPattern = [regex]::new('id="([^"]+)"', [System.Text.RegularExpressions.RegexOptions]::Compiled)
    foreach ($entry in $index.entries) {
        $url = [uri]$entry.url
        if ($url.Host -ne 'lua-api.factorio.com') { continue }
        $prefix = "/$($profile.engine_version)/"
        Assert-DocsTest ($url.AbsolutePath.StartsWith($prefix)) "Version-pinned URL: $($entry.symbol)"
        $relative = $url.AbsolutePath.Substring($prefix.Length)
        if (-not $htmlIds.ContainsKey($relative)) {
            $page = Join-Path $docsRoot $relative
            Assert-DocsTest (Test-Path -LiteralPath $page -PathType Leaf) "Documentation page exists: $relative"
            $html = [System.IO.File]::ReadAllText($page)
            $sidebar = $html.IndexOf('id="hide-sidebar-button"', [System.StringComparison]::Ordinal)
            if ($sidebar -ge 0) { $html = $html.Substring(0, $sidebar) }
            $ids = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
            foreach ($match in $idPattern.Matches($html)) { [void]$ids.Add($match.Groups[1].Value) }
            $htmlIds[$relative] = $ids
        }
        if ($url.Fragment) {
            $anchor = [uri]::UnescapeDataString($url.Fragment.Substring(1))
            Assert-DocsTest ($htmlIds[$relative].Contains($anchor)) "Content anchor exists: $($entry.url)"
            if ($entry.kind -in @('define', 'define-value')) {
                Assert-DocsTest ($anchor.StartsWith('defines.')) "Define content anchor: $($entry.symbol)"
            }
        }
        $linkCount++
    }
    foreach ($case in @(
        @{ stage = 'runtime'; kind = 'method'; name = 'LuaBootstrap::finish_test' },
        @{ stage = 'prototype'; kind = 'prototype'; name = 'RecipePrototype' },
        @{ stage = 'runtime'; kind = 'define'; name = 'control_behavior.inserter.hand_read_mode' },
        @{ stage = 'runtime'; kind = 'define-value'; name = 'control_behavior.inserter.hand_read_mode::hold' },
        @{ stage = 'prototype'; kind = 'type'; name = 'PipeConnectionType' },
        @{ stage = 'runtime'; kind = 'operator'; name = 'LuaCustomTable::index' }
    )) {
        $result = Invoke-FactorioLuaDocsQuery -Paths $paths -Stage $case.stage -Kind $case.kind -ExactName $case.name
        Assert-DocsTest ($result.overall_status -eq 'ok' -and $result.matches.Count -eq 1) "Query $($case.name)"
    }
    $afterFiles = @(Get-ChildItem -LiteralPath $paths.cache_base_root -File -Recurse)
    Assert-DocsTest ($afterFiles.Count -eq $cacheHashes.Count) 'No cache files created or removed'
    foreach ($file in $afterFiles) {
        Assert-DocsTest ($cacheHashes[$file.FullName] -eq (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash) "Cache unchanged: $($file.FullName)"
    }
    Write-Host "Verified $linkCount API links across $($htmlIds.Count) pages; current and historical caches unchanged."
}
Write-Host "Factorio Lua docs: $script:checks checks passed."
