import pathlib
import tempfile
import unittest
from preflight import build_report,verify_xpc_log,staged_entry,XPC_LABELS

def transcript(minimum):
    lines=["AirBridge R7 XPC Darwin 18.7.0 iPad4,1",f"COMPILED_MIN_IOS {minimum}"]
    lines += [f"{check} {label} PASS" for label in XPC_LABELS for check in ("TYPE","LABEL","STABLE")]
    lines += ["UNKNOWN null type PASS","UNKNOWN unrecognized token PASS","RESULT PASS tests=35 failures=0"]
    return "\n".join(lines)

class R7Tests(unittest.TestCase):
    def test_counts(self):
        r=build_report()
        self.assertEqual(sum(r["categories"].values()),28)
        self.assertEqual(r["candidate_status"],{"compile_only_investigation":1,"unresolved":21,"r7_partial_candidate_pending_device":1,"r6_local_device_tests_passed":5})
        self.assertEqual(r["framework_graph"]["target_cache_not_listed"],63)
        self.assertEqual(len(r["framework_graph"]["direct_strong_not_listed"]),16)
        self.assertEqual(r["boot_gate"],"BLOCKED")
    def test_completed_both_logs(self):
        r=build_report(ios12_text=transcript(120000),ios13_text=transcript(130100))
        self.assertEqual(r["candidate_status"]["r7_local_device_tests_passed"],1)
        self.assertEqual(r["boot_gate"],"BLOCKED")
    def test_one_log_not_enough(self):
        self.assertIn("r7_partial_candidate_pending_device",build_report(ios13_text=transcript(130100))["candidate_status"])
    def test_forged_summary_rejected(self):
        self.assertFalse(verify_xpc_log("RESULT PASS tests=35 failures=0",130100))
    def test_wrong_minimum_rejected(self):
        self.assertFalse(verify_xpc_log(transcript(120000),130100))
    def test_wrong_target_rejected(self):
        self.assertFalse(verify_xpc_log(transcript(130100).replace("iPad4,1","iPad4,4"),130100))
    def test_missing_assertion_rejected(self):
        self.assertFalse(verify_xpc_log(transcript(130100).replace("TYPE bool PASS","TYPE bool FAIL"),130100))
    def test_duplicate_rejected(self):
        self.assertFalse(verify_xpc_log(transcript(130100)+"\nTYPE bool PASS",130100))
    def test_failure_rejected(self):
        self.assertFalse(verify_xpc_log(transcript(130100)+"\nOTHER FAIL",130100))
    def test_staging(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/"sbin").mkdir()
            (root/"sbin/launchd").write_text("not a Mach-O")
            (root/"usr").mkdir()
            (root/"usr/lib").symlink_to("/usr/lib",target_is_directory=True)
            result=staged_entry(root,"/sbin/launchd")
            self.assertEqual(result["state"],"separate_file")
            self.assertIn("inspection_error",result)
            self.assertEqual(staged_entry(root,"/usr/lib")["state"],"outside_staging_root")
            self.assertEqual(staged_entry(root,"/missing")["state"],"not_separately_found")
            self.assertEqual(build_report(root)["boot_gate"],"BLOCKED")
    def test_staging_alias_root(self):
        # Reproduce macOS /var -> /private/var on any POSIX host.
        with tempfile.TemporaryDirectory() as d:
            parent=pathlib.Path(d)
            real=parent/"canonical"
            real.mkdir()
            (real/"sbin").mkdir()
            (real/"sbin/launchd").write_text("not a Mach-O")
            alias=parent/"alias"
            alias.symlink_to(real,target_is_directory=True)
            self.assertEqual(staged_entry(alias,"/sbin/launchd")["state"],"separate_file")
            # A path with a matching prefix but outside the root stays blocked.
            other=parent/"canonical-outside"
            other.mkdir()
            (other/"example").write_text("outside")
            (real/"escape").symlink_to(other,target_is_directory=True)
            self.assertEqual(staged_entry(alias,"/escape/example")["state"],"outside_staging_root")
            self.assertEqual(staged_entry(alias,"/missing")["state"],"not_separately_found")

    def test_root_rejected(self):
        with self.assertRaises(ValueError): build_report("/")
class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.text="\n".join(f"{name}\t{name}" for name in XPC_LABELS)
    def test_complete(self):
        from generate_reference import generate
        self.assertIn('#define AB_LABEL_string "string"',generate(self.text))
    def test_missing(self):
        from generate_reference import generate
        with self.assertRaises(ValueError): generate(self.text.replace("null\tnull",""))
    def test_duplicate(self):
        from generate_reference import generate
        with self.assertRaises(ValueError): generate(self.text+"\nnull\tnull")
    def test_bad_label(self):
        from generate_reference import generate
        with self.assertRaises(ValueError): generate(self.text.replace("string\tstring","string\tother"))
    def test_host_label_retained(self):
        from generate_reference import generate
        self.assertIn('#define AB_LABEL_bool "boolean"',generate(self.text.replace("bool\tbool","bool\tboolean")))

if __name__=="__main__":
    unittest.main()
