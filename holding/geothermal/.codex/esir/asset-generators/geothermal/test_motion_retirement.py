"""Reject incomplete or contradictory native evidence before old sheets can retire."""
import copy
import json
import unittest
from motion_retirement import CHECK_PREFIX,PACK,SUFFIXES,validate_launch_identity,validate_native_absence


class RetirementEvidence(unittest.TestCase):
    def setUp(self):
        self.inventory={"files":[{"family":f"family-{i}",
            "target":f"{PACK}/graphics/entities/geothermal/family-{i}/geothermal-family-{i}{suffix}.png"}
            for i in range(17) for suffix in SUFFIXES]}
        self.checks=[]
        for row in self.inventory["files"]:
            filename="__"+PACK+"__/"+row["target"][len(PACK)+1:]
            self.checks.append({"name":CHECK_PREFIX+filename,"passed":True,
                                "detail":{"filename":filename,"consumers":{}}})

    def test_complete_set_allows_both_empty_table_encodings(self):
        self.checks[0]["detail"]["consumers"]=[]
        self.checks.append({"name":"unrelated-check","passed":True})
        self.assertEqual(validate_native_absence(self.checks,self.inventory)["checks"],51)

    def test_launch_identity_binds_every_native_identity_field(self):
        marker=dict(run_id="a"*32,suite="geothermal-presentation",profile="default",
                    phase="candidate",input_hash="b"*64,engine_version="2.1.24")
        command=["factorio.exe","--test-arg",json.dumps(marker)]
        validate_launch_identity(marker,command)
        for key in marker:
            changed=dict(marker);changed[key]="c"*64 if key=="input_hash" else "other"
            with self.subTest(key=key),self.assertRaisesRegex(AssertionError,"identity differs"):
                validate_launch_identity(changed,command)

    def test_absent_duplicate_or_invalid_launch_identity_fails(self):
        for command in ([],["--test-arg","{}","--test-arg","{}"],
                        ["--test-arg","{}"],["--test-arg","not-json"]):
            with self.subTest(command=command),self.assertRaises((AssertionError,ValueError)):
                validate_launch_identity({},command)

    def test_survey_only_or_missing_or_duplicate_check_fails(self):
        for rows in (self.checks[:3],self.checks[:-1],self.checks+[self.checks[0]],
                     self.checks[:-1]+[self.checks[0]]):
            with self.subTest(count=len(rows)),self.assertRaisesRegex(AssertionError,"coverage"):
                validate_native_absence(rows,self.inventory)

    def test_explicit_installed_families_require_exact_complete_subset(self):
        checked=validate_native_absence(self.checks[:6],self.inventory,["family-0","family-1"])
        self.assertEqual(checked["checks"],6)
        self.assertEqual(checked["families"],["family-0","family-1"])
        for rows in (self.checks[:3],self.checks[:5],self.checks[:6]+[self.checks[0]],self.checks[:9]):
            with self.subTest(count=len(rows)),self.assertRaisesRegex(AssertionError,"coverage"):
                validate_native_absence(rows,self.inventory,["family-0","family-1"])

    def test_explicit_subset_cannot_infer_unknown_empty_or_duplicate_families(self):
        for families in ([],"family-0",["missing"],["family-0","family-0"],[0]):
            with self.subTest(families=families),self.assertRaises(AssertionError):
                validate_native_absence(self.checks[:3],self.inventory,families)

    def test_explicit_subset_keeps_full_inventory_and_consumer_guards(self):
        inventory=copy.deepcopy(self.inventory);inventory["files"].pop()
        with self.assertRaisesRegex(AssertionError,"51-file"):
            validate_native_absence(self.checks[:3],inventory,["family-0"])
        rows=copy.deepcopy(self.checks[:3]);rows[0]["detail"]["consumers"]={"hidden-worker":True}
        with self.assertRaisesRegex(AssertionError,"consumers"):
            validate_native_absence(rows,self.inventory,["family-0"])

    def test_failed_or_truthy_nonboolean_verdict_fails(self):
        for verdict in (False,1,"true",None):
            with self.subTest(verdict=verdict),self.assertRaisesRegex(AssertionError,"did not pass"):
                rows=copy.deepcopy(self.checks);rows[0]["passed"]=verdict
                validate_native_absence(rows,self.inventory)

    def test_hidden_worker_consumer_or_missing_witness_fails(self):
        for value in ({"assembling-machine/hidden-worker":True},["clone"],None,"",False):
            with self.subTest(consumers=value),self.assertRaisesRegex(AssertionError,"consumers|witness"):
                rows=copy.deepcopy(self.checks);rows[0]["detail"]["consumers"]=value
                validate_native_absence(rows,self.inventory)

    def test_mismatched_detail_filename_fails(self):
        rows=copy.deepcopy(self.checks);rows[0]["detail"]["filename"]=rows[1]["detail"]["filename"]
        with self.assertRaisesRegex(AssertionError,"different filename"):
            validate_native_absence(rows,self.inventory)

    def test_incomplete_duplicate_or_outside_inventory_fails(self):
        for kind in ("partial","duplicate","outside","icon"):
            inventory=copy.deepcopy(self.inventory)
            if kind=="partial":inventory["files"].pop()
            elif kind=="duplicate":inventory["files"][-1]=inventory["files"][0]
            elif kind=="outside":inventory["files"][0]["target"]="../outside.png"
            else:inventory["files"][0]["target"]=f"{PACK}/graphics/items/geothermal-family-0.png"
            with self.subTest(kind=kind),self.assertRaises(AssertionError):
                validate_native_absence(self.checks,inventory)


if __name__=="__main__":unittest.main()
