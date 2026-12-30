"""RC9 Windows. Real temporary Chrome or WebView2, synthetic local HTML. No accounts."""
from pathlib import Path
import ctypes, json, os, shutil, subprocess, sys, tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"out"/"win119"/"browsers"
HTML="""<!doctype html><meta charset=utf-8><title>Astra test</title>
<style>body{height:2400px}button,[role=button]{display:inline-block;padding:10px;background:#a2bbcc}
[role=dialog]{position:fixed;inset:30px auto auto 20px;width:min(460px,90vw);background:#ddd}
.pane{overflow-y:auto;height:180px}.bad{background:#121212;color:white}
#narrow{display:inline-block;position:relative}#cover{position:absolute;inset:0 40%;background:#c95}
</style>
<button id=backdrop onclick="document.body.dataset.bad='background'">Принять все</button>
<section role=dialog aria-modal=true id=modal><div class=pane id=pane>
<p style="height:600px">Cookies. Локальный тест модальной прокрутки</p>
<button onclick="if(event.isTrusted&&!scrollY){modal.remove();backdrop.remove();second.hidden=false}"><span>Принять</span> &nbsp;<span>всё</span></button>
</div></section>
<div role=dialog id=second hidden><button aria-label="Přijmout vše" onclick="if(event.isTrusted){second.remove();badform.hidden=false}">OK</button></div>
<span role=button onclick="if(event.isTrusted)this.setAttribute('aria-expanded','true')"><span aria-label="Все видео"> </span></span>
<span id=narrow><button onclick="if(event.isTrusted)this.setAttribute('aria-pressed','true')">Меню</button><i id=cover></i></span>
<button onmouseenter="this.textContent='Другое действие'">В фокусе</button>
<form method=post id=badform hidden onsubmit="event.preventDefault()"><button class=bad>Принять все</button></form>
<button onclick="if(event.isTrusted)v.play()">Play</button>
<video id=v muted playsinline width=210 height=100></video>
<button onclick="if(event.isTrusted)document.getElementById('human').hidden=false">Проверка</button>
<div id=human class=cf-turnstile hidden>Local test, manual action required</div>
<script>
let c=document.createElement('canvas'),x=c.getContext("2d");setInterval(()=>{x.fillText(Date.now(),10,10)},50);v.srcObject=c.captureStream(15);
if(location.search){modal.remove();second.remove();backdrop.remove()}
</script>"""
def wv(commands):
    import test_webview111 as embedded
    embedded.OUT=OUT
    embedded.CASES=commands
    embedded.HARNESS=embedded.HARNESS.replace('try{message=await Execute111(input[0],input[1],browserGeneration);}',r"""
                try {
                    message=await Execute111(input[0],input[1],browserGeneration);
                    if(input[0]=="search"){
                        if(!page.CoreWebView2.Source.StartsWith("https://astra-fixture.test/search.html?q="))throw new Exception("Google search not verified");
                        message=await Execute111(input[0],input[1],browserGeneration,true);
                        if(!page.CoreWebView2.Source.StartsWith("https://astra-fixture.test/result.html?q="))throw new Exception("Bing search not verified");
                    }
                    if(input[0]=="down"){
                        var measured=await page.CoreWebView2.ExecuteScriptAsync("JSON.stringify([pane.scrollTop,scrollY])");
                        string expected=input[1]=="small"?"[187,0]":"[144,0]";
                        if(measured!="\""+expected+"\"")throw new Exception("Unexpected dialog/document scroll values "+measured);
                    }
                }
    """)
    assert "Unexpected dialog" in embedded.HARNESS
    embedded.HTML=HTML.replace("'/result?next'","'/index.html?next'")
    read,launch=Path.read_text,subprocess.run
    def isolated(path,*args,**kwargs):
        data=read(path,*args,**kwargs)
        if path.name=="ChatWindow.cs":data=data.replace("SendCatalog();",";")
        if path.name=="BrowserCommands.cs":data=data.replace("https://www.bing.com/search?q=","https://astra-fixture.test/result.html?q=")
        return data
    def link(args,**kwargs):
        if str(args[0]).endswith("csc.exe"):
            args=[*args,ROOT/"Remote113.cs"]
        if str(args[0]).endswith("Runner.exe"):
            tmp=Path(kwargs["cwd"])
            source=(tmp/"BrowserCommands.cs").read_text("utf8")
            assert "https://astra-fixture.test/search.html?q=" in source and "https://astra-fixture.test/result.html?q=" in source
            kwargs["timeout"]=105
            kwargs["env"]={**os.environ,"WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS":
                "--disable-background-networking --disable-gpu --renderer-process-limit=2 --disk-cache-size=4194304 --media-cache-size=2097152 --host-resolver-rules=MAP * ~NOTFOUND"}
        return launch(args,**kwargs)
    with patch.object(Path,"read_text",isolated),patch.object(subprocess,"run",link):
        return embedded.run_wv(),OUT/"webview-local.json"

