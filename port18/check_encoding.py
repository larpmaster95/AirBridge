"""Compare actual byte strings in both directions, independently of the round trip test."""
from ctypes import CDLL,c_int,c_size_t,c_char_p,c_uint,POINTER,byref,create_string_buffer
import errno,json,sys
from pathlib import Path
so=CDLL(str(Path(sys.argv[1]).resolve()))
f=so.ab13_convert
f.argtypes=[c_uint,c_int,c_char_p,c_size_t,c_char_p,c_size_t,POINTER(c_size_t)]
f.restype=c_int
def convert(i,back,value,size=4096):
    out=create_string_buffer(size)
    count=c_size_t(100)
    err=f(i,back,value,len(value),out,size,byref(count))
    if err:
        assert count.value==0
        return err,None
    return 0,out.raw[:count.value]

vectors=[('utf8','こんにちは 🌍 مرحبا Montréal'),('cp1256','العربية؛ أبجد هوز، فارسی ۱۲۳'),
         ('latin1','Déjà vu, mañana, Straße.'),('shift_jis','東京へようこそ。日本語'),
         ('big5','早安，繁體中文。'),('utf_16_le','A🎄B𐌀 مرحبا नमस्ते')]
results={}
for i,(codec,lang) in enumerate(vectors):
    samples=list(lang)+[lang,'','a\x00b','\x00'*64,' '*512,lang*64]+list(map(chr,range(128)))
    counts=dict(byte_pairs=0,short_buffers=0,unrepresentable=0,jis_roman_cases=0)
    for s in samples:
        a=s.encode('utf8')
        if codec=='shift_jis' and s in ('\\','~'):
            # Apple libiconv-59's SHIFT_JIS uses JIS X 0201 Roman for these
            # two bytes. Python defaults to ASCII, so check explicitly.
            mapped={'\\':'¥','~':'‾'}[s].encode('utf8')
            assert convert(i,1,a)==(0,mapped)
            assert convert(i,0,mapped)==(0,a)
            assert convert(i,0,a)==(errno.EILSEQ,None)
            counts['jis_roman_cases']+=1
            continue
        try:b=s.encode(codec)
        except UnicodeEncodeError:
            assert convert(i,0,a)==(errno.EILSEQ,None)
            counts['unrepresentable']+=1
            continue
        assert convert(i,0,a)==(0,b) and convert(i,1,b)==(0,a),(codec,repr(s)[:30])
        counts['byte_pairs']+=1
        if b:
            assert convert(i,0,a,len(b)-1)==(errno.E2BIG,None)
            counts['short_buffers']+=1
    results[codec]=counts

bad=(b'\x81',b'\xc0\x80',b'\xff',b'\xe2\x82',b'\xf0\x90\x80',b'\xed\xa0\x80',
     b'\xed\xbf\xbf',b'\xf4\x90\x80\x80',b'\xf8\x88\x80\x80\x80',b'\xe0\x80\x80',b'\xe2\x82X')
for value in bad:
    for i in range(6):
        assert convert(i,0,value)[0] in (errno.EILSEQ,errno.EINVAL)
    assert convert(0,1,value)[0] in (errno.EILSEQ,errno.EINVAL)
for s in [0,0x7f,0x80,0x7ff,0x800,0xd7ff,0xe000,0xffff,0x10000,0x10ffff]:
    data=chr(s).encode()
    assert convert(0,0,data)==(0,data)
print(json.dumps(dict(codecs=results,invalid_utf8=len(bad)*7,valid_boundaries=10),indent=2))
