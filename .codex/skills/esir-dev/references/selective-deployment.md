# Selective local pack deployment

The standalone root `process-v2.ps1` discovers the main gameplay pack and numbered
ESIR graphics/soundtrack folders directly from disk. It compares shipping paths,
lengths and SHA-256 content hashes against the exact installed `<name>_<version>.zip`.
Git status and file timestamps do not determine whether a pack needs deployment.

```powershell
# Read-only comparison, including all packs and change counts.
.\process-v2.ps1 -PlanOnly
.\process-v2.ps1 -PlanOnly -AsJson

# Explicitly deploy only changed or missing packs.
.\process-v2.ps1

# Select another existing Factorio mods directory.
.\process-v2.ps1 -ModsPath 'D:\Factorio\mods'
```

The source defaults to the script's directory, independent of the working directory;
`-RepoRoot` can select another source root for fixtures. The destination defaults to
`%APPDATA%\Factorio\mods` and must already exist. The deployment command requires
Windows PowerShell 5.1 or PowerShell 7 on Windows, with no Git or Python dependency.
The regression harness uses the repository's existing housekeeping tooling.

## Comparison and results

- All shipping files count, including untracked files. Ignore path components named
  `.git`, `.idea`, `.vscode`, `.gitignore` or `__pycache__` on both sides.
- Normalize legacy `<name>/` and versioned `<name>_<version>/` ZIP roots. Compression,
  timestamps, entry order and empty directories do not trigger deployment.
- Report added, removed and modified file counts. A rename counts as one addition
  and one removal. Missing current-version ZIPs are planned for installation.
- Validate every pack before writing any archive. Malformed metadata/ZIPs, unsafe or
  duplicate ZIP paths, reparse points and unpacked installations of the same pack
  are errors. An unknown comparison never becomes an assumed deployment candidate.
- `-PlanOnly` writes nothing. `-AsJson` emits one result with `overall_status`,
  `plan_only`, `repo_root`, `mods_path`, `packs` and `error`; each pack includes its
  identity, version, destination, reason, counts and status. Status is `unchanged`,
  `planned`, `deployed`, `failed` or `not attempted`. Failures return exit code 1;
  success and no-op runs return 0.

## Deployment and ownership

Changed packs are processed in name order. Each archive is written as one unique
`.esir-deploy-<id>.tmp` file beside its destination, verified against the comparison
snapshot, then promoted with a same-volume replacement. Source contents are checked
again before promotion, and destination archive drift causes failure. A named mutex
serializes v2 runs targeting the same directory. External editors and legacy deploy
scripts do not participate in that mutex; avoid changing packs during deployment.

An unchanged archive is neither rebuilt nor replaced. A failed pack leaves its old
archive intact, stops further deployment, and retains earlier successful updates.
The next run compares afresh and selects only what still differs. Versions and
`mod-list.json` are never edited, and older installed ZIPs remain in place. The legacy
root scripts and `invoke-esir-dev.ps1 -Task pack-deploy` retain their existing behavior.

Temporary destination files are exact, invocation-owned external files, not managed
QC-store artifacts; they are removed on success or handled failure. Abrupt process
termination may leave a `.tmp` file, which v2 does not automatically adopt or delete.
No persistent hash cache, deployment baseline, or duplicate package store is created.

## Verification

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/test-process-v2.ps1
```

The harness registers a new isolated scratch/evidence run before creating fixtures.
It tests actual ZIP creation and replacement, no-op preservation, selective deployment,
input validation, concurrent edits, a locked destination and partial-batch recovery.
Successful fixture payloads are removed after their consumers finish; a small summary
is retained and the run is closed. Failed fixtures remain protected for inspection.
These are host-level packaging tests, not Factorio engine or release-QC acceptance.
