"""Build only from an explicit allowlist. No local settings, browser caches or user data."""
import hashlib,shutil,sys,os,zipfile,subprocess,re
from pathlib import Path
C=Path(__file__).resolve().parent
os.chdir(C)
A=C.parent
O=C/"out"
L=C/"cache"
site=Path(os.environ["APPDATA"])/"Python/Python314/site-packages"
base=O/"core"
web=base/"web"
def put(path,d):
    d.mkdir(parents=True,exist_ok=True)
    shutil.copy2(path,d/path.name)
def change(path,ops):
    s=path.read_text("utf-8-sig")
    for before,after in ops:
        if before not in s:raise RuntimeError(before)
        s=s.replace(before,after)
    return s
def hashfile(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest().upper()
def check(p,h):
    if hashfile(p)!=h:raise RuntimeError(p.name)
def copylib(name,d):
    shutil.copytree(site/name,d/name,ignore=shutil.ignore_patterns("__pycache__","*.pyc","tests","test","*.pdb","*.lib","*.pyi","*.h","*.exe","*.bat","*.cmd"))
def sources():
    for part in ["core","src"]:
        p=O/part
        if p.exists():shutil.rmtree(p)
        p.mkdir(parents=True)
    web.mkdir()
    check(L/"python.zip","AD4961A479DEDBEB7C7D113253F8DB1B1935586B73C27488712BEEC4F2C894E6")
    with zipfile.ZipFile(L/"python.zip") as z:z.extractall(base/"runtime")
    put(Path(os.environ["SystemRoot"])/"System32/msvcp140.dll",base/"runtime")
    (base/"runtime/python314._pth").write_text("python314.zip\n.\n..\n../vision\n")
    for n in ["PIL","pillow-12.3.0.dist-info"]:copylib(n,base)
    for n in "WebView2Loader.dll Microsoft.Web.WebView2.Core.dll Microsoft.Web.WebView2.WinForms.dll".split():put(A/n,base)
    for n in "THREE-LICENSE.txt WebView2-LICENSE.txt MESHOPT-LICENSE.txt fflate-license.txt".split():put(A/n,base/"licenses")
    for n in "knowledge research provider_health quota_ledger state_map astra_memory free_images capabilities".split():put(A/(n+".py"),base)
    put(C/"client.py",base)
    put(C/"listener.py",base)
    for module in ("preferences.py","local_engine.py","weights.py","memory_store.py","skills_core.py"):put(C/module,base)
    put(C/"voice.py",base)
    for n in ("numpy","numpy.libs","numpy-2.5.0.dist-info"):copylib(n,base)
    for n in ("sherpa_onnx","sherpa_onnx-1.13.8.dist-info","sherpa_onnx_core-1.13.8.dist-info"):
        shutil.copytree(A/"piper-libs"/n,base/n,ignore=shutil.ignore_patterns("__pycache__","*.lib","*.pyc"))
    shutil.copytree(A/"vits-piper-ru_RU-irina-medium",base/"voice")
    (base/"local_qwen.py").write_text(change(A/"local_qwen.py", [('Path.home() / "local-ai"','Path(__file__).resolve().parent / "local-ai"')]),"utf8")
    src=change(A/"expert_api.py",[
      ('if not (public_request(line,kind,short) if evidence else eligible(line,kind,short)):return None','if kind!="client" and not (public_request(line,kind,short) if evidence else eligible(line,kind,short)):return None'),
      ('        next_start=0\n        attempted=False','        if kind=="client":\n            remaining=self.client_order()\n            for slot in remaining:settings[slot]=settings[credential(slot)]\n        next_start=0\n        attempted=False'),
      ('simple=profile_for(line,kind) in ("fast_qa","short_cmd") and not deep','simple=profile_for(line,kind) in ("fast_qa","short_cmd") and not deep or kind=="client" and len(line)<330 and not HARD.search(line)'),
      ('"max_tokens":240 if probe else 640','"max_tokens":240 if probe else 1024'),
      ('body["max_tokens"]=96','body["max_tokens"]=240 if probe else 96')])
    src=src[:src.index("        remaining=self.order(simple)")]+"        remaining=self.order(simple)\n"+src[src.index('        if kind=="client":'):]
    (base/"expert_api.py").write_text(src,"utf8")
    for p in (C/"web").glob("*"):put(p,web)
    put(A/"browser_intent.js",web)
    for f in "astra.glb three.module.js GLTFLoader.js FBXLoader.js NURBSCurve.js NURBSUtils.js fflate.module.js BufferGeometryUtils.js meshopt_decoder.module.js overlay.css overlay.js astra_gideon_3d_overlay.html".split():put(A/f,web)
    (web/"avatar.js").write_text(change(A/"avatar.js",[("await (await fetch('/avatar-files')).json()","{model:'astra.glb',clips:[]}")]),"utf8")
    (web/"overlay.css").write_text((web/"overlay.css").read_text("utf8").replace("astra.png","logo.png")+"\nhtml:has(body.embedded){color-scheme:dark}body.embedded #patrol{display:none}body.embedded{pointer-events:none}","utf8")
    (web/"overlay.js").write_text((web/"overlay.js").read_text("utf8").replace("const stage=", "if(parent!==window) document.body.classList.add('embedded');\nconst stage=").replace("bridge=window.chrome?.webview","bridge=parent===window?window.chrome?.webview:null").replace("bridge?.addEventListener('message',e=>{","(bridge||window).addEventListener('message',e=>{ if(!bridge && e.source!==parent)return;"),"utf8")
    put(C/"logo.png",web)
    put(C/"Astra.ico",base)
    files=[]
    for f in "ChatWindow.cs AstraDesk.cs Programs.cs WindowControl.cs VisualActions.cs DesktopShot.cs".split():
        ops=[]
        if f in ("ChatWindow.cs","AstraDesk.cs","Programs.cs"):ops+=[('"AgentChat"','"AstraOS"')]
        if f=="ChatWindow.cs":
            ops+=[('var core = chat.CoreWebView2;', 'var core = chat.CoreWebView2; Map(core);'),
                  ('if(cmd=="bot-stop")','if(ClientCommand(cmd,value))return;\n            if(cmd=="bot-stop")'),
                  ("Чат агентов · Программы и игры","Astra OS"),("Чат агентов","Astra OS")]
        if f=="AstraDesk.cs":
            ops+=[('Text="Астра · Голограмма";','Text="Astra OS · Голограмма";'),
                  ('sprite.Talk=delegate{show();Notify("desk-talk","1");};','sprite.Talk=delegate{Notify("desk-talk","1");};')]
            ops+=[('var url=origin+"astra_gideon_3d_overlay.html";','ChatWindow.MapSprite(core);var url=origin+"astra_gideon_3d_overlay.html";'),
                  ('sprite.Status=delegate(string status){','sprite.Status=delegate(string status){SyncSprite();'),
                  ('sprite.KeepAbove();RememberBrowser();','sprite.KeepAbove();if(full)RememberBrowser();'),
                  ('if(started)return;started=true;', 'if(started)return;started=true;'),
                  ('Show();\n            await view.EnsureCoreWebView2Async(env);','await view.EnsureCoreWebView2Async(env);'),
                  ('var url=origin+"astra_gideon_3d_overlay.html";','var url="https://astra.local/astra_gideon_3d_overlay.html";')]
        dest=O/"src"/f
        dest.write_text(change(A/f,ops),"utf8")
        files.append(str(dest))
    d=Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319")
    refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
    refs+=[str(d/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
    refs+=[str(base/("Microsoft.Web.WebView2."+x)) for x in ("Core","WinForms")]
    subprocess.run([d/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/target:winexe","/win32icon:Astra.ico","/out:"+str(base/"AstraOS.exe"),*["/r:"+n+".dll" for n in refs],"Client.cs","BrowserCommands.cs",*files],check=True)
    subprocess.run([base/"runtime/python.exe","-B","-c","import client,ssl,sqlite3,PIL.Image;print('Astra core OK')"],cwd=base,check=True)
def components():
    chess=O/"chess"
    for p in ("chess","vision","local","tools"):
        if (O/p).exists():shutil.rmtree(O/p)
    lib=chess/"chess_lib"
    lib.mkdir(parents=True)
    for p in ("chess","chess-1.11.2.dist-info"):shutil.copytree(A/"chess_lib"/p,lib/p,ignore=shutil.ignore_patterns("__pycache__"))
    for p in ("stockfish-17.1-lite-single-03e3232.js","stockfish-17.1-lite-single-03e3232.wasm","Copying.txt"):put(A/"chess_lib"/p,lib)
    put(Path(r"C:\Program Files\nodejs\node.exe"),lib)
    put(L/"node-license.txt",lib)
    (chess/"chess_tools.py").write_text(change(A/"chess_tools.py",[('shutil.which("node")','str(LIB/"node.exe")')]),"utf8")
    vision=O/"vision/vision"
    vision.mkdir(parents=True)
    for n in ("cv2","opencv_python_headless-5.0.0.93.dist-info"):copylib(n,vision)
    for n in ["carwin-ui.onnx","screen_elements.py"]:put(A/n,vision)
    local=O/"local/local-ai"
    src=Path.home()/"local-ai"
    for p in (src/"llama.cpp").glob("*.dll"):
        if p.name.startswith("ggml-cpu") or p.name in "ggml.dll ggml-base.dll libomp140.x86_64.dll llama-common.dll llama-server-impl.dll llama.dll mtmd.dll".split():put(p,local/"llama.cpp")
    put(src/"llama.cpp/llama-server.exe",local/"llama.cpp")
    for libname in ["msvcp140.dll","vcruntime140.dll","vcruntime140_1.dll"]:
        put(Path(os.environ["SystemRoot"])/"System32"/libname,local/"llama.cpp")
    put(L/"llama-license.txt",local)
    gguf=src/"models/Qwen3.5-2B-Q4_K_M.gguf"
    check(gguf,"AAF42C8B7C3CAB2BF3D69C355048D4A0EE9973D48F16C731C0520EE914699223")
    put(gguf,local/"models")
    put(C/"tools.py",O/"tools/tools")
if __name__=="__main__":
    if "components" in sys.argv:components()
    else:sources()
