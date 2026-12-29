"""Isolated Windows setup tests. Never install to the real app or desktop."""
from pathlib import Path
import hashlib,shutil,os,zipfile,subprocess,sys,http.server,threading,time
C=Path(__file__).resolve().parent
transactions="--transactions" in sys.argv
O=C/"out"/("setup113net" if "--network" in sys.argv else "setup113tx" if transactions else "setup113")
O.mkdir(parents=True,exist_ok=True)
old=C/"dist"/"AstraOS-1.1.0-Windows-x64.exe"
chess=C/"dist"/"AstraOS-1.1.0-Chess.zip"
core=C/"out"/"win110"/"core.zip"
web=C/"cache"/"bootstrap.exe"
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest().upper()
def check(exe,*args):
    env={**os.environ,"TEMP":str(O),"TMP":str(O)}
    def run():return subprocess.run([exe,*args],cwd=O,env=env,timeout=2400).returncode
    if "--qa" not in args:return run()
    seen=[]
    class Fixture(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.headers.get("Range"))
            if len(seen)==1:
                self.send_error(503)
                return
            start,total=1048576,chess.stat().st_size
            self.send_response(206)
            self.send_header("Content-Range",f"bytes {start}-{total-1}/{total}")
            self.send_header("Content-Length",str(total-start))
            self.end_headers()
            with chess.open("rb") as f:
                f.seek(start)
                # Put actual elapsed time between chunks so the installer can measure
                # throughput and ETA without a clock stub or timing a cached transfer.
                for _ in range(4):
                    self.wfile.write(f.read(24576))
                    self.wfile.flush()
                    time.sleep(.42)
                shutil.copyfileobj(f,self.wfile,1024*1024)
    with http.server.ThreadingHTTPServer(("127.0.0.1",0),Fixture) as server:
        env["SETUP_QA_URL"]="http://127.0.0.1:%s/chess"%server.server_port
        if "--network" in sys.argv:env["SETUP_QA_NET_ONLY"]="1"
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            rc=run()
            if rc==0:assert seen==["bytes=1048576-"]*2,seen
            return rc
        finally:server.shutdown()
if "--baseline" in sys.argv:
    seed=O/"old"
    seed.mkdir(exist_ok=True)
    file=seed/old.name
    shutil.copyfile(old,file)
    (seed/chess.name).write_bytes(b"broken fixture")
    rc=check(file,"--verify")
    error=Path(str(file)+".failure.txt").read_text("utf8")
    print("Old --verify",rc,error.splitlines()[0])
    assert rc==2 and "SHA-256" in error
    source=(C/"out/win110/setup.cs").read_text("utf8")
    print("Old, WebClient download without resume", "client.DownloadFile" in source,
         "free-space check", "AvailableFreeSpace" in source,"progress bar","ProgressBar" in source)
    print("old sha256",sha(old))
    sys.exit(0)
f=O/"test.exe"
if "--real" in sys.argv:
    f=Path(sys.argv[sys.argv.index("--real")+1]).resolve()
else:
    if transactions:
        # Isolated file transactions only. The full QA test exercises the runtime.
        with zipfile.ZipFile(core) as src,zipfile.ZipFile(O/"core.zip","w") as dst:
            for name in ("AstraOS.exe","Astra.ico"):dst.writestr(name,src.read(name))
        with zipfile.ZipFile(chess) as src,zipfile.ZipFile(O/"module.zip","w") as dst:
            dst.writestr("OperaBoard.exe",src.read("OperaBoard.exe"))
            dst.writestr("fixture.bin",bytes(1200000))
        core,chess=O/"core.zip",O/"module.zip"
    lines=[]
    for src,kind in ((core,"core"),(chess,"chess")):
        with zipfile.ZipFile(src) as z:
            for info in z.infolist():
                lines.append("\t".join((kind,hashlib.sha256(z.read(info)).hexdigest(),str(info.file_size),info.filename)))
    (O/"manifest.tsv").write_text("\n".join(lines)+"\n","utf8")
    if "--network" in sys.argv:core=O/"manifest.tsv"
    code=','.join('new Blob("%s",%sL,"%s")'%(n,p.stat().st_size if n!="chess" else 0,sha(p)) for n,p in [("core",core),("chess",chess),("webview",web)])
    template=(C/"Setup.cs").read_text("utf8")
    if transactions:
        template=template.replace('Smoke(stage,work,withChess);','').replace('fresh install and Python imports','reduced file transaction only, Python imports not executed')
    (O/"test.cs").write_text(template+"\npartial class Setup{static Blob[] parts={"+code+"};}","utf8")
    compiler=Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
    stub=O/"stub.exe"
    resources={"manifest.tsv":O/"manifest.tsv","hero.png":C/"web/aurora.png",
               "orbit.png":C/"web/orbit.png","portrait.png":C/"logo.png"}
    wave=C/"out"/"win113"/"music.wav"
    if wave.exists():resources["music.wav"]=wave
    subprocess.run([compiler,"/nologo","/optimize+","/codepage:65001","/platform:x64","/target:winexe","/define:SETUP_QA","/win32icon:Astra.ico","/out:"+str(stub),*["/r:"+n+".dll" for n in ("System.Drawing","System.Windows.Forms","System.IO.Compression","System.IO.Compression.FileSystem","System.Core","Microsoft.CSharp")],*["/resource:"+str(p)+","+n for n,p in resources.items()],str(O/"test.cs")],cwd=C,check=True)
    with f.open("wb") as w:
        for path in (stub,core,web):
            with path.open("rb") as r:shutil.copyfileobj(r,w,1024*1024)
    shutil.copyfile(chess,O/"AstraOS-1.1.0-Chess.zip")
if "--build" not in sys.argv:
    cmd="--verify" if "--real" in sys.argv else "--qa"
    result=check(f,cmd)
    print(cmd,result)
    if cmd=="--qa" and (O/"qa.txt").exists():print((O/"qa.txt").read_text("utf8"))
    if result!=0:
        fail=Path(str(f)+".failure.txt")
        if fail.exists():print(fail.read_text("utf8"))
        raise SystemExit(result)
