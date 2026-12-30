"""No hardware. In-memory profile, capture substitute and deterministic decoder."""
from pathlib import Path
from types import SimpleNamespace
import hashlib,json,threading,sys,subprocess,time

C=Path(__file__).resolve().parent
O=C/"out/win121"
R=O/"release" if "--stage" in sys.argv else C
sys.path.insert(0,str(R))
import listener as l
assert Path(l.__file__).resolve().parent==R
rows=[]
def expect(test,ok,**kw):
    rows.append(dict(test=test,ok=bool(ok),**kw))
    print(rows[-1],flush=True)
def forbid(*args):
    raise AssertionError("No audio hardware allowed")
l.frames=forbid
l.devices=lambda:[dict(id="default",label="Default")]
class Profile:
    def __init__(self):
        self.lock=threading.RLock()
        self.settings={}
        self.saved={}
        self.fail=False
    def save(self):
        if self.fail:raise OSError()
        self.saved=json.loads(json.dumps(self.settings))
def fixture(profile):
    obj=l.Listener()
    obj._capture=lambda stop:stop.wait(3)
    return obj,lambda mode,**a:obj.request(dict(mode=mode,**a),profile)
def finish(obj):
    obj.control("off")
    if obj.process:obj.process.join(1)

def test():
    c=Profile()
    d,req=fixture(c)
    expect("fresh profile",req("talk").get("error") and not d.process)
    expect("no auto",req("patrol",auto=True).get("error") and not d.process)
    expect("no implicit save",req("permission",allow=True).get("error") and not c.saved)
    expect("device selection only",not req("configure",device="default")["wake"]["consent"])
    expect("no approval after configure",req("talk").get("error") and not d.process)
    c.fail=True
    expect("approval write failed",req("permission",allow=True,confirmed=True).get("error") and not c.settings["wake"]["consent"])
    c.fail=False
    expect("explicit approval",req("permission",allow=True,confirmed=True,seq=10)["wake"]["consent"] and not d.process)
    expect("no startup until requested",req("patrol",auto=True).get("error") and not d.process)
    expect("start",req("talk",approved=True)["mode"]=="talk")
    finish(d)
    expect("stop keeps choice",c.saved["wake"]["consent"])
    c.settings=json.loads(json.dumps(c.saved))
    d,req=fixture(c)
    expect("restart manual",l.consented(c.settings["wake"]) and req("talk",approved=True)["mode"]=="talk")
    for i,word in enumerate(("да","нет","так","ні")):
        d._hear(word,i+2)
        expect("short "+word,req("poll")["phrase"]==word)
    req("poll",speaking=True,echo=["stop"])
    for word in ("астра стоп","так","нет","открой браузер"):d._hear(word,11)
    expect("ignore spoken echo",not req("poll",speaking=True)["phrase"])
    req("poll",speaking=False)
    expect("tail muted",.1<d.until-time.monotonic()<=.25)
    for word in ("э","ммм","мы","такш","ма"):d._hear(word,13)
    expect("reject filler",not req("poll")["phrase"])
    req("configure",auto=True,seq=13)
    expect("revoke",req("permission",allow=False,confirmed=True,seq=15)["wake"]["auto"] is False
           and not c.saved["wake"]["consent"] and d.stop.is_set() and d.mode=="off")
    expect("stale configure",req("configure",auto=True,seq=14).get("error") and not c.saved["wake"]["auto"])
    expect("stale start",req("talk",approved=True,seq=14).get("error"))
    finish(d)
    d,req=fixture(c)
    expect("restart denied",req("patrol",auto=True).get("error") and not d.process)
    expect("new opt-in",req("permission",allow=True,confirmed=True)["wake"]["consent"])
    c.fail=True
    expect("failed revoke warned",req("permission",allow=False,confirmed=True).get("error") and not l.consented(c.settings["wake"]))
    c.fail=False
    expect("failed revoke retry",not req("permission",allow=False,confirmed=True)["wake"]["consent"] and not c.saved["wake"]["consent"])
    # Test the short-utterance path with 150 ms declared speech, Vosk empty.
    # No recognizer accuracy claim: decoded output is injected intentionally.
    d,req=fixture(Profile())
    d.mode="talk"
    d.asr=SimpleNamespace(engine="giga",epoch=0)
    pcm=[bytes(l.FRAME)]*24
    for enabled,word,expected in [(False,"да",""),(True,"да","да"),(True,"нет","нет"),(True,"так","так"),
                                  (True,"ні","ні"),(True,"открой браузер",""),(True,"","")]:
        d.asr.transcribe=lambda *_:word
        req("poll",clarifying=enabled)
        d.refine("",pcm,.15)
        if d.alternate:d.alternate.join(1)
        expect("short decoder "+str(enabled)+" "+word,req("poll")["phrase"]==expected)
    for word in ("да","нет","так","ні"):
        expect("patrol ignores "+word,l.decide("patrol",word)==("patrol",""))
    for js in ("test_mic117.cjs","tests112/wake/test_ui.cjs","tests113/guide.cjs"):
        run=subprocess.run(["node",str(C/js),str(R)],cwd=R,capture_output=True,timeout=12)
        if run.returncode:print(run.stderr.decode("utf8","replace"))
        expect(js,run.returncode==0,exit_code=run.returncode)

if __name__=="__main__":
    test()
    passed=sum(x["ok"] for x in rows)
    status=int(passed!=len(rows))
    command="python -B -X utf8 test_mic121.py"+(" --stage" if R!=C else "")
    hashes={p:hashlib.sha256((R/p).read_bytes()).hexdigest() for p in
            ["listener.py","web/wake.js","web/wake.css","web/shell112.js","web/guide112.js"]}
    O.mkdir(parents=True,exist_ok=True)
    (O/"mic121.json").write_text(json.dumps(dict(command=command,exit_code=status,stage=R!=C,
        method="No physical microphone. In-memory profile and synthetic events. No ASR accuracy measurement.",
        sha256=hashes["listener.py"],files=hashes,passed=passed,total=len(rows),tests=rows),ensure_ascii=False,indent=2),"utf8")
    print("Successful",passed,"of",len(rows))
    raise SystemExit(status)
