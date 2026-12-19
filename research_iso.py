"""Small deterministic ISO 9660 level-1 flat-volume writer/reader.
Only for original diagnostic payloads, never a boot or restore image."""
import re
import struct
BLOCK=2048
VOLUME=b"AIRBRIDGE_R10_RESEARCH"
DATE=bytes((126,12,19,0,0,0,0))
VDATE=b"2026121900000000\x00"
NAMES=re.compile(r"[A-Z0-9_]{1,8}\.[A-Z0-9_]{1,3}\Z")
def both16(n):return struct.pack("<H",n)+struct.pack(">H",n)
def both32(n):return struct.pack("<I",n)+struct.pack(">I",n)
def number(data,offset,width):
    a=int.from_bytes(data[offset:offset+width],"little")
    b=int.from_bytes(data[offset+width:offset+2*width],"big")
    if a!=b:raise ValueError("Mismatched dual-endian field")
    return a
def pad(data):
    return data+b"\0"*((-len(data))%BLOCK)
def sectors(n):return (n+BLOCK-1)//BLOCK
def rec(ident,extent,size,flags):
    total=33+len(ident)+(len(ident)%2==0)
    return bytes((total,0))+both32(extent)+both32(size)+DATE+bytes((flags,0,0))+both16(1)+bytes((len(ident),))+ident+(b"\0" if len(ident)%2==0 else b"")
def make_iso(files):
    if not files or len(files)>24 or any(not NAMES.fullmatch(n) for n in files):
        raise ValueError("Use flat unique ISO 8.3 diagnostic filenames")
    if any(not isinstance(v,bytes) for v in files.values()):raise ValueError("Expected byte payload")
    if sum(map(len,files.values()))>32*1024*1024:raise ValueError("Diagnostic volume exceeds 32 MiB")
    root_extent=20
    root=rec(b"\0",root_extent,BLOCK,2)+rec(b"\1",root_extent,BLOCK,2)
    chunks=[];next_sector=21
    for name,body in sorted(files.items()):
        root+=rec((name+";1").encode("ascii"),next_sector,len(body),0)
        chunks.append(pad(body));next_sector+=sectors(len(body))
    if len(root)>BLOCK:raise ValueError("Root directory too large")
    p=bytearray(BLOCK)
    p[0:7]=b"\x01CD001\x01"
    p[8:40]=b"AIRBRIDGE".ljust(32)
    p[40:72]=VOLUME.ljust(32)
    p[80:88]=both32(next_sector)
    p[120:124]=both16(1);p[124:128]=both16(1)
    p[128:132]=both16(BLOCK);p[132:140]=both32(10)
    p[140:144]=struct.pack("<I",18);p[148:152]=struct.pack(">I",19)
    p[156:190]=rec(b"\0",root_extent,BLOCK,2)
    for start,end,content in ((190,318,b"AIRBRIDGE"),(318,446,b"AIRBRIDGE"),
                              (446,574,b"AIRBRIDGE"),(574,702,b"AIRBRIDGE R10 RESEARCH"),
                              (702,739,b""),(739,776,b""),(776,813,b"")):
        p[start:end]=content.ljust(end-start)
    p[813:830]=VDATE;p[830:847]=VDATE
    p[847:864]=b"0"*16+b"\0";p[864:881]=VDATE
    p[881]=1
    terminator=pad(b"\xffCD001\x01")
    little=pad(b"\x01\x00"+struct.pack("<IH",root_extent,1)+b"\0\0")
    big=pad(b"\x01\x00"+struct.pack(">IH",root_extent,1)+b"\0\0")
    result=b"\0"*(16*BLOCK)+bytes(p)+terminator+little+big+pad(root)+b"".join(chunks)
    if len(result)!=next_sector*BLOCK:raise ValueError("Volume length mismatch")
    return result
def read_iso(data):
    if len(data)<21*BLOCK or len(data)%BLOCK or len(data)>40*1024*1024:raise ValueError("Invalid diagnostic ISO size")
    p=data[16*BLOCK:17*BLOCK]
    if p[:7]!=b"\x01CD001\x01" or p[40:72].rstrip()!=VOLUME:raise ValueError("Not this research volume")
    if data[17*BLOCK:17*BLOCK+7]!=b"\xffCD001\x01":raise ValueError("Unexpected descriptor sequence")
    if number(p,80,4)*BLOCK!=len(data) or number(p,128,2)!=BLOCK:raise ValueError("Volume geometry mismatch")
    if any(data[:16*BLOCK]):raise ValueError("Unexpected boot/system area")
    root=number(p,158,4);size=number(p,166,4)
    if root!=20 or size!=BLOCK:raise ValueError("Unexpected root directory")
    directory=data[root*BLOCK:root*BLOCK+size];pos=0;files={}
    extents=[]
    while pos<len(directory) and directory[pos]:
        length=directory[pos]
        if length<34 or pos+length>len(directory):raise ValueError("Invalid record")
        r=directory[pos:pos+length];pos+=length
        n=r[32];ident=r[33:33+n]
        if len(ident)!=n:raise ValueError("Truncated file identifier")
        if ident in (b"\0",b"\1"):continue
        if r[25]!=0 or r[1]!=0 or r[26]!=0 or r[27]!=0:raise ValueError("Unexpected entry type")
        name=ident.decode("ascii")
        if not name.endswith(";1") or not NAMES.fullmatch(name[:-2]) or name[:-2] in files:raise ValueError("Invalid file name")
        offset=number(r,2,4)*BLOCK;length=number(r,10,4)
        if offset<21*BLOCK or offset+length>len(data):raise ValueError("Extent outside payload")
        end=offset+sectors(length)*BLOCK
        if any(offset<b and a<end for a,b in extents):raise ValueError("Overlapping file extents")
        extents.append((offset,end));files[name[:-2]]=data[offset:offset+length]
    if not files:raise ValueError("Empty directory")
    return files
