# Geothermal multiplayer acceptance

The dedicated driver uses the common managed native-test staging and closeout
helpers with the pinned Factorio 2.1.24 executable. Run its read-only plan first.

```powershell
python -B scripts/qc/geothermal/multiplayer.py --plan
python -B scripts/qc/geothermal/multiplayer.py
```

The installed Steam build supplies the account identity to both processes.
Run `9b30f6dc059b424ab5795239a6016c4d` reached its first-client checkpoint, then
the server refused the second connection with `UserWithThatNameAlreadyInGame`.
The verified portable build supports independent local player names.

```powershell
python -B scripts/qc/geothermal/multiplayer.py --engine output/geothermal-multiplayer-engine-2.1.24/Factorio_2.1.24/bin/x64/factorio.exe
```

`acquire-standalone.py` downloads the licensed portable package with existing
environment credentials, verifies its base/executable version and records hashes.
It requires a registered protected artifact directory and excludes authenticated
URLs from diagnostics. Current acquisition belongs to
`31540a22b0b74e31af6dce200ee9dd7d`. Its source is the official download endpoint.
[Factorio download API](https://wiki.factorio.com/Download_API)

The user approved archiving this historical installation on D: on November 16.
The archive adapter preserves the C: path above as a compatibility junction after
verification; its receipt is in `output/geothermal-completion-r1/storage-archive-r1`.
Reuse the retained executable as an input, with fresh managed write-data elsewhere.
The acquisition script refuses extraction over a junction or a released run.
The ordinary development profile still selects the separate Steam installation.

Keep managed engine runs sequential through closeout because staging and
retention share the registry lock. Asset rendering has independent staging.

It starts a private loopback server and two hidden graphical clients with separate
write-data directories and fixture usernames. Every process belongs to the driver.
The server is paused while empty. Each phase has a bounded host deadline, and a
failed assertion, native exception, desynchronization or unexpected exit fails the run.

The first client opens the field dashboard before the second joins. Both then
open a rig console. Programmatic GUI actions exercise a stale authorization and
independent viewer closure. A native force merge transfers surveyed knowledge.
The clients share named groups and retain independent overlay preferences. After
force merge, both dashboards stay open for 600 measured dispatcher ticks. Both
must receive a completed shared summary; closing the first retains the second
lease, and closing the second retires summary interest. Timing logs remain
separate from the deterministic peer reports.
Native drilling runs alongside the full 30-second contact period for a captive
machine. The server saves its in-flight drill, cocoon and rescue deadline. After
restarting the server and reconnecting both clients, the fixture rescues that
machine and resumes the original drilling operation exactly once.
A partially completed two-well shutdown snapshot also survives the checkpoint.
One normal bounded queue tick stops its first target before saving. The fixture
then restarts that target as a replay witness without changing the running-intent
revision. After both clients rejoin, only the remaining target may stop: the first
must stay enabled and cumulative completion/applied counts must remain exactly two.
Group membership and the one remaining queued target must survive the checkpoint.

Every phase emits a server report and reports to each connected player. The host
requires exact equality, current run/source identities, all passing assertions,
the pinned engine/base, an intact native save, and consistent staged inputs.
The source fingerprint and logs are retained through managed closeout.

The fixture supplies authored geology, researched technologies, starting materials,
pump-buffer energy and a return-fluid sink to isolate synchronization and custody.
GUI actions call the production handlers on actual native GUI elements. Mouse
interaction, rendered readability and sustained colony balance have separate gates.

The production implementation remains event-dispatched through `control.lua`.
The private helper invokes a fixture-only remote interface appended to the staged
main mod. These fixture entry points are absent from shipping source.
