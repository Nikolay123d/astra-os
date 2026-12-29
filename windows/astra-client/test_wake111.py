"""Synthetic W32 through offline TTS, Vosk and browser intent. No microphone or browser actions."""
from pathlib import Path
import subprocess as sp,sys,os,json
o=Path("out/win111").resolve()
stage=o/"release"
kit=Path("out/recovery111/wake").resolve()
message="Привет, Астра, открой браузер и найди фильм ужасов."
wav=o/"chain.wav"
os.environ["ASTRA_VOSK_ROOT"]=str(stage)
def run():
    if not wav.exists():
        sp.run([stage/"runtime/python.exe","-B","-X","utf8","-c","import sys,voice,base64,pathlib; data=voice.audio(sys.argv[1]); voice.close();pathlib.Path(sys.argv[2]).write_bytes(base64.b64decode(data['wav']))",message,wav],cwd=stage,check=True)
    sys.path.insert(0,str(kit))
    import test_voice_audio as v
    assert v.listener.decide("patrol","привет кастро открой браузер и найди фильм ужасов")==("patrol","")
    v.texts.append(message)
    original=v.wave.open
    v.wave.open=lambda *_:original(str(wav),"rb")
    try:v.one(len(v.texts)-1,("talk","открой браузер и найди фильм ужасов"))
    finally:v.r.close()
    r=v.transcripts[0]
    intent=json.loads(sp.check_output(["node","-e","console.log(JSON.stringify(require('./web/intent111.js').parse(process.argv[1])))",r["actual"][1]]))
    r.update(id="W32",intent=intent,source="Silero kseniya PCM16 synthetic, Vosk, JS parser only")
    (o/"chain.json").write_text(json.dumps(r,ensure_ascii=False,indent=2),"utf8")
    print(intent)
    assert r['status']=='PASS' and [s["action"] for s in intent["steps"]]==["open","search"] and intent["steps"][-1]["arg"]=="фильм ужасов"
run()
