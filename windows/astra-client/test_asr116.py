"""RC6 offline synthetic ASR playback. No device input, network, or user profile."""
import hashlib, json, sys, tempfile, time
from pathlib import Path
C=Path(__file__).resolve().parent
O=C/"out/win116"
ROOT=Path(sys.executable).resolve().parent.parent
if not (ROOT/"speech-libs/vosk/libvosk.dll").is_file():ROOT=C/"out/win114/release"
sys.path[:0]=[str(ROOT if "--stage" in sys.argv else C),str(C),str(ROOT/"speech")]
import asr114,giga114,listener as l
from test_compare114 import audio
import numpy as np
l.ROOT=ROOT

def forbidden(*args):raise AssertionError("This test must never open the microphone")
l.frames=forbidden

def run(asr,profile):
    start=time.monotonic()
    t=l.Listener()
    t.asr=asr
    t.load()
    summary=dict(profile=profile,microphone=False,version="RC6",engine=asr.engine,
        sources={s.__name__:hashlib.sha256(Path(s.__file__).read_bytes()).hexdigest() for s in (l,asr114,giga114)},
        vad=giga114.VAD_SHA256,rows=[])
    output=O/f"asr116-{profile}.json"
    def save():output.write_text(json.dumps(summary,ensure_ascii=False,indent=2),"utf8")
    def check(label,pcm,mode,expect,force_blank=False):
        begin=time.monotonic()
        t.mode=mode;t.generation+=1;t.stop.clear()
        t.pending=t.previous="";t.woken=False;t.prefix_until=0
        t.last=begin
        d=l.Decoder(t)
        if force_blank:d.confirm=lambda text:""
        try:
            raw=bytes(6400)+pcm+bytes(48000)
            for i in range(0,len(raw),l.FRAME):
                # The UI sends regular poll heartbeats. Keep that contract
                # even when another build slows this synthetic CPU replay.
                t.last=time.monotonic()
                text=d.feed(raw[i:i+l.FRAME])
                if text:t._hear(text,time.monotonic())
            if t.alternate:
                deadline=time.monotonic()+22
                while t.alternate.is_alive() and time.monotonic()<deadline:
                    t.last=time.monotonic()
                    t.alternate.join(.2)
            assert not t.transcribing and not asr.last_decode_failed
        finally:d.close()
        result=(t.mode,t.pending)
        row=dict(label=label,mode=mode,blankVosk=force_blank,expected=expect,result=result,ok=result==expect,ms=round(1000*(time.monotonic()-begin)))
        summary["rows"].append(row)
        print(row,flush=True)
        save()
    def clip(n):
        return audio(n if isinstance(n,str) else f"irina-{n}.wav")[1]
    try:
        cases=[
            (0,"patrol",("talk","")),(1,"patrol",("talk","открой браузер")),
            (2,"patrol",("talk","найди комедию на вечер")),
            (6,"talk",("talk","открой браузер")),
            ("tour/cmd-10.wav","patrol",("talk","какая погода")),
            ("chain.wav","patrol",("talk","открой браузер и найди фильм ужасов")),
            (5,"patrol",("patrol","")),(7,"patrol",("patrol","")),(14,"patrol",("patrol","")),
            ("tour/cmd-6.wav","patrol",("patrol","")),("tour/cmd-7.wav","patrol",("patrol","")),
            (8,"talk",("talk","стоп")),(11,"talk",("off",""))]
        for n,mode,expected in cases:check(str(n),clip(n),mode,expected)
        check("soft-voice",(np.frombuffer(clip(1),"<i2")*.03).astype("<i2").tobytes(),"patrol",("talk","открой браузер"))
        check("blank-command",clip(6),"talk",("talk","открой браузер"),True)
        check("blank-wake",clip(1),"patrol",("talk","открой браузер"),True)
        check("blank-other",clip(5),"patrol",("patrol",""),True)
        check("pause",clip(14)+bytes(16000)+clip(15),"patrol",("talk","открой браузер"))
        for key,data in [
            ("silence",bytes(64000)),
            ("noise",np.random.default_rng(116).normal(0,600,48000).astype("<i2").tobytes()),
            ("hum",(2500*np.sin(np.arange(32000)*2*np.pi*50/16000)).astype("<i2").tobytes()),
            ("clicks",(bytes(1200)+b"\xff\x6f"*8)*42)]:
            check(key,data,"talk",("talk",""),True)
            text=asr.transcribe(data)
            assert not text and not asr.last_decode_failed,(key,text)
        summary["noise_direct"]=4
        summary["matched"]=sum(r["ok"] for r in summary["rows"])
        summary["seconds"]=round(time.monotonic()-start,2)
        save()
        assert summary["matched"]==len(summary["rows"]),summary["matched"]
    finally:asr.close()

def main():
    O.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=O) as home:
        m=asr114.Manager(home)
        m.select("vosk","ru")
        assert asr114.Manager(home).install_default()=="vosk"
    m=asr114.Manager(O/"retest")
    assert m.engine=="giga" and m.giga_ready(),"Use a clean RC6 test installation in out/win116/retest"
    run(m,"pinned")

if __name__=="__main__":main()

