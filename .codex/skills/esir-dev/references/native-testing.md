# Native functional testing

Use `scripts/invoke-esir-dev.ps1` and `.codex/esir/test-suites.json`. The development profile pins the executable, adjacent base data and dependency lock to exact **2.1.25**. Historical receipts retain their original versions. Active catalogue versions identify execution targets, not a new acceptance result.

The shared runner targets 2.1.25. Standalone historical runners may still enforce
2.1.24 or earlier; inspect and port their engine guards and receipt consumers
together before reusing them. An old engine junction is not a preserved binary.

Required local graphics/soundtrack companions are selected from the current main
dependency contract before the managed input fingerprint is taken. This admits a
new repository-owned media pack when the locked third-party seed predates it;
missing or explicitly disabled required media still fails staging. Never normalize
an engine-induced mod-selection change into a passing receipt.

## Discovery and selection

```powershell
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task test-list
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task test-plan
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite induction-circuit -PlanOnly
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-quick -Suite induction-circuit
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-targeted -Suite induction-circuit -Strict
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-targeted -Suite mirroring -Case candidate -TestProfile quality-disabled
# From PowerShell, use an array for multiple exact task-owned files:
& ./scripts/invoke-esir-dev.ps1 -Task qc-quick -ChangedPath @('exotic-space-industries-remembrance/lib/alerts.lua','exotic-space-industries-remembrance/lib/alert-catalog.lua') -PlanOnly
```

Listing and planning are read-only. `test-plan` without a ref examines differences against HEAD, including staged, unstaged, deleted, renamed and relevant untracked paths. Both rename paths participate. Plans report cases, profiles, selection reasons, uncovered paths and supplementary evidence requirements.

Optional compatibility profiles may declare `test_dependencies` records with an
exact `name`, `version`, `sha256` and `location: "factorio-user-mods"`. Staging
resolves only those named ZIPs from the local Factorio mods directory, verifies
their hash and imported identity, and enables them in that private run. Installed
mod discovery never adds matrix rows or enables undeclared companions. The native
helper loads after selected dependencies, and reports attest their effective
presence. Keep companion setting overrides in the fixture's private startup pass.

## Routine iteration and acceptance

Use `qc-quick -PlanOnly` with the files owned by the current task, then `qc-quick`
during iteration. Run `qc-targeted` once that scope is stable. Repeat checks when
relevant inputs change, a failure is repaired, or a concern remains unresolved.
Run `qc-full` only on an explicit request or an authorized release gate. Broad
changes may recommend full qualification; routing never launches it automatically.

Both scoped tasks require exactly one of `-ChangedPath`, `-ChangedSince`, or
`-Suite`. They never default to the entire dirty worktree. `-ChangedPath` accepts
exact repository-relative or contained absolute file paths, including tracked
deletions and both rename sides; directories and glob patterns fail. Prefer it
when other tasks have concurrent changes. `-ChangedSince` intentionally includes
committed, staged, unstaged and relevant untracked changes. `-PlanOnly` validates
and reports the selection without registration, staging or engine discovery.

| Level | Selected work | Evidence boundary |
| --- | --- | --- |
| `qc-quick` | Scoped syntax, encoding, locale/link/skill checks, relevant host tests, catalogue candidate preset | Iteration evidence; omitted cases, profiles and acceptance checks remain visible |
| `qc-targeted` | Required selected-suite cases/profiles, relevant final data, shipping assets or fixed Gaia acceptance | Acceptance for the declared scope; explicit subsets retain omitted requirements |
| `qc-full` | Existing broad checks, all seven core families and focused Gaia acceptance | Explicit full gate; unchanged contract |

Every active suite declares its quick preset. The defaults are `default`,
`quality-enabled`, bootstrap `triggers-1-flatten-0`, or conformance `base-only`.
Quick runs accept candidate cases only. Targeted defaults retain ordinary reload,
intended configuration repair, all four bootstrap profiles and both mirroring
Quality profiles. Exact `-Suite`, `-Case` and `-TestProfile` selectors reject
unknown or empty selections before staging. Cases require one explicit suite.
Comma-separated suite/case/profile values work through PowerShell `-File`.

`qc-fast` retains its existing full data dump and final-data consumers; its name
does not make it a lightweight iteration command. Runtime-only targeted changes
do not request that dump. Packaging is selected for packaging/release paths or
through an explicit package command. Bare `qc-test` remains compatible and runs
core; use scoped commands for ordinary development. `-TestTier extended` includes
declared extended cases. Quick runs cannot request extended controls.

