"""Read-only checks on ARM64 image metadata. No binary rewriting or loading."""
import struct
from importaudit import choose_slice, commands, deps, string, parse_imports
from cacheabi import require, uleb

def read_header(data,base,end,standalone):
    flags,cmds=commands(data,base,end)
    kind=struct.unpack_from("<I",data,base+12)[0]
    meta={"file_type":kind,"cache_flag":bool(flags&0x80000000),
          "nlist_out_of_sync":bool(flags&0x04000000),"uuid":None,"install_name":None}
    streams={}
    segments=[]
    for cmd,p,size in cmds:
        if cmd==0x1b:
            require(size>=24,"Truncated UUID")
            meta["uuid"]=data[p+8:p+24].hex()
        elif cmd==0xd:
            require(size>=24,"Truncated install name")
            off=struct.unpack_from("<I",data,p+8)[0]
            require(24<=off<size,"Invalid install name offset")
            meta["install_name"]=string(data,p+off,p+size)
        elif cmd==0x19:
            require(size>=72,"Truncated segment")
            label=data[p+8:p+24].rstrip(b"\0").decode("ascii","replace")
            vm,length,offset,fs=struct.unpack_from("<4Q",data,p+24)
            if standalone and fs:
                require(offset+fs<=end-base,"Segment outside file")
            segments.append((label,length,offset,fs))
        elif cmd==0x22:
            require(size>=48,"Truncated dynamic linking information")
            for idx,label in enumerate(("rebase","bind","weak","lazy","exports")):
                require(label not in streams,"Duplicate dynamic linking information")
                streams[label]=struct.unpack_from("<II",data,p+8+8*idx)
        elif cmd==0x34:
            require(size>=16 and "chains" not in streams,"Invalid chained fixup command")
            streams["chains"]=struct.unpack_from("<II",data,p+8)
    meta["stream_bytes"]={key:size for key,(off,size) in streams.items()}
    if standalone:
        for label,(off,size) in streams.items():
            if not size: continue
            require(size<=64*1024*1024 and off+size<=end-base,"Invalid "+label+" stream")
            require(any(seg=="__LINKEDIT" and pos<=off and off+size<=pos+fs
                        for seg,vm,pos,fs in segments),"Stream outside __LINKEDIT")
    return meta,streams,segments,deps(data,cmds)

def classic_names(stream,segments,libraries,lazy=False,*,allow_boundary=False):
    # Count symbol references only at actual bind operations. No writes.
    p=0
    names=set()
    events=0
    seg=offset=name=ordinal=None
    width=8
    done=False
    steps=0
    while p<len(stream):
        steps+=1
        require(steps<=2000000,"Binding record limit")
        op=stream[p]&240
        val=stream[p]&15
        p+=1
        if op==0:
            require(val==0,"Invalid end opcode")
            if not lazy:
                require(not any(stream[p:]),"Data after end of bind stream")
                done=True
                break
            seg=offset=name=ordinal=None
            width=8
            done=True
            continue
        done=False
        if op==0x10:
            ordinal=val
        elif op==0x20:
            ordinal,p=uleb(stream,p)
        elif op==0x30:
            ordinal=val-16 if val else 0
        elif op==0x40:
            q=stream.find(b"\0",p,min(len(stream),p+8192))
            require(q>p,"Missing bind name")
            name=stream[p:q].decode("utf8","replace")
            p=q+1
        elif op==0x50:
            require(val in (1,2,3),"Unsupported bind type")
            width=8 if val==1 else 4
        elif op==0x60:
            # The SLEB addend value is irrelevant for the name inventory.
            for i in range(10):
                require(p<len(stream),"Short addend")
                p+=1
                if not (stream[p-1]&128): break
            else: raise ValueError("Long addend")
        elif op==0x70:
            require(val<len(segments),"Bad segment index")
            seg=val
            offset,p=uleb(stream,p)
        elif op==0x80:
            require(offset is not None,"No segment for offset")
            advance,p=uleb(stream,p)
            # Apple linkers can encode a backwards step as unsigned
            # two's-complement addition. Bound each actual site below.
            offset=(offset+advance)&0xffffffffffffffff
        elif op in (0x90,0xa0,0xb0,0xc0):
            require(seg is not None and name is not None and ordinal is not None,"Incomplete bind")
            require(ordinal<=len(libraries),"Invalid library index")
            count,skip=1,0
            if op==0xa0:
                skip,p=uleb(stream,p)
            elif op==0xb0:
                skip=val*8
            elif op==0xc0:
                count,p=uleb(stream,p)
                skip,p=uleb(stream,p)
            if count:
                require(offset+(count-1)*(8+skip)+width<=segments[seg][1],"Binding outside segment")
                events+=count
                require(events<=10000000,"Excessive bind count")
                names.add(name)
                offset=(offset+count*(8+skip))&0xffffffffffffffff
        else:
            raise ValueError("Threaded or unknown bind encoding")
    require(done or not stream or (allow_boundary and not lazy and events and op in (0x90,0xa0,0xb0,0xc0)),"Unterminated classic bind stream")
    return names,events

