"""Run via packaged Python, from the staging directory, only at build time."""
import base64, hashlib, zipfile, voice, time
path=voice.PROMPT_FILE.with_name("guide112.zip")
temp=path.with_suffix(".tmp")
try:
    with zipfile.ZipFile(temp,"w",zipfile.ZIP_DEFLATED) as z:
        for line in voice.GUIDE:
            result=voice.audio(line,"kseniya")
            assert result.get("wav")
            raw=base64.b64decode(result["wav"])
            assert raw[:4]==b"RIFF" and 2400<len(raw)<1400000
            z.writestr(hashlib.sha256(line.encode()).hexdigest()+".wav",raw)
    temp.replace(path)
    for line in voice.GUIDE:
        start=time.perf_counter()
        assert voice.audio(line,"kseniya")["cached"]
        print("prompt",line,round((time.perf_counter()-start)*1000,2),"ms",flush=True)
    assert voice.prompt("Привет!","xenia") is None
finally:
    voice.close()
