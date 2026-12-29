"""Synthetic WAVs through the packaged Vosk DLL. Never opens a device."""
import sys, os, threading, time, json, pathlib, wave, platform, hashlib, subprocess
from pathlib import Path
import numpy as np
base=Path.cwd()
sys.path.insert(0,str(base))
import listener
L=listener.Listener
listener.ROOT=Path(os.environ.get("ASTRA_VOSK_ROOT","out/win110/release")).resolve()
D=Path("out/recovery111/wake")
assert (listener.ROOT/"speech-libs"/"vosk"/"libvosk.dll").is_file()
def no_input(*a):raise AssertionError("This test must never open the microphone")
listener.frames=no_input
texts=json.loads((D/"cases.json").read_text("utf8"))
transcripts=[]
l=L();l.load()
r=listener.Decoder(l)
def clip(i):
    with wave.open(str(D/f"irina-{i}.wav"),"rb") as wav:
        src=np.frombuffer(wav.readframes(wav.getnframes()),dtype='<i2').astype('f')
        return src[np.arange(len(src)*16000//wav.getframerate())*wav.getframerate()//16000]
def one(i,expected,gain=1,noise=0,mode="patrol",processing=False,speaking=False):
    started=time.monotonic()
    l.mode=mode
    l.pending=l.previous=''
    l.processing=processing
    l.speaking=speaking
    l.woken=l.echo=False
    l.stop.clear()
    r.reset();r.noise=18.;r.gain=1.
    raw=clip(i) if isinstance(i,int) else np.concatenate([clip(i[0]),np.zeros(16000),clip(i[1])])
    x=np.concatenate([np.zeros(1600),raw*gain,np.zeros(20800)])
    x+=np.random.default_rng(26).normal(0,noise,len(x))
    pcm=np.clip(x,-32768,32767).astype('<i2').tobytes()
    heard=[]
    for offset in range(0,len(pcm),listener.FRAME):
        text=r.feed(pcm[offset:offset+listener.FRAME],processing or speaking)
        if text:
            heard.append(text)
            l._hear(text,offset/32000+10)
    actual=(l.mode,l.pending)
    item=dict(id=f"W{len(transcripts)+1:02d}",case=i,phrase=texts[i] if isinstance(i,int) else "Привет / Астра, открой браузер",gain=gain,noise=noise,mode=mode,processing=processing,speaking=speaking,raw=heard,actual=actual,expected=expected,elapsed=round(time.monotonic()-started,3),status="PASS" if actual==expected else "FAIL",llm=0)
    print(item,flush=True)
    transcripts.append(item)
def exercise():
    for gain in [1,.03]:
        for i,cmd in enumerate(["","открой браузер","найди комедию на вечер","","включи музыку"]):
            one(i,("talk",cmd),gain)
    one((14,15),("talk","открой браузер"))
    for i in [5,6,7]:one(i,("patrol",""))
    for i,mode,cmd in [(8,"talk","стоп"),(9,"patrol",""),(10,"patrol",""),(11,"off",""),(12,"talk","стоп"),(13,"talk","стоп")]:
        one(i,(mode,cmd),mode="talk",processing=True)
    one(1,("talk",""),mode="talk",speaking=True)
    for i in [0,1,2]:one(i,("talk",["","открой браузер","найди комедию на вечер"][i]),noise=40)
if __name__=="__main__":
    try:exercise()
    finally:
        r.close()
        evidence=dict(version="1.1.1-rc1",hardware=platform.machine(),host=platform.platform(),processor=platform.processor(),decoder="vosk-model-small-ru-0.22",input="Piper Irina synthetic PCM",source=hashlib.sha256(Path("listener.py").read_bytes()).hexdigest(),git=os.environ.get("ASTRA_GIT_SHA","uncommitted"),results=transcripts)
        (D/"results.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2),"utf8")
        print("PASS",sum(x['status']=="PASS" for x in transcripts),"of",len(transcripts))
    assert transcripts and all(x['status']=="PASS" for x in transcripts)
