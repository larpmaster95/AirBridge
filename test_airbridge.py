import pathlib, tempfile, unittest, struct, zipfile, plistlib
import airbridge as a

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
    def write(self, name, data):
        p = self.root/name; p.write_bytes(data); return p
    def ipsw(self, name, version, components):
        p = self.root/name
        m = {'ProductVersion':version,'ProductBuildVersion':'synthetic','SupportedProductTypes':['iPad4,1'],
             'BuildIdentities':[{'Info':{'DeviceClass':'j71ap'},'Manifest':{k:{'Info':{'Path':v}} for k,v in components.items()}}]}
        with zipfile.ZipFile(p,'w') as f: f.writestr('BuildManifest.plist',plistlib.dumps(m))
        return p
    def cache(self, name, paths):
        offset = 32; strings = b''; records = b''; begin = offset+32*len(paths)
        for p in paths:
            records += struct.pack('<QQQII',0,0,0,begin+len(strings),0)
            strings += p.encode()+b'\0'
        return self.write(name,b'dyld_v1  arm64'.ljust(16,b'\0')+struct.pack('<IIII',0,0,offset,len(paths))+records+strings)
    def mach(self, subtype=0):
        dep=b'/usr/lib/libSystem.B.dylib\0'; dep=dep.ljust((len(dep)+7)//8*8,b'\0')
        cmds=struct.pack('<6I',0xc,24+len(dep),24,0,0,0)+dep+struct.pack('<6I',0x32,24,2,0x0d0000,0x0d0100,0)
        return struct.pack('<8I',0xfeedfacf,a.ARM64,subtype,2,2,len(cmds),0,0)+cmds
    def test_ipsw(self):
        p=self.ipsw('x.ipsw','12.5.7',{'KernelCache':'kernel'})
        self.assertEqual(a.read_manifest(p)['version'],'12.5.7')
    def test_compare(self):
        x=self.ipsw('a.zip','12.5.7',{'KernelCache':'a','A':'a'})
        y=self.ipsw('b.zip','13.0',{'KernelCache':'b','B':'b'})
        z=a.compare_manifests(x,y)
        self.assertEqual(z['shared_component_names'],['KernelCache']); self.assertEqual(z['donor_only_component_names'],['B'])
    def test_macho(self):
        r=a.inspect_macho(self.write('mach',self.mach()))[0]
        self.assertEqual(r['minimum_os'],'13.0.0'); self.assertFalse(r['arm64e']); self.assertIn('/usr/lib/libSystem.B.dylib',r['dependencies'])
    def test_fat(self):
        m=self.mach(2); p=self.write('fat',struct.pack('>7I',0xcafebabe,1,a.ARM64,2,28,len(m),0)+m)
        self.assertTrue(a.inspect_macho(p)[0]['arm64e'])
    def test_cache(self):
        p=self.cache('x',['/usr/lib/a','/usr/lib/b'])
        self.assertEqual(a.inspect_cache(p)['images'],['/usr/lib/a','/usr/lib/b'])
    def test_compare_cache(self):
        x=self.cache('x',['/a','/b']); y=self.cache('y',['/b','/c'])
        self.assertEqual(a.compare_caches(x,y)['donor_only_paths'],['/c'])
    def test_bad_mach(self):
        with self.assertRaises(ValueError): a.inspect_macho(self.write('bad',self.mach()[:-1]))
    def test_bad_cache(self):
        p=self.cache('x',['/a']); p.write_bytes(p.read_bytes()[:-1])
        with self.assertRaises(ValueError): a.inspect_cache(p)
    def test_bad_fat(self):
        with self.assertRaises(ValueError): a.inspect_macho(self.write('fat',struct.pack('>II',0xcafebabe,300)))

if __name__=='__main__': unittest.main()
