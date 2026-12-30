"""Run using out/win119/release/runtime/python.exe -B test_tts119.py. Never uses the microphone or speakers."""
import json,sys,time,io,wave,base64,ctypes
from pathlib import Path
o=Path(__file__).resolve().parent/"out"/"win119"
stage=o/"release"
sys.path.insert(0,str(stage))
import voice
assert Path(voice.__file__).resolve().parent==stage
conf=voice.settings({})
assert conf.get("installed") and conf["speaker"]=="kseniya" and conf["rate"]==1.16
line="Сегодня мы проверяем отклик голосового помощника."
assert voice.prompt(line,"kseniya") is None
def sample():
    t=time.perf_counter()
    result=voice.audio(line,"kseniya")
    elapsed=round((time.perf_counter()-t)*1000)
    assert 'wav' in result and not result.get("cached")
    with wave.open(io.BytesIO(base64.b64decode(result['wav']))) as f:
        assert f.getframerate()==24000 and f.getnframes()>2400
        return dict(ms=elapsed,frames=f.getnframes(),hz=f.getframerate())
def enough():
    stats=(ctypes.c_ulonglong*8)()
    stats[0]=ctypes.sizeof(stats)
    return ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stats)) and stats[2]>680*1024**2
def wait():
    for _ in range(90):
        if enough():return
        time.sleep(2)
    raise RuntimeError("Low memory; retry after other tasks")
try:
    wait()
    row=dict(engine="Silero v5_5_ru",config=conf,audio_playback=False,microphone=False,cold=sample())
    voice.close()
    wait()
    start=time.perf_counter()
    assert voice.prime(conf) and voice.proc and voice.proc.poll() is None
    row.update(prime_ms=round((time.perf_counter()-start)*1000),warm=sample())
    print(row)
    (o/"tts119.json").write_text(json.dumps(row,indent=2),"utf8")
finally:
    voice.close()
