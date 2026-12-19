import json
import unittest
from research_iso import make_iso,read_iso,BLOCK
from r10_builder import parse_checksums,inspect_binary,verify,EXPECTED,sha
class ISOTests(unittest.TestCase):
    def test_roundtrip(self):
        files={"FIRST.TXT":b"hello","SECOND.BIN":bytes(range(256))*20}
        self.assertEqual(read_iso(make_iso(files)),files)
        self.assertEqual(make_iso(files),make_iso(dict(reversed(list(files.items())))))
    def test_bad_name(self):
        with self.assertRaises(ValueError):make_iso({"../FILE":b"bad"})
    def test_no_boot_area(self):
        img=make_iso({"FILE.TXT":b"a"})
        self.assertEqual(img[:16*BLOCK],b"\0"*(16*BLOCK))
        self.assertEqual(img[17*BLOCK:17*BLOCK+7],b"\xffCD001\x01")
    def test_corrupt_geometry(self):
        img=bytearray(make_iso({"FILE.TXT":b"a"}));img[16*BLOCK+80]^=1
        with self.assertRaises(ValueError):read_iso(bytes(img))
    def test_corrupt_root(self):
        img=bytearray(make_iso({"FILE.TXT":b"a"}));img[20*BLOCK]=1
        with self.assertRaises(ValueError):read_iso(bytes(img))
    def test_nonzero_system_area(self):
        img=bytearray(make_iso({"FILE.TXT":b"a"}));img[0]=1
        with self.assertRaises(ValueError):read_iso(bytes(img))
    def test_empty_file(self):
        files={"EMPTY.TXT":b"","OTHER.TXT":b"a"}
        self.assertEqual(read_iso(make_iso(files)),files)
class BuildTests(unittest.TestCase):
    def test_checksums(self):
        text="\n".join("0"*64+"  "+n for n in EXPECTED)
        self.assertEqual(set(parse_checksums(text)),set(EXPECTED))
    def test_bad_checksums(self):
        with self.assertRaises(ValueError):parse_checksums("0"*64+"  ../test")
    def test_bad_binary(self):
        with self.assertRaises(ValueError):inspect_binary(b"not Mach-O","13.1.0")
    def test_false_manifest(self):
        doc={"format":"airbridge-research-r10-v1","files":{"README.TXT":{"bytes":3,"sha256":sha(b"old")}}}
        img=make_iso({"README.TXT":b"new","MANIFEST.JSN":json.dumps(doc).encode()})
        with self.assertRaises(ValueError):verify(img)
if __name__=="__main__":unittest.main()
