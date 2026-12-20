"""Run the component app on an available iPad Simulator and require an actual fresh in-app report."""
import json,subprocess,time,sys
from pathlib import Path
def sim(*a,timeout=150):
    print("simctl",a[0],flush=True)
    read=a[0] in ("list","get_app_container")
    r=subprocess.run(["xcrun","simctl",*a],text=True,stdout=subprocess.PIPE if read else None,check=True,timeout=timeout)
    return r.stdout.strip() if read else ""
devices=json.loads(sim("list","devices","available","-j"))["devices"]
choices=[]
for runtime,models in devices.items():
    if '.iOS-' not in runtime:continue
    for row in models:
        if row["name"].startswith("iPad") and row.get("isAvailable"):
            choices.append((not runtime.endswith("18-5"),"Air 11" not in row["name"],runtime,row["name"],row["udid"]))
if not choices:sys.exit("No iPad Simulator installed")
_,_,runtime,name,udid=min(choices)
print("iPad simulated model",name,runtime,flush=True)
if "--prewarm" in sys.argv:
    if not any(row["udid"]==udid and row.get("state")=="Booted" for models in devices.values() for row in models):
        sim("boot",udid,timeout=180)
    sys.exit(0)
bid="net.airbridge.port18"
app="work/iphonesimulator/Payload/AirBridge.app"
try:
    sim("bootstatus",udid,"-b",timeout=330)
    sim("install",udid,app)
    data=Path(sim("get_app_container",udid,bid,"data"))
    p=data/"Documents"/"AirBridge-results.json"
    for i in range(2):
        if i:sim("terminate",udid,bid)
        if p.is_file():p.unlink()
        # A new, atomically written report is the proof of a successful run.
        # Slow virtual machines can take minutes for a first launch.
        print("Launching AirBridge",i+1,flush=True)
        with subprocess.Popen(["xcrun","simctl","launch",udid,bid]+(["--light"] if i else [])) as proc:
            deadline=time.monotonic()+225
            while not p.is_file() and time.monotonic()<deadline:
                if proc.poll() not in (None,0):break
                time.sleep(.5)
            if proc.poll() is None:
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        time.sleep(3)
        sim("io",udid,"screenshot","out/simulator-light.png" if i else "out/simulator.png")
        if not p.is_file():
            try:
                subprocess.run(["xcrun","simctl","spawn",udid,"log","show","--last","3m",
                                "--style","compact","--predicate",'process == "AirBridge"'],
                               timeout=35,check=False)
            except subprocess.TimeoutExpired:pass
            sys.exit("The app did not produce a result")
        r=json.loads(p.read_bytes())
        print(json.dumps(r,indent=2),flush=True)
        assert r["controls"]=="pass" and r["appearance"] and r["theme"]==("light" if i else "dark")
        assert r["simulator"] and r["ui_ready"] and r["text_pass"] and r["integration"] and r["webcore_names"]==2231 and r["codec_round_trips"]==6
        assert r["metal"]["status"] in {"pass","unavailable"},r["metal"]
        if r["metal"]["status"]=="pass":assert r["metal"]["different"]==0 and r["metal"]["pixels"]==73728
        r.update(model=name,runtime=runtime,launch=i+1)
        Path(f'out/simulator-{i+1}.json').write_text(json.dumps(r,indent=2)+"\n")
finally:
    subprocess.run(["xcrun","simctl","shutdown",udid],check=False,timeout=60)
