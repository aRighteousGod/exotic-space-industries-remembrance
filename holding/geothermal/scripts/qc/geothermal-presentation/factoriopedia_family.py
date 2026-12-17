"""Private remaining-family GUI observer; native capture and appearance are separate."""
import json
import re

# Source contract: current canonical prototypes plus the closed shipping
# presentation receipt d170c6cd4a8d4fb4b40c9cc512a18534. Purge is already reviewed.
EXPECTED = {"ei-geothermal-" + name: "assembling-machine" for name in (
    "abyssal-boring-rig", "advanced-boring-rig", "anomalous-separator", "boring-rig",
    "containment-pylon", "cultivation-vessel", "exchanger", "production-wellhead",
    "quench-assembly", "reinjection-wellhead", "relief-stack", "sealed-loop-head",
    "service-skid", "survey-station", "thermal-lance-rig", "vent-collector")}
EXPECTED.update({"ei-geothermal-" + name: "generator" for name in (
    "anomalous-converter", "binary-turbine", "condensing-turbine")})
EXPECTED.update({"ei-geothermal-heat-export-head": "heat-pipe", "ei-geothermal-sterile-barrier": "wall"})
EXPECTED.update({"ei-mantle-bloom-" + name: "simple-entity-with-force" for name in (
    "blight", "brood-loom", "cocoon", "furnace", "node", "root", "siphon")})
EXPECTED.update({"ei-mantle-bloom-" + name: "unit" for name in ("carrier", "scavenger")})
RIGS = {"ei-geothermal-" + name for name in (
    "abyssal-boring-rig", "advanced-boring-rig", "boring-rig", "thermal-lance-rig")}
PROCESSES = {"ei-geothermal-" + name for name in (
    "exchanger", "anomalous-separator", "cultivation-vessel", "survey-station")}
assert len(EXPECTED) == 30


def select_pages(names=None):
    """A retry selects its intended pages explicitly, never from passing output."""
    if names is None:
        return sorted(EXPECTED)
    assert isinstance(names, (list, tuple)) and names, "Page selection must be nonempty"
    assert all(isinstance(name, str) for name in names), "Invalid page name"
    assert len(set(names)) == len(names) and set(names) <= set(EXPECTED), "Unknown or duplicate page"
    return sorted(names)


def required_checks(name):
    checks = {"actual-simulation", "canonical-body", "authored-floor", "native-camera-readable"}
    if name in RIGS:
        checks.add("native-worker-active")
    elif EXPECTED[name] == "generator":
        checks.add("native-generation-under-load")
    elif EXPECTED[name] == "heat-pipe":
        checks.add("native-heat-transfer")
    elif EXPECTED[name] == "unit":
        checks.update(("native-movement", "native-target-survives", "native-attack"))
    elif name == "ei-mantle-bloom-cocoon":
        checks.update("native-encasement-stage-" + str(stage) for stage in range(9, 13))
        checks.add("encased-machine-survives")
    elif name in PROCESSES:
        checks.add("native-process-active")
    return checks


def stage(source, helper):
    """Called after the standard scene/data fixture, before freezing inputs."""
    with (helper / "data-final-fixes.lua").open("a", encoding="utf8") as target:
        target.write("\n" + (source / "data-factoriopedia-family.lua").read_text(encoding="utf8"))
    (helper / "control.lua").write_text(
        (source / "visual-factoriopedia-family.lua").read_text(encoding="utf8"), encoding="utf8")


