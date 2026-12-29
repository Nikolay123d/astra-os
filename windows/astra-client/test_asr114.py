"""Replay synthetic speech through RC4's real worker and speech settings. No live input."""
import sys,json,time,wave,threading,hashlib
from pathlib import Path
C=Path(__file__).resolve().parent
O=C/"out/win114"
STAGE=O/"release" if "--stage" in sys.argv else C
sys.path.insert(0,str(STAGE))
import asr114,listener
sys.path.append(str(STAGE/'speech'))
import numpy as np
def clip(i):
    with wave.open(str(C/f"tests112/wake/fixtures/irina-{i}.wav"),"rb") as wav:
        src=np.frombuffer(wav.readframes(wav.getnframes()),dtype='<i2').astype('f')
        return np.interp(np.arange(len(src)*16000//wav.getframerate())*wav.getframerate()/16000,np.arange(len(src)),src).astype('<i2').tobytes()
def forbidden(*args):raise RuntimeError('No microphone for this test')
listener.frames=forbidden
home=O/"models-test"
m=asr114.Manager(home)
suite=dict(stage=STAGE==O/"release",runtime=Path(sys.executable).parent==STAGE/"runtime",microphone=False,source=hashlib.sha256((STAGE/"asr114.py").read_bytes()).hexdigest(),tests=[])
def save():
    (O/"asr-results.json").write_text(json.dumps(suite,indent=2,ensure_ascii=False),"utf8")
try:
    state=m.request(dict(action="status"))
    assert m.request(dict(action="select",engine="../",language="ru")).get("error")
    assert m.request(dict(action="select",engine="base",language="xx")).get("error")
    assert "base" in state["installed"]
    for engine in ("base","small","giga"):
        if engine not in state["installed"]:continue
        choice=m.request(dict(action="select",engine=engine,language="ru"))
        assert choice["engine"]==engine and asr114.Manager(home).engine==engine
        for n in (0,1,6):
            pcm=clip(n)
            start=time.monotonic()
            text=m.transcribe(pcm)
            item=dict(engine=engine,case=n,text=text,ms=round(1000*(time.monotonic()-start)),nonempty=bool(text))
            print(item,flush=True)
            assert text and not m.error, (engine,m.error)
            suite["tests"].append(item);save()
        # Force the fallback path with a real, previously missed synthetic greeting.
        l=listener.Listener();l.mode="patrol";l.last=time.monotonic();l.asr=m
        assert l.refine("привет острая",[clip(1)[k:k+1600] for k in range(0,len(clip(1)),1600)])==""
        l.alternate.join(20)
        assert not l.pending
        suite.setdefault("wake_only",{})[engine]=l.woken
        l.mode="talk";l.last=time.monotonic()
        pcm=clip(6)
        assert l.refine("открой",[pcm[k:k+1600] for k in range(0,len(pcm),1600)])==""
        l.alternate.join(20)
        suite.setdefault("followup",{})[engine]=l.pending
        if engine=="giga":
            assert "браузер" in l.pending.lower(),l.pending
            assert suite["wake_only"][engine]
        assert l.refine("открой браузер",[pcm]*8)=="открой браузер"
        assert l.refine("стоп",[b"\0"*1600]*12)=="стоп"
        l.mode="patrol"
        assert l.refine("привет",[b"\0"*1600]*12)=="привет"
        save()
    assert m.request(dict(action="select",engine="vosk",language="ru"))["engine"]=="vosk"
    assert asr114.Manager(home).engine=="vosk"
    print(suite.get("wake_only"),suite.get("followup"))
    suite["completed"]=True
finally:
    m.close();save()

