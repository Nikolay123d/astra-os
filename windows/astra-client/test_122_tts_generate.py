"""Build only fixed, offline Astra greetings with the packaged CPU Silero.
No user text, microphone, system audio or profile. Run with --build once.
"""
import base64,ctypes,hashlib,io,json,sys,time,wave,zipfile
from pathlib import Path
if sys.argv[1:]!=["--build"]:raise SystemExit("Specify --build to generate the offline greeting pack.")
root=Path(__file__).resolve().parent
runtime=root/"out"/"win120"/"release"
target=root/"speech"/"prompts121.zip"
if target.exists():raise SystemExit("Pack already exists")
sys.path.insert(0,str(runtime))
import voice
assert Path(voice.__file__).resolve()==runtime/"voice.py"
assert Path(sys.executable).resolve()==(runtime/"runtime"/"python.exe").resolve()
assert voice.settings({})["installed"]
mem=(ctypes.c_ulonglong*8)()
mem[0]=ctypes.sizeof(mem)
if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)) or mem[2]<680*1024**2:
    raise SystemExit("SKIP: low available memory")
fixed=("Привет, открываю браузер.","Привет, открываю вкладку.","Привет, ищу.","Привет, переключаю вкладку.","Привет! Я слушаю.","Привет, выполняю.")
began=time.monotonic()
payload=io.BytesIO()
try:
    with zipfile.ZipFile(payload,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for speaker in voice.SPEAKERS:
            for i,line in enumerate(fixed):
                r=voice.audio(line,speaker)
                assert r.get("wav") and r["speaker"]==speaker and not r.get("cached"), (i,speaker,r.get("error"))
                data=base64.b64decode(r["wav"],validate=True)
                with wave.open(io.BytesIO(data)) as f:
                    assert (f.getframerate(),f.getsampwidth(),f.getnchannels())==(24000,2,1)
                    assert 10000<=f.getnframes()<=120000
                    assert max(memoryview(f.readframes(f.getnframes())).cast("h"))>400
                key=hashlib.sha256(line.encode("utf-8")).hexdigest()
                z.writestr(f"{voice.SHA}/{speaker}/{key}.wav",data)
            print(speaker,len(fixed),round(time.monotonic()-began,2),flush=True)
finally:voice.close()
target.parent.mkdir(exist_ok=True)
with target.open("xb") as f:f.write(payload.getbuffer())
print(target.name,len(payload.getbuffer()),hashlib.sha256(payload.getbuffer()).hexdigest())
