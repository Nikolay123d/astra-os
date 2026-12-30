"""Synthesize public phrases without speakers, microphone, user profile or network."""
import base64, ctypes, hashlib, io, json, os, sys, time, wave
from pathlib import Path
from unittest.mock import patch

root=Path(__file__).resolve().parent
stage="--stage" in sys.argv
runtime=root/"out"/("win1221" if stage else "win120")/"release"
base=runtime if stage else root
sys.path.insert(0,str(base))
import voice
assert Path(voice.__file__).resolve()==base/"voice.py"
if not stage:
    voice.MODEL=runtime/"speech"/voice.MODEL.name
    voice.PROMPT_FILE=voice.MODEL.parent/voice.PROMPT_FILE.name
assert voice.settings({})["installed"]
engine=runtime/"runtime"/"python.exe"
spawn=voice.subprocess.Popen
def launch(args,**kw):
    if stage:return spawn([str(engine),*args[1:]],**kw)
    # Share only the approved runtime and weights. Run this checkout's serve().
    init=("import sys; sys.path.insert(0,sys.argv[1]); import voice;"
          "voice.MODEL=voice.Path(sys.argv[2]); voice.serve()")
    return spawn([str(engine),"-B","-u","-c",init,str(root),str(voice.MODEL)],**kw)

line="Сегодня мы проверяем отклик голосового помощника."
def sample(speed,cached):
    start=time.perf_counter()
    r=voice.audio(line,rate=speed)
    ms=round((time.perf_counter()-start)*1000,3)
    assert r.get("wav") and bool(r.get("cached"))==cached, (r.get("error"),ms)
    data=base64.b64decode(r["wav"],validate=True)
    with wave.open(io.BytesIO(data)) as f:
        assert (f.getframerate(),f.getsampwidth(),f.getnchannels())==(24000,2,1)
        frames=f.getnframes()
        assert frames>2400 and max(memoryview(f.readframes(frames)).cast("h"))>400
    return dict(ms=ms,frames=frames,cached=cached,sha=hashlib.sha256(data).hexdigest())
mem=(ctypes.c_ulonglong*8)()
mem[0]=ctypes.sizeof(mem)
if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)) or mem[2]<680*1024**2:
    raise SystemExit("SKIP: low available memory")
with patch.object(voice.subprocess,"Popen",launch):
    try:
        cold=sample(1.16,False)
        hit=sample(1.16,True)
        assert cold["sha"]==hit["sha"]
        other=sample(1.08,False)
        assert len(voice._cache)==2 and all(len(key)==32 for key in voice._cache)
        assert voice._key(line,"baya",1.16)!=voice._key(line,"kseniya",1.16)
        assert voice.audio("https://example.com/test").get("error")
        assert voice.audio("| A | B |").get("error")
        assert voice.audio("test",rate=9).get("error")
        assert not voice.cancel()
    finally:voice.close()
assert not voice._cache and not voice._cache_size
print(json.dumps(dict(stage=stage,engine="Silero v5_5_ru",playback=False,microphone=False,cold=cold,hit=hit,rateChanged=other)))
