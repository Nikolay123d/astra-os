"""RC12.7: run the real WebView2 command host against local movie fixtures.

Run with --webview on Windows. The search response and sites are test pages.
Use VP8 WebM with a moving test pattern, not a simulated video element.
"""
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"out"/"win127"/"browser"
CHAIN="Открой встроенный браузер, найди фильмы ужасов, прокрути ниже, открой ссылку «Тёмная ночь», нажми Play и включи полный экран"
HTML="""<!doctype html><meta charset=utf-8><title>Страница поиска</title>
<style>body{margin:0} iframe,video{width:480px;height:270px;display:block;margin:auto}</style>
<p>Обзор. Тёмная ночь упоминается здесь, но это не ссылка.</p>
<div style="height:1300px"></div>
<div data-text-ad><a href="/ad"><h3>Тёмная ночь</h3></a></div>
<a href="/result.html"><h3>Тёмная ночь (1974)</h3></a>
<a href="/result.html?frame"><h3>Ночная смена</h3></a>
<a href="/result.html?1">Двойник</a><a href="/result.html?2">Двойник</a>
<script>
if(location.pathname==="/result.html"){
 document.body.innerHTML='<div style="height:1600px"></div>';
 if(location.search==="?frame"||location.search==="?protected"||location.search==="?double"){
  const f=document.createElement("iframe");f.allowFullscreen=true;
  f.src="/inner.html";
  if(location.search==="?protected")f.setAttribute("sandbox","");
  document.body.appendChild(f);
  if(location.search==="?double")document.body.appendChild(f.cloneNode());
 }else if(location.search==="?challenge")document.body.innerHTML='<div id="captcha">Контроль доступа</div>';
 else if(location.search==="?broken")document.body.innerHTML='<video muted src="invalid.webm"></video>';
 else document.body.innerHTML+='<video src="sample.webm" muted playsinline loop preload="auto"></video>';
}
</script>"""

CHECK=r"""
                try{
                    message=await Execute111(input[0],input[1],browserGeneration);
                    var core=page.CoreWebView2;
                    if(input.Length<3){
                      if(input[0]=="link"&&!core.Source.EndsWith(input[1]=="Тёмная ночь"?"/result.html":"/result.html?frame"))
                        throw new Exception("Wrong link");
                      if(input[0]=="down"&&await core.ExecuteScriptAsync("scrollY>0")!="true")
                        throw new Exception("Not scrolled");
                      if(input[0]=="play"||input[0]=="fullscreen"||input[0]=="pause"||input[0]=="down"&&input[1]=="player"){
                        string test=@"(()=>{const frame=document.querySelector('iframe'),d=frame?frame.contentDocument:document,v=d.querySelector('video');
                         if(!v||scrollY<=0||v.videoWidth!==320)return false;
                         const onscreen=(frame||v).getBoundingClientRect();
                         if(onscreen.bottom<=0||onscreen.top>=innerHeight)return false;";
                        if(input[0]=="play")test+="return !v.paused&&v.readyState>=2&&v.currentTime>0;";
                        if(input[0]=="fullscreen")test+="return d.fullscreenElement===v&&(!frame||document.fullscreenElement===frame)&&!v.paused&&v.currentTime>0;";
                        if(input[0]=="pause"||input[0]=="down")test+="return v.paused;";
                        if(await core.ExecuteScriptAsync(test+"})()")!="true")throw new Exception("Media verification failed");
                      }
                    }
                }
"""

CHECK_PUBLIC=r"""
                try{
                    message=await Execute111(input[0],input[1],browserGeneration);
                    if(input[0]=="search"){
                       var core=page.CoreWebView2;
                       await Task.Delay(400);
                       await Dom111(core,"inspect","",browserGeneration);
                       var count=await core.ExecuteScriptAsync("Array.from(document.querySelectorAll('a[href] h3, h2 a[href]')).filter(e=>e.getClientRects().length&&e.innerText.trim()&&!e.closest('[data-text-ad],[data-ta-slot],[data-ad-slot]')).length");
                       int n;
                       if(!int.TryParse(count,out n)||n<1)throw new BrowserError("Нет подтверждённых видимых результатов.");
                       message="Видимых заголовков ссылок: "+n;
                    }
                }
"""

