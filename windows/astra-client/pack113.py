"""Assemble the pinned Windows desktop distribution. Never read a live profile."""
from prepare import C,A,Path,hashfile,shutil,subprocess,sys,zipfile,put,check,os
import hashlib,io
import public_scene
O=C/"out/win113"
O.mkdir(parents=True,exist_ok=True)
stage=O/"release"
D=Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319")
dist=C/"dist";dist.mkdir(exist_ok=True)
chess=dist/"AstraOS-1.1.0-Chess.zip"
setup=dist/"AstraOS-1.1.1-rc3-Windows-x64.exe"
bootstrap=C/"cache/bootstrap.exe"
sources=C/"out/win110/src"
cs=["AstraDesk.cs","ChatWindow.cs","DesktopShot.cs","Programs.cs","VisualActions.cs","WindowControl.cs"]
py="client.py research113.py planner112.py local_engine.py skills_core.py voice.py browser111.py weights.py preferences.py memory_store.py listener.py".split()
def stage_files():
    # The vendor archive contains the unchanged runtime, dependencies and shared modules only.
    path=C/"out/win110/core.zip"
    with zipfile.ZipFile(path) as z:
        for i in z.infolist():
            if i.filename in ["AstraOS.exe","voice.py",*py] or i.filename.startswith("web/"):continue
            if not (stage/i.filename).exists():z.extract(i,stage)
    for n in py:put(C/n,stage)
    if (C/"shared").is_dir():
        for n in "astra_memory capabilities expert_api knowledge local_qwen provider_health quota_ledger research state_map".split():
            put(C/"shared"/(n+".py"),stage)
    put(C/"tools.py",stage/"tools")
    web=stage/"web"
    for f in (C/"out/win110/core/web").glob("*"):
        if f.is_file() and f.name not in ("astra.glb","app.js","index.html","app.css"):put(f,web)
    for f in (C/"web").glob("*"):
        if f.suffix in [".html",".js",".css",".png"]:put(f,web)
    public_scene.prepare(web)
    from scene111 import fix
    fix(web)
    from scene113 import enhance
    enhance(web)
    for f in web.glob("*.js"):
        if (C/"web"/f.name).exists():subprocess.run(["node","--check",str(f)],check=True)
    if not (stage/"speech/v5_5_ru.pt").is_file():
        import voice_pack
        voice_pack.bundle(stage)
    check(stage/"speech/v5_5_ru.pt","50081637B602126EE06CB3BC8A744D25651D2DA149EE8864B9A379BFDD934437")
    (stage/"runtime/python314._pth").write_text("python314.zip\n.\n..\n../vision\n","ascii")
    (stage/"client.py").write_text((C/"client.py").read_text("utf8").replace("import numpy, _winapi","import _winapi"),"utf8")
    (stage/"version.txt").write_text("1.1.1-rc3\n","utf8")
    refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
    refs+=[str(D/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
    refs+=[str(stage/("Microsoft.Web.WebView2."+x)) for x in ("Core","WinForms")]
    subprocess.run([D/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/target:winexe","/win32icon:Astra.ico","/out:"+str(stage/"AstraOS.exe"),*["/r:"+n+".dll" for n in refs],"Client.cs","BrowserCommands.cs","Remote113.cs",*[sources/n for n in cs]],check=True)
    subprocess.run([stage/"runtime/python.exe","-B","-c","import client,voice,listener,browser111;assert voice.settings({})['installed'];print('runtime OK')"],cwd=stage,check=True)
    if not (stage/"speech/kseniya-prompts.zip").exists():
        subprocess.run([stage/"runtime/python.exe","-B","-X","utf8","-c","exec(open('../../../prompts111.py',encoding='utf8').read())"],cwd=stage,check=True)
    if not (stage/"speech/guide112.zip").exists():
        subprocess.run([stage/"runtime/python.exe","-B","-X","utf8","-c","exec(open('../../../prompts112.py',encoding='utf8').read())"],cwd=stage,check=True)
    subprocess.run([stage/"runtime/python.exe","-B","-c","import voice, planner112; assert all(voice.prompt(t,'kseniya') for t in voice.GUIDE)"],cwd=stage,check=True)
def pack():
    check(chess,"6D333556F9FF5194B1BFF253016EF524818F33620902C27E6CE3D570C3433D38")
    check(bootstrap,"63E5BF691A7EF836950A28AB98DCA63A0572BDADABE15A69588E61CF7F1812A1")
    rows=[]
    with zipfile.ZipFile(O/"core.zip","w",zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(stage.rglob("*")):
            if not f.is_file() or "__pycache__" in f.parts:continue
            n=f.relative_to(stage).as_posix()
            if n.startswith("test_") or n=="numpy" or n.startswith(("chess_lib/","numpy/","numpy.libs/","numpy-","onnxruntime/")):continue
            if f.suffix.lower() in (".dpapi",".jsonl",".sqlite3",".log",".env",".bak",".lnk",".pgn",".pyc",".gguf",".wav"):raise ValueError(n)
            if f.suffix==".glb" and n!="web/astra.glb":raise ValueError(n)
            rows.append(f"core\t{hashfile(f)}\t{f.stat().st_size}\t{n}\n")
            z.write(f,n)
    with zipfile.ZipFile(chess) as z:
        for f in z.infolist():
            if f.is_dir():continue
            with z.open(f) as stream:h=hashlib.file_digest(stream,"sha256").hexdigest().upper()
            rows.append(f"chess\t{h}\t{f.file_size}\t{f.filename}\n")
    (O/"manifest.tsv").write_text("".join(rows),"utf8",newline="\n")
def installer():
    items=dict(core=O/"core.zip",chess=chess,webview=bootstrap)
    code=['new Blob("%s",%sL,"%s")'%(n,0 if n=="chess" else f.stat().st_size,hashfile(f)) for n,f in items.items()]
    (O/"setup.cs").write_text((C/"Setup.cs").read_text("utf8")+"\npartial class Setup{static Blob[] parts={"+",".join(code)+"};}","utf8")
    stub=O/"setup.exe"
    resources=["/resource:web/aurora.png,hero.png","/resource:web/orbit.png,orbit.png","/resource:logo.png,portrait.png","/resource:"+str(O/"manifest.tsv")+",manifest.tsv"]
    if (O/"music.wav").is_file():resources.append("/resource:"+str(O/"music.wav")+",music.wav")
    subprocess.run([D/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/target:winexe","/win32icon:Astra.ico","/out:"+str(stub),*resources,*["/r:"+n+".dll" for n in ("System.Drawing","System.Windows.Forms","System.IO.Compression","System.IO.Compression.FileSystem","System.Core","Microsoft.CSharp")],str(O/"setup.cs")],check=True)
    with setup.open("wb") as out:
        for f in (stub,items["core"],bootstrap):
            with f.open("rb") as stream:shutil.copyfileobj(stream,out,2**20)
    val=hashfile(setup)
    setup.with_suffix(".exe.sha256").write_text(val.lower()+"  "+setup.name+"\n",encoding="ascii",newline="\n")
    print(setup.name,setup.stat().st_size,val)
if __name__=="__main__":
    if "--stage" in sys.argv:stage_files()
    if "--pack" in sys.argv:pack()
    if "--setup" in sys.argv:installer()