def verify(log, receipt, run_id, identity, selected_pages=None):
    """Reject missing/wrong/failed simulations despite successful screenshots."""
    assert "ESIR_FAMILY_SIMULATION_ERROR" not in log, "Actual preview error, including after its first success witness"
    witnesses = [json.loads(value) for value in re.findall(
        r"ESIR_FAMILY_TRUE_SIMULATION (\{[^\r\n]+\})", log)]
    images = receipt["images"]
    # The completed native_client receipt retains raw frames separately from its
    # copied-image paths/hashes (verified against the closed shipping purge run).
    captures = receipt["frames"]
    assert receipt["run_id"] == run_id and receipt["input_hash"] == identity
    assert receipt["passed"] is True and receipt["engine_version"] == "2.1.24"
    expected = set(select_pages(selected_pages))
    names = {frame["entity"] for frame in captures}
    assert names == expected, "Actual page selection differs from the explicit canonical contract"
    count = 2 * len(expected)
    assert len(captures) == len(images) == count
    assert len({frame["path"] for frame in captures}) == count
    assert len({image["path"] for image in images}) == count
    # Historical receipts still prove native activity, even when their GUI was
    # obscured. New captures explicitly attest private welcome suppression.
    if "fixture_cheat_mode" in receipt:
        assert receipt["fixture_cheat_mode"] is True
        assert all(frame.get("fixture_cheat_mode") is True for frame in captures)
    for frame in captures:
        assert sum(image["path"].replace("\\", "/").endswith("/" + frame["path"])
                   for image in images) == 1, "Requested image was not retained"
    for name in names:
        rows = [frame for frame in captures if frame["entity"] == name]
        assert len(rows) == 2 and {(row["phase"], row["elapsed"]) for row in rows} == {("early", 60), ("late", 600)}
        assert all(row["tick"] - row["opened_tick"] == row["elapsed"] for row in rows)
        assert rows[0]["opened_tick"] == rows[1]["opened_tick"]
    assert len(witnesses) == len(expected) and {row["entity"] for row in witnesses} == names
    for row in witnesses:
        assert row["run_id"] == run_id and row["input_hash"] == identity
        assert row["engine"] == "2.1.24" and row["simulation"] is True
        assert row["passed"] is True and row["updates"] == 600
        assert row["kind"] == EXPECTED[row["entity"]] and row["rig"] is (row["entity"] in RIGS)
        assert len(row["checks"]) >= 4 and all(check["passed"] for check in row["checks"])
        assert required_checks(row["entity"]) == {
            check["name"] for check in row["checks"]}
        assert len(row["checks"]) == len(required_checks(row["entity"]))
    return witnesses


def retain(log, receipt, run_id, identity, native_output, evidence, selected_pages=None):
    """Retain the original per-preview JSON alongside the matching log records."""
    errors = list(native_output.glob("factoriopedia-family-error-*.json"))
    if errors:
        error_target = evidence / "family-errors"
        error_target.mkdir(exist_ok=False)
        for source in errors:
            (error_target / source.name.removeprefix("factoriopedia-family-error-")).write_bytes(source.read_bytes())
        raise AssertionError("Retained actual preview errors")
    witnesses = verify(log, receipt, run_id, identity, selected_pages)
    source_catalogue = native_output / "factoriopedia-family-catalogue.json"
    catalogue = json.loads(source_catalogue.read_text(encoding="utf8"))
    assert catalogue["run_id"] == run_id and catalogue["input_hash"] == identity
    assert catalogue["engine"] == "2.1.24"
    assert len(catalogue["scenes"]) == 30
    assert {row["name"]: row["kind"] for row in catalogue["scenes"]} == EXPECTED
    assert all(row["init"] and row["init_update_count"] ==
               (120 if row["name"].startswith("ei-mantle-bloom-") else 180) for row in catalogue["scenes"])
    (evidence / source_catalogue.name).write_bytes(source_catalogue.read_bytes())
    target = evidence / "family-witnesses"
    target.mkdir(exist_ok=False)
    for row in witnesses:
        name = row["entity"]
        assert re.fullmatch(r"ei-(geothermal|mantle-bloom)-[a-z0-9-]+", name)
        source = native_output / ("factoriopedia-family-" + name + ".json")
        assert json.loads(source.read_text(encoding="utf8")) == row
        # Preserve exact JSON bytes with short, entity-named evidence paths;
        # repeating the fixture prefix can exceed Windows' path-length limit.
        (target / (name + ".json")).write_bytes(source.read_bytes())
    return witnesses