def webview(public=False):
    import test_webview111 as w
    status=(ctypes.c_ulonglong*8)()
    status[0]=ctypes.sizeof(status)
    for _ in range(35):
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):raise OSError("RAM unavailable")
        free=status[2]>>20
        if free>=690:break
        time.sleep(1)
    disk=shutil.disk_usage(tempfile.gettempdir()).free>>20
    print("Available RAM / disk MiB",free,disk,flush=True)
    if free<690 or disk<300:raise SystemExit("Insufficient RAM or disk space for isolated WebView2")
    if ROOT.drive.upper()!="C:" or Path(tempfile.gettempdir()).drive.upper()!="C:":raise SystemExit("Requires C:")
    cmd="const a=require('./web/intent111.js');process.stdout.write(JSON.stringify(a.parse(JSON.parse(require('fs').readFileSync(0,'utf-8'))).steps));"
    seq=json.loads(subprocess.check_output(["node","-e",cmd],input=json.dumps(CHAIN).encode(),cwd=ROOT))
    cases=[[s["action"],"afterPlay121" if s["action"]=="fullscreen" else s.get("arg","")] for s in seq]
    assert [s[0] for s in cases]==["open","search","down","link","play","fullscreen"]
    assert all(s["browser"]=="webview" for s in seq)
    page="https://astra-fixture.test/result.html?"
    w.OUT,w.HTML=OUT,HTML
    OUT.mkdir(exist_ok=True,parents=True)
    w.CASES=cases+[
        ["exitfull",""],["pause",""],["navigate","PAGE"],["link","Ночная смена"],
        ["down","player"],["play",""],["fullscreen","afterPlay121"],["exitfull",""],["pause",""],
        ["navigate","PAGE"],["link","Двойник","NEEDS_CLARIFICATION"],["link","Другой фильм","FAILED"],
        ["navigate",page+"double"],["play","","NEEDS_CLARIFICATION"],
        ["navigate",page+"protected"],["play","","PERMISSION_REQUIRED"],
        ["navigate",page+"broken"],["play","","UNSUPPORTED"],
        ["navigate",page+"challenge","PERMISSION_REQUIRED"]]
    w.PUBLIC=cases[:2]
    check=CHECK_PUBLIC if public else CHECK
    w.HARNESS=w.HARNESS.replace("try{message=await Execute111(input[0],input[1],browserGeneration);}",check)
    assert check in w.HARNESS
    read,launch=Path.read_text,subprocess.run
    def isolated(path,*args,**kw):
        txt=read(path,*args,**kw)
        if path.name=="ChatWindow.cs":txt=txt.replace("SendCatalog();",";")
        return txt
    def run(args,**kw):
        if str(args[0]).endswith("csc.exe"):args=[*args,ROOT/"Remote113.cs",ROOT/"NativeButton125.cs"]
        if str(args[0]).endswith("Runner.exe"):
            tmp=Path(kw["cwd"])
            if public:
                assert w.PUBLIC==[["open",""],["search","фильмы ужасов"]]
                kw["env"]={**os.environ,"WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS":
                    "--disable-background-networking --disable-gpu --renderer-process-limit=2 --disk-cache-size=4194304 --media-cache-size=2097152"}
                return launch(args,**kw)
            assert 'https://astra-fixture.test/search.html?q=' in (tmp/"BrowserCommands.cs").read_text("utf8")
            inner='<style>body{margin:0}</style><video width="480" height="270" src="sample.webm" muted playsinline loop preload="auto"></video>'
            (tmp/"fixture/inner.html").write_text(inner,"utf8")
            (tmp/"fixture/invalid.webm").write_bytes(b"not media")
            launch(["ffmpeg","-v","error","-nostdin","-f","lavfi","-i","testsrc2=size=320x180:rate=15","-t","6",
                    "-c:v","libvpx","-deadline","realtime","-threads","1","-an",tmp/"fixture/sample.webm"],cwd=tmp,check=True)
            kw["env"]={**os.environ,"WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS":
                "--disable-background-networking --disable-gpu --renderer-process-limit=2 --disk-cache-size=4194304 --media-cache-size=2097152 --host-resolver-rules=MAP * ~NOTFOUND"}
        return launch(args,**kw)
    with patch.object(Path,"read_text",isolated),patch.object(subprocess,"run",run):
        ok=w.run_wv(public=public)
    report=OUT/("webview-public.json" if public else "webview-local.json")
    data=json.loads(report.read_text("utf8"))
    assert len(data["cases"])==len(w.PUBLIC if public else w.CASES)
    if public:data.update(command="фильмы ужасов",scope="Public Google search only, isolated profile. No sign-in, clicking or playback.")
    else:data.update(command=CHAIN,scope="Local fixture. Search response simulated. Real VP8 WebM, native WebView2 and same-origin iframe. No accounts or external sites.")
    report.write_text(json.dumps(data,ensure_ascii=False,indent=2),"utf8")
    return ok

if __name__=="__main__":
    if "--webview" not in sys.argv:raise SystemExit("Supply --webview for the isolated Windows test")
    raise SystemExit(0 if webview("--public" in sys.argv) else 1)
