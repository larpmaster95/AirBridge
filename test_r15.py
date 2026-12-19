from contextlib import contextmanager,redirect_stdout
import io
import json
import os
from pathlib import Path
import plistlib
import struct
import tempfile
import unittest
from unittest.mock import patch
import bundle15 as b
from inputs14 import ROLES, SLOTS
from test_r14 import cache_file,synthetic_ipsw,archive_hash
import r15
import ci15

def make_tree(root,role):
    version=root/b.VERSION
    version.parent.mkdir(parents=True)
    version.write_bytes(plistlib.dumps({"ProductVersion":ROLES[role]["version"],
                                       "ProductBuildVersion":ROLES[role]["build"]}))
    (root/b.EXTENSIONS).mkdir(parents=True)
    cache=root/b.CACHE
    cache.parent.mkdir(parents=True)
    return cache_file(cache,role=="target","same" if role=="target" else "gap")

def header(subtype=0):
    return struct.pack("<8I",0xfeedfacf,0x100000c,subtype,6,0,0,0,0)

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.a=self.base/"a"
        self.d=self.base/"d"
        for root,role in ((self.a,"target"),(self.d,"donor")):
            fp=make_tree(root,role)
            m=patch.dict(ROLES[role],paths_sha256=fp)
            m.start()
            self.addCleanup(m.stop)
        self.folder=self.a/b.EXTENSIONS/"AGXMetalA7.bundle"
        self.folder.mkdir()
        self.binary=self.folder/"AGXMetalA7"
    def inspect(self):
        return b.disk_bundle(self.a,"AGXMetalA7")
    def test_r14_included(self):
        self.assertEqual(sum(v["import_records"] for v in b.BASE["clients"].values()),643)
        self.assertEqual(b.BASE["clients"]["AGXMetalA7"]["metal_records"],112)
        self.assertEqual(len(b.PREVIOUS),10)
    def test_empty_bundle(self):
        self.assertEqual(self.inspect()["disk"],"executable_absent")
    def test_placeholder(self):
        self.binary.touch()
        self.assertEqual(self.inspect()["disk"],"empty_placeholder")
    def test_bundle_absent(self):
        self.folder.rmdir()
        self.assertEqual(self.inspect()["disk"],"bundle_absent")
    def test_arm64(self):
        self.binary.write_bytes(header())
        self.assertEqual(self.inspect()["disk"],"arm64_file_candidate")
    def test_arm64e(self):
        self.binary.write_bytes(header(2))
        self.assertEqual(self.inspect()["disk"],"other_mach_o")
    def test_bad_file(self):
        self.binary.write_bytes(b"not an image")
        self.assertEqual(self.inspect()["disk"],"unknown")
    def test_plist_redirect(self):
        (self.folder/"Info.plist").write_bytes(plistlib.dumps({"CFBundleExecutable":"another"},fmt=plistlib.FMT_BINARY))
        (self.folder/"another").write_bytes(header())
        self.assertEqual(self.inspect()["disk"],"arm64_file_candidate")
    def test_bad_plist_path(self):
        (self.folder/"Info.plist").write_bytes(plistlib.dumps({"CFBundleExecutable":"../elsewhere"}))
        self.assertEqual(self.inspect()["disk"],"unknown")
    def test_symlink(self):
        try:
            self.binary.symlink_to(self.d/b.CACHE)
        except OSError:
            self.skipTest("Cannot create local symlinks")
        self.assertEqual(self.inspect()["disk"],"unknown")
    def test_wrong_version(self):
        with self.assertRaises(ValueError): b.verify_volume(self.a,"donor")
    def test_unverified_cache(self):
        (self.a/b.CACHE).write_bytes((self.d/b.CACHE).read_bytes())
        with self.assertRaises(ValueError): b.analyze(self.a,self.d)
    def test_locations(self):
        self.assertEqual(b.classify("arm64_file_candidate",True),"file_and_cache")
        self.assertEqual(b.classify("empty_placeholder",True),"cache_only_observed")
        self.assertEqual(b.classify("unknown",True),"unknown")
        self.assertEqual(b.classify("executable_absent",False),"absent_at_checked_paths")
    def test_metadata_and_render(self):
        with patch.object(b,"METAL","/example/Graphics"),patch.object(b,"PREVIOUS",{"_foo"}):
            data=b.analyze(self.a,self.d)
        row=data["metal_check"]["drivers"]["AGXMetalA7"]
        self.assertEqual(row["matching_12_only_names"][0]["name"],"_foo")
        self.assertEqual(row["status"],"count_changed")
        self.assertIn("incomplete comparison",r15.summary(data))
        self.assertIn("cache_only_observed",r15.summary(data))
    def test_expected_diff(self):
        with patch.object(b,"METAL","/example/Graphics"),self.assertRaises(ValueError):
            b.analyze(self.a,self.d)
    def test_ci(self):
        def download(cmd,check):
            self.assertEqual(cmd[0],"curl")
            dest=Path(cmd[cmd.index("--output")+1])
            role=dest.stem
            p=synthetic_ipsw(dest.parent,role)
            ROLES[role]["ipsw_sha256"]=archive_hash(p)
        @contextmanager
        def mount(volume):
            self.assertTrue(volume.is_file())
            yield self.a if volume.name==SLOTS["target"] else self.d
        cwd=Path.cwd()
        with patch.dict(os.environ,RUNNER_TEMP=str(self.base),GITHUB_STEP_SUMMARY=str(self.base/"summary")),patch.dict(ROLES["target"]),patch.dict(ROLES["donor"]):
            try:
                os.chdir(self.base)
                with patch.object(r15,"mounted",mount),patch.object(b,"METAL","/example/Graphics"),patch.object(b,"PREVIOUS",{"_foo"}),patch("ci15.subprocess.run",side_effect=download),redirect_stdout(io.StringIO()):
                    ci15.main()
                root=self.base/"r15-result"
                self.assertEqual({p.name for p in root.iterdir()},{"j71-bundles.json","summary.md"})
                parsed=json.loads((root/"j71-bundles.json").read_text())
                self.assertFalse(parsed["device_boot_tested"])
                self.assertFalse(list(self.base.glob("**/*.dmg")))
                self.assertFalse(list(self.base.glob("**/*.ipsw")))
            finally:
                os.chdir(cwd)

if __name__=="__main__": unittest.main()
