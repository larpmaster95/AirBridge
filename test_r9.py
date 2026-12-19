import json
import pathlib
import tempfile
import unittest
from prepare_components import adapt,COMPONENTS,ROOT,generate
from r9_status import summary,analyze
from stagecheck import snapshot,compare,output_path,root_path

class R9Tests(unittest.TestCase):
    def test_observed_matrix(self):
        self.assertEqual(summary()["stack_helper_referenced_at_tested_sizes"],{"12":[],"13":[4096,8192,16384,32768,65536]})
        self.assertEqual(summary()["boot_gate"],"BLOCKED")
    def test_matrix_bad(self):
        data=json.loads((ROOT/"observed-stack-report.json").read_text())
        data["rows"][0]["stack_helper_referenced"]=True
        with self.assertRaises(ValueError): analyze(data)
    def test_adaptation(self):
        with tempfile.TemporaryDirectory() as d:
            generate(d)
            for name,entry in COMPONENTS.items():
                old=(ROOT/name).read_text()
                new=(pathlib.Path(d)/name).read_text()
                self.assertEqual(new,adapt(old,entry))
                self.assertIn("int "+entry+"(void)",new)
    def test_reject_changed_source(self):
        with self.assertRaises(ValueError): adapt("int main(void) {}","component")
    def test_snapshot_and_diff(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"stage";p.mkdir()
            (p/"sub").mkdir()
            f=p/"sub"/"file";f.write_bytes(b"hello")
            a=snapshot(p);b=snapshot(p)
            self.assertTrue(compare(a,b)["snapshot_matches"])
            f.write_bytes(b"world")
            self.assertEqual(compare(a,snapshot(p))["changed"],["sub/file"])
            f.unlink()
            self.assertEqual(compare(a,snapshot(p))["removed"],["sub/file"])
            (p/"new").write_text("new")
            self.assertEqual(compare(a,snapshot(p))["added"],["new"])
    def test_outside_link(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)
            root=p/"stage";root.mkdir()
            outside=p/"outside";outside.write_text("private")
            try: (root/"link").symlink_to(outside)
            except OSError: self.skipTest("Symlink unavailable")
            r=snapshot(root)["entries"]
            self.assertEqual(len(r),1)
            self.assertEqual(r[0]["kind"],"symlink")
            self.assertNotIn("sha256",r[0])
    def test_output_inside_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=root_path(d)
            with self.assertRaises(ValueError): output_path(root,root/"manifest.json")
    def test_duplicate_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);(p/"a").write_text("a")
            r=snapshot(p);r["entries"].append(r["entries"][0])
            with self.assertRaises(ValueError): compare(r,r)
    def test_case_collisions(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);(p/"A").write_text("A");(p/"a").write_text("a")
            if len(list(p.iterdir()))!=2:self.skipTest("Case-insensitive filesystem")
            self.assertTrue(snapshot(p)["portability_flags"])
if __name__=="__main__": unittest.main()
