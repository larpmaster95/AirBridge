from pathlib import Path
import hashlib
import tempfile
import unittest
from r19 import check_files,FILES,describe,inspect,check_row

def manifest(role):
    target=role=='target'
    return dict(ProductVersion="12.5.8" if target else "13.1",ProductBuildVersion="16H88" if target else "17A844",
                SupportedProductTypes=["iPad4,1" if target else "iPad5,3"],
                BuildIdentities=[dict(ApChipID="0x8960" if target else "0x7001",ApBoardID="0x10" if target else "0x06",
                                     Info={"DeviceClass":"j71ap" if target else "j81ap"})])

class TestPC(unittest.TestCase):
    def test_reference(self):
        self.assertIn("identity is present",describe(manifest("target"),"target"))
    def test_donor(self):
        self.assertIn("No iPad4,1",describe(manifest("donor"),"donor"))
    def test_wrong_chip(self):
        m=manifest("target")
        m["BuildIdentities"][0]["ApChipID"]="0x7001"
        with self.assertRaises(ValueError):describe(m,"target")
    def test_donor_disguised(self):
        with self.assertRaises(ValueError):describe(manifest("donor"),"target")
    def test_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"fake iPad4,1.ipsw"
            path.write_bytes(b'not firmware')
            self.assertIn("Unrecognized",inspect(path))
            self.assertEqual(path.read_bytes(),b'not firmware')
    def test_hashes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for n in FILES:(root/n).write_bytes(b'abc')
            sums=root/"SHA256SUMS.txt"
            sums.write_text("".join(hashlib.sha256(b'abc').hexdigest()+"  "+n+"\n" for n in FILES))
            check_files(root)
            (root/FILES[0]).write_bytes(b'bad')
            with self.assertRaises(ValueError):check_files(root)
            sums.write_text("0"*64+"  ../outside\n")
            with self.assertRaises(ValueError):check_files(root)
    def test_totals(self):
        r=dict(nodes=5,records=3,counts=dict(matched=2,lost=1),lost={"/test":[("/lib","name")]},
               unconfirmed={},tracked={},unique_lost_names=1)
        check_row(r)
        for k,v in [("unique_lost_names",0),("records",4),("lost",{}),("tracked",{"unknown":[]})]:
            with self.assertRaises(ValueError):check_row(dict(r,**{k:v}))
