from pathlib import Path
import tempfile,sys,base64,io,wave,time,json,hashlib
import voice
out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=True,parents=True)
prompt="Привет! Я Астра. Рада тебя слышать."
reports=[]
try:
    assert voice.settings({})["speaker"]=="kseniya" and voice.settings({})["rate"]==1.16
    assert voice.settings({})["installed"]
    for ix,(sp,text) in enumerate([("kseniya",prompt),("kseniya","Сегодня в Праге солнечно."),("xenia",prompt)]):
        t=time.perf_counter();r=voice.audio(text,sp);seconds=time.perf_counter()-t
        if not r.get("wav"):raise RuntimeError(r)
        raw=base64.b64decode(r["wav"])
        with wave.open(io.BytesIO(raw)) as f:
            assert f.getframerate()==24000 and f.getsampwidth()==2 and f.getnchannels()==1
            samples=f.readframes(f.getnframes());duration=f.getnframes()/24000
            assert duration>0.4 and max(memoryview(samples).cast("h"))>400
        (out/(sp+str(ix)+".wav")).write_bytes(raw)
        row=dict(speaker=sp,input=text,ms=round(seconds*1000),length=duration,sha=hashlib.sha256(raw).hexdigest())
        reports.append(row);print(row,flush=True)
    assert reports[0]["sha"]!=reports[-1]["sha"]
    assert voice.audio("test","random").get("error")
    saved=voice.MODEL;voice.MODEL=out/"missing.pt"
    assert voice.audio("тест").get("error")
    voice.MODEL=saved
    (out/"tts-results.json").write_text(json.dumps(reports,ensure_ascii=False,indent=2),"utf8")
finally:voice.close()