Fixture changes select their owner. Subsystem helpers select mapped owners;
`lib/runtime-scheduler.lua` selects scheduler/event-tick coverage. Only the central
dispatcher and shared `ei_lib` select broad core. Runner/supervision/storage changes
select host tests, adverse conformance and representative build-dispatch/induction
lifecycle rows; quick mode takes their candidate presets. Catalogue-only changes
select catalogue/model-link and host checks. Docs, locale and host-test-only changes
do not select unrelated native rows. Unmapped gameplay receives initialization
smoke plus an explicit coverage gap; an already selected candidate with equivalent
profile inputs avoids a duplicate fallback smoke. Explicit smoke selection is
always retained, and different startup settings do not replace default-profile
smoke. Missing/unmigrated coverage is `warning`, or `failed`
under `-Strict`. Initialization never implies behavior acceptance.

Documentation-only scoped execution can pass with static evidence. Empty native
`qc-test` execution still fails. Installed mods never expand curated matrices. The
`factorio-2.1` entry inventories nested and loose components with explicit status,
existing executor references and matrix requirements.

## Core contract

`qc-full` also requires the focused Gaia preview and the non-core
`gaia-resources/candidate` case through its broad preview child. The dedicated
`qc-gaia-resources` command owns the extended eight-seed and six-control preview
matrix. See [Gaia resource QC](gaia-resource-qc.md) for these execution boundaries.

`qc-targeted -Suite gaia-resources` runs the fixed preview and native case once
through the companion. A preview with explicit `-Planet` or `-Seed` defaults to
`-PreviewScope requested` and runs only that request. Bare `qc-preview` retains
Gaia acceptance. Use `-PreviewScope gaia-acceptance` to include the fixed gate with
a custom request; full QC always requires that gate. Preview-only evidence is
labelled separately from native resource acceptance.

The encoding gate preserves explicitly registered historical captures using
`.codex/esir/preserved-encoding.json`. A matching normalized hash and exact finding
counts produce an informational record. Changed or missing evidence fails, and
`-FixEncoding` protects registered captures from rewriting.

| Suite | Required cases | Profiles |
| --- | --- | --- |
| `build-dispatch` | `candidate`, `reload` | `default` |
| `scheduler-event-tick` | `candidate`, `reload` | `default` |
| `research-events` | `candidate`, `reload` | `default` |
| `research-bootstrap` | `candidate`; lab/progress/inventory `reload` in `triggers-1-flatten-0` | all four `triggers-0/1-flatten-0/1` combinations |
| `induction-circuit` | `candidate`, `reload`, `configuration` | `default` |
| `alert-preferences` | `candidate`, `reload` | `default` |
| `mirroring` | `candidate`, `reload` | `quality-enabled`, `quality-disabled` |

The first bootstrap profile digit is the effective `no_triggers` value. The catalogue owns the complete profile/case requirements. `active` means runnable; only a matching fresh passing receipt establishes acceptance. `needs-port` and `historical` entries remain discoverable and cannot pass through native execution.

## Execution and verdict

Fresh candidates use `--test-scenario`; saved-state assertions use `--test-save`. A runner-generated identity and selected phase arrive through `--test-arg` / `script.test_arg`. Runtime arguments cannot configure startup/data stages; profile inputs are staged first.

Candidate-only rows launch one scenario session and create no seed save or
checkpoint. A seed is created only before the first save-backed phase. Plans count
game sessions separately from version/help probes and broader data/preview work.
Receipts include elapsed times; there is no runtime promise or result cache.

First launch may reorder `mod-list.json`, remove absent disabled entries and
create `mod-settings.dat`. The guard compares the exact enabled set and still
asserts explicitly disabled mods at runtime. A newly created settings file is
accepted only when its complete inventory and values match fresh, identity-bound
native default-prototype evidence. Existing settings files remain byte guarded;
changed values, extra/missing settings, stale attestations and changed selections
fail. The normalized before/after inputs are retained in the receipt. This removes
the old seed launch without silently accepting unknown input changes.

A profile that tests changing a startup checkbox across a saved game can return
`configuration_startup_booleans` from its adapter. Before the configuration
launch the runner replaces the private settings file, changing only the named
boolean value bytes. The receipt records their new values and the file hashes
before and after the edit. The configuration phase guards the prepared file
byte for byte. The arrival choices profile uses this to turn off an active ritual.

Every fixture writes its terminal report before calling `script.finish_test(boolean)`. Success requires successful process exit, clean fatal-log classification, unchanged validated inputs and a fresh report matching run, suite, profile, phase, exact engine and selected cases. Reports must be complete, nonempty and entirely passing. Missing, stale, malformed, empty, incomplete or mismatched reports fail. A zero exit from `--test-ticks` alone is insufficient.

The default per-phase limits are 3,600 simulation ticks and 600 wall-clock seconds. Lua deadlines and independent host timeouts both apply. Only owned children may be terminated. Functional tests run sequentially in private managed staging; stdout/stderr, fingerprints, reports and reproduction commands are retained by compact closeout.

