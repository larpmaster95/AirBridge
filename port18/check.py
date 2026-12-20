from pathlib import Path
import csv, json, random, subprocess, sys
def check(exe,web):
    cases={}
    for name,codes in csv.reader((web/'HTMLEntityNames.in').read_text().splitlines()):
        scalars=[int(s[2:],16) for s in codes.split()]
        cases[name]=(len(scalars),scalars[0],scalars[1] if len(scalars)>1 else 0)
    expected=len(cases)
    assert expected==2231
    rng=random.Random(18)
    for name in list(cases):
        for s in [name+"X",name[:-1],name.upper(),name.replace(";",":"),name[:rng.randint(1,len(name))]+"0;"]:
            if s and s not in cases:cases[s]=(0,0,0)
    lines=subprocess.check_output([str(exe.resolve()),"--dump"],input="\n".join(cases)+"\n",text=True).splitlines()
    assert lines[0]=="WebCore 2231/2231  iconv 6/6",lines[0]
    assert len(lines)==len(cases)+1
    for line,(name,want) in zip(lines[1:],cases.items()):
        value,*rest=line.split()
        if value!=name or tuple(map(int,rest))!=want:raise ValueError("Mismatch in "+name)
    result=dict(exact_known_entries=expected,invalid_inputs=len(cases)-expected,codec_round_trips=6,source="iOS 13.1")
    return result
if __name__=="__main__":
    print(json.dumps(check(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
