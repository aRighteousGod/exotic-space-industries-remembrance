"""Host rejection checks; these synthetic receipts are never native acceptance."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from factoriopedia_family import EXPECTED, RIGS, required_checks, retain, select_pages, verify


def fixture():
    frames = [{"entity": name, "phase": phase, "elapsed": elapsed,
               "tick": 60 + index * 611 + elapsed, "opened_tick": 60 + index * 611,
               "path": "geothermal-visual/body-" + str(index) + "-" + phase + ".png"}
              for index, name in enumerate(sorted(EXPECTED)) for phase, elapsed in (("early", 60), ("late", 600))]
    receipt = {"run_id": "fixture", "input_hash": "frozen", "engine_version": "2.1.24",
               "passed": True, "frames": frames,
               "images": [{"path": "C:\\private\\" + row["path"].replace("/", "\\")}
                          for row in frames]}
    witnesses = [{"entity": name, "kind": EXPECTED[name], "rig": name in RIGS, "run_id": "fixture",
                  "input_hash": "frozen", "engine": "2.1.24", "simulation": True,
                  "passed": True, "updates": 600,
                  "checks": [{"name": check, "passed": True} for check in sorted(required_checks(name))]}
                 for name in sorted(EXPECTED)]
    return receipt, witnesses


def log(witnesses):
    return "\n".join("Native: ESIR_FAMILY_TRUE_SIMULATION " + json.dumps(row) for row in witnesses)


class WitnessValidation(unittest.TestCase):
    def test_explicit_selection_rejects_unknown_empty_duplicate_and_wrong_types(self):
        name = next(iter(EXPECTED))
        self.assertEqual(select_pages([name]), [name])
        self.assertEqual(set(select_pages()), set(EXPECTED))
        for value in ([], name, [name, name], ["ei-geothermal-unrelated"], [None], {name}):
            with self.subTest(value=repr(value)), self.assertRaises(AssertionError):
                select_pages(value)

    def test_selected_pages_keep_exact_images_witnesses_and_activity_contract(self):
        receipt, witnesses = fixture()
        selected = ["ei-geothermal-thermal-lance-rig", "ei-mantle-bloom-carrier"]
        receipt["frames"] = [frame for frame in receipt["frames"] if frame["entity"] in selected]
        paths = {row["path"].replace("/", "\\") for row in receipt["frames"]}
        receipt["images"] = [image for image in receipt["images"] if any(image["path"].endswith(path) for path in paths)]
        witnesses = [row for row in witnesses if row["entity"] in selected]
        self.assertEqual(len(verify(log(witnesses), receipt, "fixture", "frozen", selected)), 2)
        for names in (None, selected[:1], selected + ["ei-mantle-bloom-root"]):
            with self.subTest(names=names), self.assertRaises(AssertionError):
                verify(log(witnesses), receipt, "fixture", "frozen", names)
        with self.assertRaises(AssertionError):
            verify(log(witnesses + [witnesses[0]]), receipt, "fixture", "frozen", selected)
        witnesses[0]["checks"].pop()
        with self.assertRaises(AssertionError):
            verify(log(witnesses), receipt, "fixture", "frozen", selected)

    def test_new_capture_attests_welcome_suppression_at_every_image(self):
        receipt, witnesses = fixture()
        receipt["fixture_cheat_mode"] = True
        for frame in receipt["frames"]:
            frame["fixture_cheat_mode"] = True
        self.assertEqual(len(verify(log(witnesses), receipt, "fixture", "frozen")), 30)
        receipt["frames"][0]["fixture_cheat_mode"] = False
        with self.assertRaises(AssertionError):
            verify(log(witnesses), receipt, "fixture", "frozen")
        del receipt["frames"][0]["fixture_cheat_mode"]
        with self.assertRaises(AssertionError):
            verify(log(witnesses), receipt, "fixture", "frozen")
        receipt["fixture_cheat_mode"] = False
        with self.assertRaises(AssertionError):
            verify(log(witnesses), receipt, "fixture", "frozen")

    def test_complete_synthetic_contract(self):
        receipt, witnesses = fixture()
        self.assertEqual(len(verify(log(witnesses), receipt, "fixture", "frozen")), 30)

    def test_missing_duplicate_or_wrong_witness(self):
        receipt, witnesses = fixture()
        for malformed in (witnesses[:-1], witnesses + [witnesses[0]], witnesses[:-1] + [witnesses[0]]):
            with self.subTest(length=len(malformed)), self.assertRaises(AssertionError):
                verify(log(malformed), receipt, "fixture", "frozen")

    def test_failed_or_wrong_simulation_identity(self):
        for field, value in (("run_id", "other"), ("input_hash", "other"), ("engine", "2.1.23"),
                             ("simulation", False), ("passed", False), ("updates", 599)):
            receipt, witnesses = fixture()
            witnesses[0][field] = value
            with self.subTest(field=field), self.assertRaises(AssertionError):
                verify(log(witnesses), receipt, "fixture", "frozen")

    def test_native_failure_or_missing_required_check(self):
        receipt, witnesses = fixture()
        for change in (lambda checks: checks[0].update(passed=False),
                       lambda checks: checks[0].update(name="unrelated"),
                       lambda checks: checks.pop()):
            changed = copy.deepcopy(witnesses)
            change(changed[0]["checks"])
            with self.assertRaises(AssertionError):
                verify(log(changed), receipt, "fixture", "frozen")

    def test_missing_duplicate_or_substituted_image(self):
        for change in (lambda images: images.pop(), lambda images: images.append(images[0]),
                       lambda images: images[0].update(path=images[1]["path"]),
                       lambda images: images[0].update(path="C:/private/unrelated.png")):
            receipt, witnesses = fixture()
            change(receipt["images"])
            with self.assertRaises(AssertionError):
                verify(log(witnesses), receipt, "fixture", "frozen")

    def test_wrong_phase_time_or_receipt_identity(self):
        for change in (lambda receipt: receipt["frames"][0].update(phase="late"),
                       lambda receipt: receipt["frames"][0].update(elapsed=59),
                       lambda receipt: receipt["frames"][0].update(tick=999),
                       lambda receipt: receipt["frames"][0].update(opened_tick=0),
                       lambda receipt: receipt.update(input_hash="other"),
                       lambda receipt: receipt.update(engine_version="2.1.23"),
                       lambda receipt: receipt.update(passed=False)):
            receipt, witnesses = fixture()
            change(receipt)
            with self.assertRaises(AssertionError):
                verify(log(witnesses), receipt, "fixture", "frozen")
        receipt, witnesses = fixture()
        for frame in receipt["frames"][:2]:
            frame["elapsed"] = 600 if frame["phase"] == "early" else 60
            frame["tick"] = frame["opened_tick"] + frame["elapsed"]
        with self.assertRaises(AssertionError):
            verify(log(witnesses), receipt, "fixture", "frozen")

    def test_later_error_overrides_earlier_pass(self):
        receipt, witnesses = fixture()
        with self.assertRaises(AssertionError):
            verify(log(witnesses) + '\nESIR_FAMILY_SIMULATION_ERROR {"tick":710}', receipt, "fixture", "frozen")

    def test_exact_canonical_names_and_activity_coverage(self):
        receipt, witnesses = fixture()
        old = witnesses[0]["entity"]
        for row in receipt["frames"]:
            if row["entity"] == old:
                row["entity"] = "ei-geothermal-unrelated"
        witnesses[0]["entity"] = "ei-geothermal-unrelated"
        with self.assertRaises(AssertionError):
            verify(log(witnesses), receipt, "fixture", "frozen")
        receipt, witnesses = fixture()
        for witness in witnesses:
            if len(witness["checks"]) > 4:
                changed = copy.deepcopy(witnesses)
                altered = next(row for row in changed if row["entity"] == witness["entity"])
                altered["checks"] = [row for row in altered["checks"] if row["name"] in
                    {"actual-simulation", "canonical-body", "authored-floor", "native-camera-readable"}]
                with self.subTest(entity=witness["entity"]), self.assertRaises(AssertionError):
                    verify(log(changed), receipt, "fixture", "frozen")

    def test_retain_exact_original_witnesses_and_catalogue(self):
        receipt, witnesses = fixture()
        scope = Path(__file__).resolve().parents[3] / "output"
        with tempfile.TemporaryDirectory(prefix="esir-family-contract-", dir=scope) as directory:
            assert Path(directory).resolve().parent == scope
            native, evidence = Path(directory) / "native", Path(directory) / "evidence"
            native.mkdir(); evidence.mkdir()
            catalogue = {"run_id": "fixture", "input_hash": "frozen", "engine": "2.1.24",
                         "scenes": [{"name": name, "kind": kind, "init": "synthetic source",
                                     "init_update_count": 120 if "bloom" in name else 180}
                                    for name, kind in EXPECTED.items()]}
            source = native / "factoriopedia-family-catalogue.json"
            source.write_text(json.dumps(catalogue, separators=(",", ":")), encoding="utf8")
            for witness in witnesses:
                (native / ("factoriopedia-family-" + witness["entity"] + ".json")).write_text(
                    json.dumps(witness, separators=(",", ":")), encoding="utf8")
            self.assertEqual(len(retain(log(witnesses), receipt, "fixture", "frozen", native, evidence)), 30)
            self.assertEqual((evidence / source.name).read_bytes(), source.read_bytes())
            retained = list((evidence / "family-witnesses").glob("*.json"))
            self.assertEqual(len(retained), 30)
            for path in retained:
                self.assertEqual(path.read_bytes(), (native / ("factoriopedia-family-" + path.name)).read_bytes())
            # Each family keeps its actual authored warmup, not either admitted value.
            catalogue["scenes"][0]["init_update_count"] = 120
            source.write_text(json.dumps(catalogue), encoding="utf8")
            rejected = Path(directory) / "rejected"
            rejected.mkdir()
            with self.assertRaises(AssertionError):
                retain(log(witnesses), receipt, "fixture", "frozen", native, rejected)

    def test_raw_error_retained_and_rejected_even_without_log_marker(self):
        receipt, witnesses = fixture()
        scope = Path(__file__).resolve().parents[3] / "output"
        with tempfile.TemporaryDirectory(prefix="esir-family-contract-", dir=scope) as directory:
            assert Path(directory).resolve().parent == scope
            native, evidence = Path(directory) / "native", Path(directory) / "evidence"
            native.mkdir(); evidence.mkdir()
            error = native / "factoriopedia-family-error-ei-mantle-bloom-root.json"
            error.write_text('{"passed":false,"error":"synthetic late error"}', encoding="utf8")
            with self.assertRaises(AssertionError):
                retain(log(witnesses), receipt, "fixture", "frozen", native, evidence)
            self.assertEqual((evidence / "family-errors" / "ei-mantle-bloom-root.json").read_bytes(), error.read_bytes())


if __name__ == "__main__":
    unittest.main()