Reload checkpoints retain the existing server or graphical producer. Player-dependent checkpoint producers are explicit in receipts. Require fresh successful assertions, save-completion logs, ZIP integrity and a checkpoint hash. Ordinary reload selects its phase through test arguments without changing helper bytes and asserts no configuration repair occurred. Deliberate configuration cases are separate.

An adapter may return `rendered_output` naming its folder below the private write-data `script-output` directory. After a graphical checkpoint, the runner copies that folder to the managed evidence `rendered` directory before scratch cleanup. Review the retained images separately from programmatic GUI assertions; screenshots do not establish physical input or multiplayer behavior. The fatal-log classifier includes native `Exception at tick` messages so an error dialog cannot hold an owned graphical child until the full timeout.

When an ESIR motion review uses the retained gameplay clip or a timed capture sequence, [open it in Open RV](../../esir-asset-pipeline/references/native-motion-review.md#open-the-review-in-open-rv) and report the interval inspected alongside the native test verdict.

The full bootstrap lab row compares the independent candidate state with both the checkpoint and reload state, including exact progress and inventory. Explicit `-Case reload` selection verifies its checkpoint and saved state without that separate candidate comparison. Checkpoint producer receipts distinguish deliberate termination after a verified save from the actual native test process exit.

Required helpers stage automatically through the shared resolver. Never copy into shared `fmqc/mods-live`, patch source junctions, or mutate package-store hardlinks. `qc-full` aggregates native core children after its existing final-data consumers finish; every required incomplete/failed child fails the aggregate. Deliberate hangs belong in runner qualification, not normal `qc-full`.

A common source fingerprint spans the whole selection and the broad/native parts of `qc-full`: gameplay Lua, JSON, locale CFG, explicit sibling source overrides and baseline dependency/settings selection must remain identical between rows. Each managed row also retains its full staged-input validation. A source edit between otherwise passing rows invalidates the aggregate. Compacted qualification reports are read from their hash-verified evidence archive, never from loose leftovers.

## Evidence and models

The [2026-11-03 follow-up acceptance](../../../esir/handoffs/factorio-final-qc-gap-repairs-acceptance-2026-11-03.md)
records a complete strict full result of **ok**, the current core/Gaia matrix,
fresh conformance and warning disposition. The
[2026-11-02 acceptance record](../../../esir/handoffs/factorio-native-testing-acceptance-2026-11-02.md)
preserves the original native qualification and earlier broad-QC findings.
New acceptance still requires matching fresh input fingerprints and reports.

Keep native events, injected dispatcher probes, controlled clock checks, final-data assertions, ordinary persistence, historical migration, rendered checks, multiplayer and performance distinct. Native GUI elements/programmatic edits do not establish mouse interaction or rendered layout. Functional results do not establish UPS improvement. Presentation scenes, combat families, cryo and the 64-row Quality matrix retain their explicit migration status and dedicated workflows.

The shared graphical client has an opt-in `--benchmark-ticks N --warm-marker file`
mode for `--benchmark-graphics` with a retained `--output-perf-stats` CSV. Ordinary
capture behavior is unchanged. Benchmark mode requires fresh matching warm and
terminal markers, at least20 observed seconds between them, bounded host polling,
a live viewport observation and clean engine exit. The terminal marker must not
stop the fixture's ongoing supply/health/state checks. Capture CSVs only after
exit; buffered file visibility is not a timing reference. The purge collector
selects a conservative continuous warmed suffix and retains its exact row range,
outliers and zero-valued counters. CSV rows have no game tick. Report drawing
cost separately from flip/sleep/presentation waiting, and qualify/repeat each
consumer fixture before treating this opt-in mode as performance evidence.

Model verification sections may include `test-suite: <id>` and `test-case: <suite>/<case>`. Link validation rejects unknown IDs; it does not prove scenario coverage. Preserve existing historical assertion counts as provenance instead of making obsolete exports or counts the current contract.

Runner changes require host conformance tests and the full base-only adverse matrix:

```powershell
python -B scripts/qc/native-tests/test_runner.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/qc/native-tests/test_helpers.ps1
powershell -ExecutionPolicy Bypass -File scripts/invoke-esir-dev.ps1 -Task qc-test -Suite runner-conformance -TestTier extended
python -B scripts/qc/native-tests/qualify_suites.py
```

The last command injects one named defect per core family into separate private copies before freezing inputs. Every child must return `failed` for the expected assertion; staging failures, changed inputs and unrelated failures cannot qualify a detector. These failed child receipts are qualification evidence, not failed acceptance of shipping sources. Use `--suite <id>` to qualify a focused detector. Keep all runner and fixture files stable during execution: receipts include their hashes as well as staged gameplay/settings inputs.

## Official sources

- [Exact 2.1.25 LuaBootstrap](https://lua-api.factorio.com/2.1.25/classes/LuaBootstrap.html)
- [Command-line parameters](https://wiki.factorio.com/Command_line_parameters)

Verify both exact-version documentation and executable `--help` before changing capabilities.
