"""Check the real offline greeting pack while a synthetic busy lock is held."""
import base64,io,json,sys,time,wave
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parent
stage="--stage" in sys.argv
base=root/"out"/"win122"/"release" if stage else root
sys.path.insert(0,str(base))
import voice
assert Path(voice.__file__).resolve()==base/"voice.py"
if not stage:voice.MODEL=root/"out"/"win120"/"release"/"speech"/voice.MODEL.name
assert voice.settings({})["installed"]
times=[]
with patch.object(voice.subprocess,"Popen",side_effect=AssertionError("unexpected process")):
    with patch.object(voice,"guard",None): # Any lock use fails, simulating a busy worker.
        for line in voice.QUICK:
            voices=set()
            for speaker in voice.SPEAKERS:
                t=time.perf_counter()
                r=voice.audio(line,speaker)
                times.append(round(1000*(time.perf_counter()-t),3))
                assert r.get("cached") and r["speaker"]==speaker
                voices.add(r["wav"])
                with wave.open(io.BytesIO(base64.b64decode(r["wav"],validate=True))) as f:
                    assert f.getframerate()==24000 and f.getnframes()>10000
            assert len(voices)==len(voice.SPEAKERS)
    for var,val in (("QUICK_FILE",base/"absent.zip"),("SHA","bad-model"),("QUICK_SHA","wrong-archive")):
        with patch.object(voice,var,val):assert voice.prompt(voice.QUICK[0],"kseniya") is None
    assert voice.prompt(voice.QUICK[0],"windows") is None
    assert voice.prompt("Привет, открываю браузер. Лишнее.","kseniya") is None
    assert not voice.prime(dict(installed=True,enabled=False,speaker="kseniya"))
    assert not voice.prime(dict(installed=True,enabled=True,speaker="windows"))
assert voice.proc is None
print(json.dumps(dict(stage=stage,clips=len(times),first_ms=times[0],median_ms=sorted(times)[len(times)//2],max_ms=max(times),playback=False,microphone=False)))
