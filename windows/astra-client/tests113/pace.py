"""Slow and quiet wake-up regression using synthetic fixtures, no device access."""
from pathlib import Path
import sys,json,time
base=Path(__file__).resolve().parents[1]
stage=base/"out/win113/release"
sys.path[:0]=[str(base/"tests112/wake"),str(base),str(stage/"speech")]
import listener
listener.ROOT=stage
from test_voice_audio import l,r,clip,np

def run(samples,rate=1,gain=1,noise=0):
    l.mode="patrol"
    l.pending=l.previous=""
    l.woken=l.speaking=l.processing=False
    l.prefix_until=l.threshold=0
    r.reset();r.noise=18.;r.gain=1.
    x=np.interp(np.arange(0,len(samples),rate),np.arange(len(samples)),samples)
    x=np.concatenate([np.zeros(8000),gain*x,np.zeros(30000)])
    x+=np.random.default_rng(59).normal(0,noise,len(x))
    pcm=np.clip(x,-32768,32767).astype('<i2').tobytes()
    start=time.monotonic()
    for i in range(0,len(pcm),listener.FRAME):
        text=r.feed(pcm[i:i+listener.FRAME])
        if text:l._hear(text,start+i/32000)
    return (l.mode,l.pending)

def cases():
    for i in [0,3]:
        for rate in [.8,.9,1,1.10]:
            for gain in [.02,1]:
                yield f"wake-{i}-{rate}-{gain}",run(clip(i),rate,gain),("talk","")
    for gap in [.4,1,1.6]:
        for gain in [.03,1]:
            x=np.concatenate([clip(14),np.zeros(int(gap*16000)),clip(15)])
            yield f"gap-{gap}-{gain}",run(x,1,gain),("talk","открой браузер")
    for i in [5,6,7,14,15]:
        for rate in [.85,1,1.10]:
            yield f"negative-{i}-{rate}",run(clip(i),rate),("patrol","")
if __name__=="__main__":
    rows=[]
    try:
        for name,actual,expected in cases():
            rows.append(dict(name=name,ok=actual==expected,actual=actual,expected=expected))
            if actual!=expected:print(name,actual,flush=True)
    finally:r.close()
    print("ok",sum(x["ok"] for x in rows),"/",len(rows))
    if len(sys.argv)>1:Path(sys.argv[1]).write_text(json.dumps(rows,ensure_ascii=False,indent=2),"utf8")
    sys.exit(not all(x["ok"] for x in rows))

