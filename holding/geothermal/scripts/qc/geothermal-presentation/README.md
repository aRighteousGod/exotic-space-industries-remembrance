# Geothermal native presentation captures

`render.py` stages a private managed fixture and uses the configured Factorio
graphical client. Use the exact engine selected by `.codex/esir/factorio-development.json`.
Review `--plan` before capture. Run native captures, rendering and packaging
sequentially through managed closeout. Capture success does not approve appearance.

`--asset barrier-matrix` reviews actual shipping Sterile Barrier wall pictures.
Its seven captures cover all 16 cardinal neighbour masks, vanilla/colored-slot
controls, long horizontal/vertical runs, live T → cross → T branch changes,
2×2/3×3 dense blocks and night. It rejects draft/probe combinations. The marker
retains the complete final wall prototype; native entity counts, selected sound
fields and visual join appearance are separate checks. Inspect the images before
accepting a change. New captures stay under `output/geothermal-barrier-review/` on
C:, outside the older archived geothermal source/render tree. The final-data suite
also requires no consumers of the 12 retired barrier junction PNGs, using the
separate `geothermal-retired-wall-unreferenced:` prefix so machinery-retirement
validators keep their original exact body-family scope.

The suite's final-data media scan records every old static body, shadow and glow
filename replaced by an installed machinery-motion catalogue entry. Each must
have no consumers anywhere in resolved prototypes, including hidden workers and
cloned bodies. These witnesses, verified replacement files and retained original
hashes are prerequisites for retiring old sheets; passing does not delete files
or establish visual acceptance. Item icons remain separately owned.

The host helper `.codex/esir/asset-generators/geothermal/motion_retirement.py`
requires the full 51-file inventory and, by default, exactly its51 native absence checks,
with passing boolean verdicts, matching filenames and explicit empty consumer
tables. It also binds the marker to the recorded native launch identity/input
hash. The completion dossier's scoped-QC auditor enables this extra gate with
`--retirement-inventory <inventory.json>` after verifying the native archive.
This checks archived consumer evidence only: current source identity, replacement
art approval, retained original hashes and exact-file removal remain separate.

When only some families are installed because rendering is deferred, callers can
provide `selected_families` explicitly to `validate_native_absence`. The complete
original51-file inventory is still validated. The selected list must be nonempty,
unique and entirely known; its exact three-filenames-per-family native check set
must match, with no missing, duplicate or extra retirement checks. Derive this
list from the intended installed catalogue, never from whichever checks passed.
Record the selected families in the retirement receipt. The default whole-batch
gate remains unchanged, and the helper still never deletes files.

Run its host rejection tests without starting Factorio:

```powershell
python -B .codex/esir/asset-generators/geothermal/test_motion_retirement.py
```

The retained purge review remains separate. `--asset scenes --factoriopedia-family`
opens the other 30 canonical Factoriopedia pages and captures each after 60 and
600 outer-world ticks, with ten ticks to flush between pages. It requires 30
identity-bound native simulation witnesses after 600 updates and 60 unique images.
It cannot be combined with draft art, purge shipping bundles or private probes.
Run it after the intended ground and machinery assets are integrated.

For a bounded retry, repeat `--factoriopedia-page <canonical-name>` for the
intended pages. The host requires exactly that explicit, nonempty selection and
two correctly timed images plus one simulation witness for every selected page.
Omitting the option retains the full30-page contract. Retain earlier usable
captures and bind the combined review to both original run receipts.

The private outer-world player uses cheat mode solely to suppress InformaTron's
delayed first-game welcome window, which otherwise obscures Factoriopedia after
tick1200. No hand crafting occurs in this fixture, and user settings are untouched.
Each new frame and the final receipt attest that mode. This addresses the capture
environment; authored preview scenes and gameplay remain unchanged. Original
receipts without this attestation can still prove native activity, but their
appearance must be checked for occlusion separately.

