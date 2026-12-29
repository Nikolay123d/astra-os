"""Run prior audio suites against the actual RC6 stage, never open a microphone."""
from pathlib import Path
import subprocess as sp,json,hashlib
C=Path(__file__).resolve().parent
O=C/"out/win116"
O.mkdir(exist_ok=True,parents=True)
R=C/"out/win116/release"
exe=R/"runtime/python.exe"
src=C/'tests113/pace.py'
assert (C/'listener.py').read_bytes()==(R/'listener.py').read_bytes()
assert (R/'version.txt').read_text('ascii').strip()=='1.1.1-rc6'
code=src.read_text("utf8").replace("out/win113/release","out/win116/release").replace('str(base),str(stage/"speech")','str(stage),str(stage/"speech")')
runs=[[str(exe),'-I','-B','-X','utf8',str(C/'tests112/wake/run.py'),str(R),str(R),str(O/"wake-latest.json")],[str(exe),'-I','-B','-X','utf8','-c',"__file__="+repr(str(src))+"\n"+code,str(O/"pace.json")]]
for cmd in runs:
    p=sp.run(cmd,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=420)
    print(Path(cmd[-1]).name,p.returncode,p.stdout.decode('utf8','replace')[-320:],flush=True)
    assert p.returncode==0
wake=json.loads((O/'wake-latest.json').read_text('utf8'))
assert wake["source"]==hashlib.sha256((C/'listener.py').read_bytes()).hexdigest()
assert len(wake["results"])==45 and wake["controls_checked"] and not wake["microphone"]
pace=json.loads((O/"pace.json").read_text('utf8'))
assert len(pace)==37 and all(case['ok'] for case in pace)