def source_record(cache,path):
    base=cache.offset(cache.images[path],32)
    length=struct.unpack_from("<I",cache.d,base+20)[0]
    cache.offset(cache.images[path],32+length)
    meta,_,_,libraries=read_header(cache.d,base,base+32+length,False)
    raw=cache.imports(path)
    require(raw["status"]=="ok" and raw["imports"],"No reference imports")
    return meta,libraries,raw["imports"]

def inspect_file(data,source=None):
    base,end=choose_slice(data)
    meta,streams,segments,libs=read_header(data,base,end,True)
    result={"header":meta,"dependency_count":len(libs),"observations":[]}
    notes=result["observations"]
    refs=set()
    if source:
        original,original_libs,reference=source
        refs={r["name"] for r in reference}
        result["source_records"]=len(reference)
        result["source_header"]=original
        if original["uuid"] and meta["uuid"]!=original["uuid"]:
            notes.append("source_uuid_differs")
        if original["install_name"] and meta["install_name"]!=original["install_name"]:
            notes.append("install_name_differs")
        if not original["uuid"] and not original["install_name"]:
            notes.append("source_identity_unconfirmed")
        if libs!=original_libs: notes.append("dependency_commands_differ")
    if meta["cache_flag"]: notes.append("cache_flag_present")
    if meta["file_type"] not in (6,8): notes.append("unexpected_file_type")
    try:
        nlist=parse_imports(data)
        names={r["name"] for r in nlist["imports"]}
        result["classic_table"]={"status":nlist["status"],"distinct_names":len(names)}
        if source:
            result["classic_table"]["reference_names_absent"]=len(refs-names)
        else:
            refs=names
    except (ValueError,struct.error):
        notes.append("unreadable_classic_table")
    result["reference_distinct_names"]=len(refs)
    if streams.get("chains",(0,0))[1]:
        result["status"]="chained_format_unassessed"
        return result
    seen=set()
    events=0
    for label in ("bind","lazy"):
        off,size=streams.get(label,(0,0))
        if not size: continue
        try:
            s,count=classic_names(data[base+off:base+off+size],segments,libs,label=="lazy")
        except ValueError as exc:
            if label!="bind" or str(exc)!="Unterminated classic bind stream":
                result.update(status="unknown_bind_encoding",reason=str(exc),stream=label)
                return result
            try:
                s,count=classic_names(data[base+off:base+off+size],segments,libs,allow_boundary=True)
                notes.append("ended_at_exact_load_command_boundary_without_done")
            except ValueError as error:
                result.update(status="unknown_bind_encoding",reason=str(error),stream=label)
                return result
        seen.update(s)
        events+=count
    result.update(bind_operations=events,distinct_bind_names=len(seen),
                  reference_names_seen=len(seen&refs),reference_names_without_bind=len(refs-seen))
    if not refs: result["status"]="unknown_reference"
    elif not events: result["status"]="no_classic_bind_operations"
    elif refs-seen: result["status"]="partial_classic_name_coverage"
    elif "ended_at_exact_load_command_boundary_without_done" in notes:
        result["status"]="names_seen_without_explicit_end"
    else: result["status"]="classic_names_covered"
    return result
