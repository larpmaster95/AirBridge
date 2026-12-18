import pathlib, struct, tempfile, unittest
import cacheabi as c

TRIE=b'\0\1_foo\0\x08\x02\0\0\0'

class TestTrie(unittest.TestCase):
    def test_export(self): self.assertEqual(c.exports(TRIE),['_foo'])
    def test_cycle(self):
        with self.assertRaises(ValueError): c.exports(b'\0\1x\0\0')
    def test_truncated(self):
        with self.assertRaises(ValueError): c.exports(b'\x80')
    def test_long_uleb(self):
        with self.assertRaises(ValueError): c.uleb(b'\xff'*10,0)
    def test_invalid_child(self):
        with self.assertRaises(ValueError): c.exports(b'\0\1x\0\x7f')

class TestCache(unittest.TestCase):
    def cache(self):
        d=bytearray(4096); base=0x180000000
        d[:16]=b'dyld_v1  arm64'.ljust(16,b'\0')
        struct.pack_into('<4I',d,16,32,1,64,1)
        struct.pack_into('<QQQII',d,32,base,len(d),0,7,5)
        struct.pack_into('<QQQII',d,64,base+0x100,0,0,96,0)
        name=(c.CORE[0]+'\0').encode()
        d[96:96+len(name)]=name
        segment=struct.pack('<II16sQQQQIIII',0x19,72,b'__LINKEDIT',base+0x800,0x800,0x800,0x800,7,1,0,0)
        command=struct.pack('<12I',0x80000022,48,0,0,0,0,0,0,0,0,0x900,len(TRIE))
        struct.pack_into('<8I',d,0x100,0xfeedfacf,0x0100000c,1,6,2,len(segment+command),0,0)
        d[0x120:0x120+len(segment+command)]=segment+command
        d[0x900:0x900+len(TRIE)]=TRIE
        return d
    def test_scan(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'cache'; p.write_bytes(self.cache())
            r=c.scan(p)
            self.assertEqual(r['libraries'][c.CORE[0]]['exports'],['_foo'])
            self.assertEqual(r['libraries'][c.CORE[1]]['status'],'absent')
    def test_invalid_mapping(self):
        d=self.cache(); struct.pack_into('<Q',d,40,5000)
        with self.assertRaises(ValueError): c.Cache(d)
    def test_invalid_linkedit(self):
        d=self.cache(); struct.pack_into('<I',d,0x120+72+40,0x100)
        ca=c.Cache(d)
        with self.assertRaises(ValueError): ca.image(c.CORE[0])
    def test_comparison(self):
        p=c.CORE[0]
        x={'magic':'arm64','image_paths':['a'],'libraries':{p:{'status':'ok','exports':['a','b']}}}
        y={'magic':'arm64','image_paths':['a','b'],'libraries':{p:{'status':'ok','exports':['b','c']}}}
        r=c.compare(x,y)
        self.assertEqual(r['donor_only_images'],['b'])
        self.assertEqual(r['libraries'][p]['donor_only'],['c'])
    def test_errors_kept(self):
        p=c.CORE[0]
        x={'magic':'arm64','image_paths':[],'libraries':{p:{'status':'error'}}}
        y={'magic':'arm64','image_paths':[],'libraries':{p:{'status':'ok','exports':['b']}}}
        self.assertNotIn('donor_only',c.compare(x,y)['libraries'][p])
if __name__=='__main__': unittest.main()
