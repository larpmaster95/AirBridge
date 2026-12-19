import copy
import json
import pathlib
import tempfile
import unittest
from provider_audit import ROOT,validate,render,report
from stack_report import analyze_nm,collect,SIZES,TARGETS
from r8_summary import make_summary
class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/"provider_map.json").read_text())
    def test_counts(self):
        self.assertEqual(report(self.data)["unique_candidates"],28)
        self.assertEqual(sorted(report(self.data)["donor_declaration_provider_counts"].values()),[1,2,5,9,11])
    def test_header(self):
        self.assertEqual(render(self.data),(ROOT/"provider_groups.h").read_text())
    def test_missing(self):
        self.data["rows"].pop()
        with self.assertRaises(ValueError): validate(self.data)
    def test_duplicate(self):
        self.data["rows"][1]=copy.deepcopy(self.data["rows"][0])
        with self.assertRaises(ValueError): validate(self.data)
    def test_provider_change(self):
        self.data["rows"][0]["donor_declared_in"]="/unknown"
        with self.assertRaises(ValueError): validate(self.data)
    def test_control_alias(self):
        p=next(iter(self.data["controls"]))
        self.data["controls"][p]=self.data["rows"][0]["name"]
        with self.assertRaises(ValueError): validate(self.data)
    def test_origin(self):
        self.data["rows"][0]["origins"]=["unknown"]
        with self.assertRaises(ValueError): validate(self.data)
    def test_r7_status(self):
        out=make_summary()
        self.assertEqual(out["candidate_status"],{"previous_local_tests_passed":6,"unresolved":22})
        self.assertEqual(out["boot_gate"],"BLOCKED")
class StackTests(unittest.TestCase):
    def test_detect(self):
        self.assertTrue(analyze_nm(" U _ab_frame_observe\n U ___chkstk_darwin\n")["stack_helper_referenced"])
    def test_absent(self):
        self.assertFalse(analyze_nm(" U _ab_frame_observe\n")["stack_helper_referenced"])
    def test_missing_observer(self):
        with self.assertRaises(ValueError): analyze_nm(" U ___chkstk_darwin")
    def test_matrix(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)
            for target in TARGETS:
                for n in SIZES:
                    (p/f"ios{target}-{n}-imports.txt").write_text(" U _ab_frame_observe\n")
            (p/"compiler.txt").write_text("synthetic test compiler")
            self.assertEqual(len(collect(p)["rows"]),12)
            (p/"ios12-512-imports.txt").unlink()
            with self.assertRaises(FileNotFoundError): collect(p)
if __name__=="__main__": unittest.main()
