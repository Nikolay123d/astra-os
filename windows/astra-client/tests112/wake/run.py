"""Test the installed Windows listener with packaged Vosk and known synthetic PCM."""
import hashlib
import json
import os
import platform
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
RUNTIME = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(sys.executable).resolve().parents[1]
BASE = Path(sys.argv[2]).resolve() if len(sys.argv)>2 else RUNTIME
KIT = HERE/"fixtures"
SAMPLES = KIT/"tour"
out = Path(sys.argv[3]).resolve() if len(sys.argv)>3 else HERE/"wake-results.json"
sys.path[:0]=[str(HERE),str(BASE),str(RUNTIME/"speech")]
import listener
assert Path(listener.__file__).resolve()==BASE/"listener.py" and hasattr(listener,"threshold"),"Need Windows listener.py"
listener.ROOT=RUNTIME
import test_voice_audio as suite
from test_voice_audio import l, r, listener, np, transcripts
def controls(tour=False,echo=False,limit=0):
    l.tour=tour
    l.echo=echo
    l.threshold=limit
    l.prefix_until=0.
def extra(path, description, expected, tour=False, speaking=False, limit=0):
    controls(tour,limit=limit)
    original=suite.wave.open
    suite.texts.append(description)
    suite.wave.open=lambda *_:original(str(path),"rb")
    try:
        suite.one(len(suite.texts)-1,expected,processing=tour,speaking=speaking)
        transcripts[-1].update(tour=tour,threshold=limit)
    finally:
        suite.wave.open=original
def noise():
    controls()
    l.mode="patrol"
    l.pending=l.previous=""
    l.processing=l.speaking=False
    r.reset()
    rng=np.random.default_rng(864)
    i=np.arange(listener.FRAME//2)
    heard=[]
    started=time.monotonic()
    for j in range(1200):
        samples=rng.normal(0,[100,200,40,120,0,50][j//200],len(i))
        samples+=np.sin(2*np.pi*50*i/listener.RATE)*56
        if j%111==0:samples[112]=4000
        text=r.feed(samples.astype("<i2").tobytes())
        if text:
            heard.append(text)
            l._hear(text,10+j*.05)
    transcripts.append(dict(id="NOISE",phrase="60 s synthetic noise with 50 Hz hum and impulse peaks",raw=heard,
                   expected=["patrol",""],actual=[l.mode,l.pending],llm=0,elapsed=round(time.monotonic()-started,3),
                   status="PASS" if (l.mode,l.pending)==("patrol","") else "FAIL"))
def checks():
    assert listener.decide("patrol","Привет, Кастро, открой браузер")==("patrol","")
    for mode in ["patrol","talk"]:
        for stop in ["Стоп", "Астра, стоп", "Останови обучение", "Астра, останови рассказ"]:
            controls(True)
            l.pending=l.previous=""
            l.mode=mode
            l.speaking=True
            l._hear(stop,10)
            assert l.pending=="стоп" and l.mode==mode
            l.pending=l.previous=""
            l.echo=["stop","tour"]
            l._hear(stop,13)
            assert not l.pending
        l.echo=["tour"]
        l._hear("Астра, стоп",18)
        assert l.pending=="стоп"
    assert [listener.threshold(x) for x in [-2,0,42,110,None,"5"]]==[0,0,42,100,0,0]
def run():
    controls()
    suite.exercise()
    for i,word in enumerate(["","открой браузер","найди комедию на вечер"]):
        suite.one(i,("talk",word),noise=100)
    for i in [5,6,7]:
        suite.one(i,("patrol",""),noise=110)
    texts=json.loads((SAMPLES/"cases.json").read_text("utf8"))
    for i,text in enumerate(texts):
        want=("patrol","стоп" if i<3 else "")
        if i==3:want=("talk","открой браузер")
        if i==10:want=("talk","какая погода")
        extra(SAMPLES/f"cmd-{i}.wav",text,want,tour=i<3,speaking=i<3)
    extra(KIT/"irina-0.wav","Привет, Астра!",("patrol",""),limit=100)
    extra(KIT/"irina-0.wav","Привет, Астра!",("talk",""),limit=23)
    extra(KIT/"chain.wav","Привет, Астра, открой браузер и найди фильм ужасов.",("talk","открой браузер и найди фильм ужасов"))
    noise()
    checks()
if __name__=="__main__":
    complete=False
    try:
        run()
        complete=True
    finally:
        r.close()
        result=dict(version=(RUNTIME/"version.txt").read_text("utf8").strip(),os=platform.platform(),cpu=platform.processor(),decoder="vosk-model-small-ru-0.22",
                    microphone=False,generated="Piper Irina and Silero recordings",llm=0,controls_checked=complete,
                    source=hashlib.sha256((BASE/"listener.py").read_bytes()).hexdigest(),results=transcripts)
        out.write_text(json.dumps(result,ensure_ascii=False,indent=2),"utf8")
        print("PASS",sum(t["status"]=="PASS" for t in transcripts),"of",len(transcripts))
        print("Failures",[(t["id"],t.get("raw"),t.get("actual")) for t in transcripts if t["status"]!="PASS"])
    assert complete and len(transcripts)==45 and all(t["status"]=="PASS" for t in transcripts)