The private helper preserves each simulation's original init, update, mod selection
and warmup. It records process, generation, heat, worker, unit and encasement-stage
activity as applicable. Preview errors, including errors after an earlier passing
witness, fail the capture. Original scene definitions, raw witnesses and error
records are retained. `LuaSimulation.camera_zoom` is write-only in 2.1.24; actual
framing requires inspecting the captured images. No held-frame fixture establishes
continuous-motion or listening acceptance.

`--asset encasement --encasement-clarity --draft-bundle <ground> --upper-bundle <upper>`
captures ten warmed final-stage day/night views. It reuses the accepted pulse;
only an explicit `--upper-motion-check` adds the 33 pulse samples. `--asset blight`
with its draft bundle captures six terrain/day/night views. `--asset bloom` uses
shipping art for six organ-gallery stills, 110 pulse samples and 302 unit
approach/attack samples, for 418 images total. Native day/night scene evidence and
actual Factoriopedia page evidence have separate scopes.

`--asset bloom --bloom-pulse-only` captures only the 110 organ pulse samples
on two grass surfaces, daylight and actual night. It skips terrain stills and
the unit clips already accepted for alpha. The sampling phase is observational;
it does not promise frame-phase matching with an earlier capture.

Add `--draft-bundle <folder>` for a private five-organ candidate. Its
`bloom-candidate.json` has `schema: 1` and an `organs` object keyed by exactly
`root`, `node`, `siphon`, `brood-loom`, and `furnace`. Each entry contains
`crop_manifest` and `crop_manifest_sha256`. Crops come from the maintained
`pack-render.py` after raw-frame visibility review: full role, 32 frames,
one direction, eight columns, body/shadow and optional glow. Relative crop
paths resolve from the catalogue; relative atlas paths resolve from the crop.

The adapter verifies every hash and PNG before staging, overrides only the
five organ animations in the private helper, and preserves the existing pulse
speed. Evidence retains crop manifests, staged/source hashes and resolved
data-stage witnesses from both native launches. Post-capture hashing catches
changed inputs. Shipping graphics and the unit animations are untouched.
The capture result includes its input identity for the OpenRV workflow;
capture success still requires actual motion review before promotion.

```powershell
python -B scripts/qc/geothermal-presentation/test_bloom_candidate.py
python -B scripts/qc/geothermal-presentation/render.py --engine .factorio-qc/engine-2.1.24/bin/x64/factorio.exe --asset bloom --bloom-pulse-only --draft-bundle <folder> --plan
```

Run the synthetic family-validator checks with:

```powershell
python -B scripts/qc/geothermal-presentation/test_factoriopedia_family.py
```

These tests reject malformed receipts and preserve raw evidence bytes. Their
temporary directories live under ignored `output/` and are removed on completion.

## Private machinery motion review

`--asset machinery-motion --draft-bundle <export-folder>` accepts one complete
export from `integrate-machinery-motion.py`. It rechecks original-precision raw
and packed frames, catalogue dimensions, source/projection/quality bindings and
the exact target set before staging a native run. It copies the shipping
`motion_layers` and `apply_motion` functions verbatim, changing only their local
graphics path root to the private helper. Unselected installed art is preserved.

The fixture runs the selected entity's actual authored scene updates on eight
isolated surfaces: four facings, each at daylight and actual night. The visible
body and hidden worker share the selected direction. Each context captures85
samples at five-tick intervals over420ticks:180running,60stopped,180restarted,
plus the final endpoint. Native crafting or generation witnesses accompany the
images; ambient support animations remain explicitly decorative throughout.
The camera stays at zoom1 on an800x640canvas. These are native presentation
tests, not evidence of ordinary-world drilling, plumbing throughput or full
encyclopedia GUI acceptance. Review the680original captures in OpenRV before
promoting appearance. Capture success alone does not approve motion.

```powershell
python -B scripts/qc/geothermal-presentation/test_machinery_candidate.py
python -B scripts/qc/geothermal-presentation/render.py --engine .factorio-qc/engine-2.1.24/bin/x64/factorio.exe --asset machinery-motion --draft-bundle <export-folder> --plan
```
