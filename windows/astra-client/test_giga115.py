"""Run the same eight synthetic utterances through each staged offline recognizer."""
import sys,json,time,statistics,hashlib
from pathlib import Path
C=Path(__file__).resolve().parent
O=C/"out/win114"
stage=O/"release"
sys.path[:0]=[str(stage),str(C),str(stage/"speech")]
from test_compare114 import audio,clean,CASES
import asr114
assert Path(sys.executable).parent==stage/"runtime"
m=asr114.Manager(C/"out/win115/retest")
report=dict(microphone=False,inputs="synthetic 16 kHz PCM, ru",results={})
try:
    for engine in ("giga",):
        assert m.request(dict(action="select",engine=engine,language="ru"))["engine"]==engine
        rows=[]
        for name in CASES:
            expected,pcm,_=audio(name)
            start=time.monotonic()
            text=m.transcribe(pcm)
            elapsed=round((time.monotonic()-start)*1000)
            rows.append(dict(file=name,expected=expected,text=text,exact=clean(text)==clean(expected),ms=elapsed,pcm_sha256=hashlib.sha256(pcm).hexdigest()))
            assert not m.error,m.error
        result=report["results"][engine]=dict(matches=sum(r["exact"] for r in rows),median_ms=statistics.median(r["ms"] for r in rows),rows=rows)
        print(engine,result["matches"],result["median_ms"],[r["text"] for r in rows if not r["exact"]],flush=True)
        (C/"out/win115/giga115.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),"utf8")
finally:
    m.close()

