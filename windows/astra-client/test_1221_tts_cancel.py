"""Cancellation test. Only a child created here is stopped, with no TTS engine loaded."""
from pathlib import Path
import sys,threading,time
from unittest.mock import patch

root=Path(__file__).resolve().parent
base=root/"out"/"win1221"/"release" if "--stage" in sys.argv else root
sys.path.insert(0,str(base))
import voice

assert Path(voice.__file__).resolve()==base/"voice.py"
spawn=voice.subprocess.Popen
children=[]
def wait_only(args,**kw):
    worker=spawn([sys.executable,"-B","-u","-c","import sys,time;sys.stdin.buffer.readline();time.sleep(20)"],**kw)
    children.append(worker)
    return worker

responses=[]
with patch.object(voice,"MODEL",Path(__file__).resolve()),patch.object(voice.subprocess,"Popen",wait_only):
    try:
        job=threading.Thread(target=lambda:responses.append(voice.audio("Тест остановки.")),daemon=True)
        job.start()
        deadline=time.monotonic()+8
        while voice._active is None and time.monotonic()<deadline:time.sleep(.01)
        assert len(children)==1 and children[0] is voice._active
        start=time.monotonic()
        assert voice.cancel()
        job.join(4)
        assert not job.is_alive() and responses[0].get("cancelled")
        assert children[0].wait(timeout=2) is not None
        print("cancelled_test_child_ms",round(1000*(time.monotonic()-start),2))
    finally:voice.close()
try:
    with patch.object(voice,"_cache_limit",256):
        for i in range(9):voice._remember(i,"v"*40)
        assert len(voice._cache)==6 and voice._cache_size==240
        assert voice._lookup(2) is None and voice._lookup(3)=="v"*40
        voice._remember(9,"v"*40)
        assert voice._lookup(4) is None
        with patch.object(time,"monotonic",return_value=time.monotonic()+181):
            assert not voice._lookup(3) and voice._cache_size==200
finally:voice.close()
assert not voice._cache and not voice._cache_size
print("Bounded memory, LRU, expiry, reset OK")
