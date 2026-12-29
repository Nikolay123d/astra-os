"""Fixed synthetic ASR shootout, no microphone, profiles, downloads, or temp audio."""
import array,hashlib,io,json,os,re,statistics,subprocess,sys,time,wave
from pathlib import Path
C=Path(__file__).resolve().parent
A=C.parent
FIX=C/"tests112/wake/fixtures"
CLI=A/"whisper/Release/whisper-cli.exe"
OUT=C/"out/win114/compare.json"
CASES=["irina-0.wav","irina-1.wav","irina-2.wav","irina-5.wav","tour/cmd-1.wav","tour/cmd-7.wav","tour/cmd-10.wav","chain.wav"]
os.environ.update(OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",OMP_NUM_THREADS="2")
def audio(name):
    p=FIX/name
    with wave.open(str(p),"rb") as f:
        assert (f.getnchannels(),f.getsampwidth())==(1,2)
        source=array.array("h",f.readframes(f.getnframes()))
        rate=f.getframerate()
    raw=array.array("h",(source[i*rate//16000] for i in range(len(source)*16000//rate))).tobytes()
    wav=io.BytesIO()
    with wave.open(wav,"wb") as w:
        w.setparams((1,2,16000,0,"NONE","NONE"));w.writeframes(raw)
    expected=("Привет, Астра, открой браузер и найди фильм ужасов." if name=="chain.wav" else
              json.loads((p.parent/"cases.json").read_text("utf8"))[int(p.stem.split("-")[-1])])
    return expected,raw,wav.getvalue()
def clean(s):return " ".join(re.findall(r"[\w]+",s.lower().replace("ё","е")))
def main():
    sys.path.insert(0,str(A))
    import russian_voice
    OUT.parent.mkdir(exist_ok=True,parents=True)
    direct="--files" in sys.argv
    data=dict(mode="sequential, synthetic Russian test WAV, 2 CPU threads",input="source WAV for CLI, 16k PCM for GigaAM" if direct else "16k PCM via stdin WAV",results={})
    if direct and OUT.exists():
        old=json.loads(OUT.read_text("utf8"))
        if old.get("input")!="source WAV for CLI, 16k PCM for GigaAM":data["stdin_run"]=old
        elif "stdin_run" in old:data["stdin_run"]=old["stdin_run"]
    def save():OUT.write_text(json.dumps(data,ensure_ascii=False,indent=2),"utf8")
    inputs={n:audio(n) for n in CASES}
    for model in ["base","small","gigaam"]:
        stats=data["results"][model]=dict(rows=[])
        for name,(expected,raw,wav) in inputs.items():
            row=dict(file=name,expected=expected,pcm_sha256=hashlib.sha256(raw).hexdigest(),duration_s=round(len(raw)/32000,3))
            begin=time.perf_counter()
            try:
                if model=="gigaam":
                    text=russian_voice.transcribe(raw)
                else:
                    frames=min(1500,max(256 if model=="base" else 352,((len(raw)+20479)//20480+4)*32))
                    args=["-m","ggml-"+model+"-q5_1.bin","-l","ru","-t","2","-bs","1","-bo","1","-nf","-nt","-ng","-ac",str(frames),"-f","-"]
                    if direct:args[-1]=str((FIX/name).relative_to(A))
                    row["args"]=args
                    r=subprocess.run([str(CLI),*args],cwd=A,input=b"" if direct else wav,capture_output=True,timeout=32,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                    row["returncode"]=r.returncode
                    row["decode_info"]=[line for line in r.stderr.decode("utf8","replace").splitlines() if "processing '" in line]
                    text=r.stdout.decode("utf8","replace").strip()
                    if r.returncode or not text:
                        row["stderr_tail"]=r.stderr.decode("utf8","replace").replace(str(A),"<app>")[-200:]
                    if r.returncode:raise RuntimeError("CLI")
                    if text and not direct:data["stdin"]="ACCEPTED"
                row.update(text=text,exact=clean(text)==clean(expected))
            except Exception as e:
                row.update(error=type(e).__name__,exact=False)
            row["ms"]=round((time.perf_counter()-begin)*1000,1)
            stats["rows"].append(row)
            stats["matches"]=sum(v["exact"] for v in stats["rows"])
            times=[v["ms"] for v in stats["rows"] if "error" not in v]
            if times:stats["median_ms"]=round(statistics.median(times),1)
            print(model,name,row["ms"],row.get("text",row.get("error")),row.get("stderr_tail",""),flush=True)
            save()
            if "error" in row:break
    print([(k,v["matches"],v.get("median_ms")) for k,v in data["results"].items()])
def stdin_check():
    t=sys.modules[__name__]
    n="irina-1.wav";data=t.json.loads(t.OUT.read_text("utf8"))
    checks=[]
    for wav in [(t.FIX/n).read_bytes(),t.audio(n)[2]]:
     args=["-m","ggml-base-q5_1.bin","-l","ru","-t","2","-bs","1","-bo","1","-nf","-nt","-ng","-ac","256","-f","-"]
     r=subprocess.run([str(t.CLI),*args],cwd=t.A,input=wav,capture_output=True,timeout=22)
     v=dict(file=n,bytes=len(wav),args=args,returncode=r.returncode,stdout=r.stdout.decode("utf8","replace").strip(),stderr=[s for s in r.stderr.decode("utf8","replace").splitlines() if 'processing' in s or 'stdin' in s or 'браузер' in s.lower()]);checks.append(v)
     print(v,flush=True)
    data["stdin_check"]=checks;t.OUT.write_text(t.json.dumps(data,ensure_ascii=False,indent=2),"utf8")
if __name__=="__main__":
    try:
        if "--probe" in sys.argv:stdin_check()
        else:main()
    finally:
        if "russian_voice" in sys.modules:
            stt=sys.modules["russian_voice"].stt
            if stt.proc:stt.release(stt.proc)
