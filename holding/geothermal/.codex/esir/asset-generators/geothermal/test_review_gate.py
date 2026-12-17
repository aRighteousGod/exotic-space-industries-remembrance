"""Acceptance-rule regressions; these are not visual acceptance of real assets."""
import copy
import tempfile
import unittest
from pathlib import Path

from review_gate import CATEGORIES, component_errors, digest, validate


class ReviewGateTests(unittest.TestCase):
    def component(self, **changes):
        result = dict(id="part", mesh="mesh", role="structural", support="foundation",
                      evidence=["capture"], verdict="pass", joints=[dict(
                          type="rigid", gap_tiles=0, evidence=["capture"])])
        result.update(changes)
        return result

    def test_detached_frame_fails(self):
        self.assertTrue(component_errors(self.component(support=None)))

    def test_inlet_gap_fails(self):
        part = self.component()
        part["joints"][0]["gap_tiles"] = 0.1504
        self.assertTrue(component_errors(part))

    def test_visible_small_gap_still_fails(self):
        part = self.component()
        part["joints"][0].update(gap_tiles=0.001, visible_gap=True)
        self.assertTrue(component_errors(part))

    def test_bolt_and_uv_seam_are_not_defects(self):
        self.assertEqual(component_errors(self.component()), [])

    def test_documented_bearing_clearance(self):
        part = self.component(role="moving")
        part["joints"][0].update(type="clearance", gap_tiles=0.03,
            purpose="rotor running clearance", verdict="pass")
        self.assertEqual(component_errors(part), [])

    def test_occluded_mask_needs_classification(self):
        self.assertEqual(component_errors(self.component(role="ownership-mask",
            purpose="rear ownership trim occluded by housing")), [])
        self.assertTrue(component_errors(self.component(role="ownership-mask")))

    def test_luminous_solid_still_needs_support(self):
        self.assertTrue(component_errors(self.component(role="emissive",support="unverified")))

    def test_empty_joint_list_is_not_assembly_evidence(self):
        self.assertTrue(component_errors(self.component(joints=[])))

    def test_stale_hash_or_missing_view_blocks(self):
        scratch = Path(__file__).resolve().parents[4]/"output/meshy/geothermal/review-tool-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            root = Path(directory)
            assert root.resolve().is_relative_to(scratch.resolve())
            path = root/"capture.png"
            path.write_bytes(b"synthetic evidence identity")
            item = dict(path=path.name, sha256=digest(path))
            record = dict(asset="fixture", revision="r1", reviewer="independent",
                inputs={"source":item}, evidence={"capture":item}, mesh_inventory=["mesh"],
                components=[self.component()], findings=[], categories={category:dict(
                    verdict="pass", required_views=["north"], views={"north":dict(
                        verdict="pass", evidence=["capture"])}) for category in CATEGORIES})
            # The former permissive north-only record must no longer pass.
            self.assertTrue(validate(record, root))
            record["profile"]="survey-station"
            for category in record["categories"].values():
                category.update(verdict="not-applicable",reason="arbitrary exemption")
            self.assertTrue(validate(record, root))
            incomplete = copy.deepcopy(record)
            incomplete["categories"]["animation"]["views"].clear()
            self.assertTrue(validate(incomplete, root))
            path.write_bytes(b"changed bytes")
            self.assertTrue(validate(record, root))


if __name__ == "__main__":
    unittest.main()