def external(commands,name):
    import test_browser111 as ext
    ext.CASES,ext.HTML,ext.OUT=commands,HTML,OUT
    launch=subprocess.Popen
    def limit(args,*pos,**kw):
        if isinstance(args,list):
            pref="--user-data-dir="
            for arg in args:
                if not str(arg).startswith(pref):continue
                p=Path(arg[len(pref):]).resolve()
                assert p.name=="browser-"+name and p.parent.name.startswith("tmp")
                assert p.parent.parent==Path(tempfile.gettempdir()).resolve()
                flags=["--renderer-process-limit=2","--disable-gpu","--disable-background-networking","--disk-cache-size=4194304"]
                if name=="opera":
                    # Preserve the product command line. Only the local HTTP
                    # fixture's host mapping and proxy exclusion remain.
                    flags=[]
                    args=[s for s in args if not str(s).startswith("--window-size=")]
                    assert args.count("--disable-features=CalculateNativeWinOcclusion")==1
                    assert args.count("--disable-backgrounding-occluded-windows")==1
                args=[*args[:-1],*flags,args[-1]]
                kw["creationflags"]=kw.get("creationflags",0)|subprocess.BELOW_NORMAL_PRIORITY_CLASS
        return launch(args,*pos,**kw)
    rpc=ext.b.Browser.rpc
    offsets=[]
    def local_shutdown(engine,method,session="",**params):
        if method=="Target.activateTarget" and params.get("targetId") in engine.owned:
            bounds=rpc(engine,"Browser.getWindowForTarget",targetId=params["targetId"]).get("bounds",{})
            print("Isolated window",bounds.get("windowState"),"owned tabs",len(engine.owned),flush=True)
        if method=="Browser.close":
            import time
            engine.deadline=time.monotonic()+10
            for tab in engine.tabs():
                if tab["targetId"] in engine.owned:engine.rpc("Target.closeTarget",targetId=tab["targetId"])
            for _ in range(25):
                if not engine.tabs():break
                time.sleep(.08)
        result=rpc(engine,method,session,**params)
        if method=="Runtime.evaluate" and result.get("result",{}).get("value") and isinstance(result["result"]["value"],dict):
            position=result["result"]["value"].get("y")
            if position is not None and '"action": "down"' in params.get("expression",""):
                target=rpc(engine,"Runtime.evaluate",session,expression="[pane.scrollTop,scrollY]",returnByValue=True)
                assert target["result"]["value"]==[position,0]
                offsets.append(position)
        return result
    with patch.object(subprocess,"Popen",limit),patch.object(ext.b.Browser,"rpc",local_shutdown):
        passed=ext.run(name,headed=name=="opera")
        # Opera at fractional DPI reports fractional CSS pixels.
        assert len(offsets)==2 and all(abs(v-y)<1 for v,y in zip(offsets,(144,187))),offsets
        print("Verified dialog offsets",offsets,"document remained at 0")
        return passed,OUT/(name+"-local-"+("window" if name=="opera" else "headless")+".json")

def run(name):
    k=ctypes.windll.kernel32
    k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
    trace=json.loads(subprocess.check_output(["node",ROOT/"test_119_browser.js","--fixture"]))
    commands=[[c["action"],c["arg"],c["expected"]] for c in trace]
    assert commands[1][0:2]==["navigate","https://example.com"]
    commands[1][1]="PAGE"
    assert all(c[0] not in ("site","siteNew") and (c[0]!="navigate" or c[1]=="PAGE") for c in commands)
    free=int(subprocess.check_output(["node","-p","require('node:os').freemem()"]))>>20
    disk=shutil.disk_usage(tempfile.gettempdir()).free>>20
    print("Available RAM / disk MiB",free,disk,flush=True)
    threshold=650 if name=="webview" else 610 if name=="opera" else 550
    for _ in range(10):
        if free>=threshold:break
        import time
        time.sleep(2)
        free=int(subprocess.check_output(["node","-p","require('node:os').freemem()"]))>>20
    if free < threshold or disk < 400:
        raise SystemExit("Insufficient RAM or disk space for isolated browser")
    print("Starting",name,"with",free,"MiB",flush=True)
    OUT.mkdir(exist_ok=True,parents=True)
    assert name in ("chrome","webview","opera")
    success,path=wv(commands) if name=="webview" else external(commands,name)
    result=json.loads(path.read_text("utf8"))
    assert len(result["cases"])==len(commands)
    for entry,source in zip(result["cases"],trace):
        entry["raw"]=source["raw"]
        entry["expected"]=source["expected"]
        assert entry["action"]==source["action"]
    result["scope"]="Parsed RU commands on local fixtures. example.com and search are remapped to local HTML. No live websites or accounts."
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2),"utf8")
    return success and all(c["passed"] for c in result["cases"])

if __name__=="__main__":
    raise SystemExit(0 if run(sys.argv[1]) else 1)
