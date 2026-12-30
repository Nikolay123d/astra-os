"""Windows private-pipe test. Temporary DPAPI profile. Never open audio hardware."""
from pathlib import Path
import hashlib,importlib.util,json,os,subprocess,sys,tempfile

HERE=Path(__file__).resolve().parent
OUT=HERE/"out"/"win122"
STAGE="--stage" in sys.argv
ROOT=OUT/"release" if STAGE else HERE
DEPS=ROOT if STAGE else HERE/"out"/"win122"/"release"
results=[]
def check(name,passed):
    results.append(dict(test=name,ok=bool(passed)))
    print(("OK " if passed else "FAILED ")+name,flush=True)
    if not passed:raise AssertionError(name)

CHILD=r'''
import sys,os,runpy,socket
from pathlib import Path
root,libs=sys.argv[1:3]
sys.path[:0]=[root,libs]
if root!=libs:sys.path.append(sys.argv[3])
assert Path(os.environ["LOCALAPPDATA"]).resolve()==Path.cwd()
import listener
def deny(*a,**kw):
    raise AssertionError("No audio, engine or network access in this test.")
socket.create_connection=deny
socket.socket.connect=deny
listener.frames=listener.devices=deny
listener.Listener.listen=lambda unused,stop:stop.wait(5)
import asr114
asr114.Manager.warmup=lambda self:None
runpy.run_path(str(Path(root)/"client.py"),run_name="__main__")
'''

def scenario(tmp,packets):
    # Sequential RPCs. The production dispatcher is multi-threaded, so wait
    # for each answer before sending a dependent operation.
    runner=r'''
import json,sys,subprocess
args=json.loads(sys.stdin.read())
p=subprocess.Popen(args["child"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
try:
    for i,packet in enumerate(args["packets"]):
        packet["i"]=i
        p.stdin.write((json.dumps(packet)+"\n").encode())
        p.stdin.flush()
        line=p.stdout.readline()
        if not line:raise RuntimeError("no response from local IPC")
        assert json.loads(line)["i"]==i
        sys.stdout.buffer.write(line)
    p.stdin.close()
    if p.wait(8):raise RuntimeError("local IPC failed")
finally:
    if p.poll() is None:p.kill();p.wait()
'''
    env=dict(os.environ,LOCALAPPDATA=tmp,APPDATA=tmp,USERPROFILE=tmp,HOME=tmp,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1")
    args=[sys.executable,"-I","-B","-X","utf8","-c"]
    child=[str(DEPS/"runtime"/"python.exe"),*args[1:],CHILD,str(ROOT),str(DEPS)]
    if not STAGE:child.append(str(Path(importlib.util.find_spec("numpy").origin).parents[1]))
    result=subprocess.run([*args,runner],input=json.dumps(dict(child=child,packets=packets)).encode(),
                          stdout=subprocess.PIPE,env=env,cwd=tmp,timeout=30,check=True)
    return [json.loads(r) for r in result.stdout.splitlines()]

def main():
    if not (DEPS/"expert_api.py").exists():raise RuntimeError("Missing staged dependencies. Use --stage after staging.")
    init=dict(op="init")
    accept=dict(op="access118",action="accept",confirmed=True)
    commands=dict(op="commands")
    mic=dict(op="listen",mode="permission",confirmed=True)
    start=dict(op="listen",mode="talk",approved=True)
    change=dict(op="access118",action="set",confirmed=True)
    deny=dict(accepted=False,pc=False,internet=False)
    yes=dict(accepted=True,pc=True,internet=True)
    revoked=dict(accepted=True,pc=False,internet=False)
    with tempfile.TemporaryDirectory(prefix="access118-",dir=OUT) as tmp:
        batch=[init,commands,dict(op="enter"),dict(op="mode"),dict(op="chat"),dict(op="models"),start,
               dict(accept,confirmed=1),dict(change,pc=True),init,accept,commands,start,dict(mic,allow=True)]
        r=scenario(tmp,batch)
        check("blank encrypted profile starts locked",r[0]["access118"]==deny and not r[0]["entered"])
        check("commands, enter, mode, chat, models, microphone and fabricated grants denied",all(i.get("error") for i in r[1:9]) and r[9]["access118"]==deny)
        check("explicit acceptance enables both, commands without API or account",r[10]["access118"]==yes and r[11]["entered"] and r[11]["mode"]=="commands")
        check("voice requires separate choice",r[12].get("error") and not r[11]["wake"].get("consent") and r[13]["wake"]["consent"])
        raw=(Path(tmp)/"AstraOS"/"Profile"/"profile.dpapi").read_bytes()
        check("saved permissions not plaintext",len(raw)>30 and all(x not in raw for x in (b"access118",b"wake",b"internet")))
        r=scenario(tmp,[init,commands,start,dict(op="listen",mode="off"),dict(change,pc=False),dict(op="browser111"),dict(change,internet=False),dict(mic,allow=False),accept])
        check("restart restores PC, internet and separate mic consent",r[0]["access118"]==yes and r[0]["wake"]["consent"])
        check("command mode starts without greeting, no audio device",r[2].get("mode")=="talk" and r[3]["mode"]=="off")
        check("independent revocation blocks PC immediately",r[4]["access118"]==dict(yes,pc=False) and r[5].get("state")=="PERMISSION_REQUIRED")
        check("repeating initial acceptance never re-grants",r[6]["access118"]==revoked and not r[7]["wake"]["consent"] and r[8]["access118"]==revoked)
        r=scenario(tmp,[init,commands,start,dict(op="vision"),dict(change,internet=True),dict(change,pc=True)])
        check("revocation survives restart, chat remains open",r[0]["access118"]==revoked and r[1]["entered"] and r[2].get("error") and r[3].get("error"))
        check("settings can restore grants separately",r[4]["access118"]==dict(revoked,internet=True) and r[5]["access118"]==yes)
    cmd=["node",str(HERE/"test_access118.cjs"),str(ROOT)]
    check("isolated JS onboarding and mic",not subprocess.run(cmd,cwd=ROOT,timeout=15).returncode)
    for name in ("test_mic117.cjs","tests112/wake/test_ui.cjs","tests113/guide.cjs"):
        check(name,not subprocess.run(["node",str(HERE/name),str(ROOT)],cwd=ROOT,timeout=15).returncode)

if __name__=="__main__":
    OUT.mkdir(exist_ok=True,parents=True)
    result=1
    try:
        main()
        result=0
    finally:
        files=["client.py","listener.py","web/guide112.js","web/app.js","web/wake.js","web/shell112.js","web/index.html"]
        report=dict(command="python -B -X utf8 test_access122.py"+(" --stage" if STAGE else ""),exit_code=result,
                    method="Windows Python service through real inherited pipes and isolated DPAPI. Capture thread substituted; isolated JS DOM, no native GUI, hardware, provider or recognition accuracy test.",
                    dependencies="stage" if STAGE else "sources + packaged RC12 libraries",
                    hashes={x:hashlib.sha256((ROOT/x).read_bytes()).hexdigest() for x in files if (ROOT/x).is_file()},
                    tests=results,passed=sum(r["ok"] for r in results))
        (OUT/("access122-stage.json" if STAGE else "access122.json")).write_text(json.dumps(report,indent=2),"utf8")
