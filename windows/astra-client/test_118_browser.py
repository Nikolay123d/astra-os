"""RC8 Windows. Real temporary Chrome or WebView2, synthetic local HTML. No accounts."""
from pathlib import Path
import ctypes, json, os, shutil, subprocess, sys, tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"out"/"smoke118"
HTML="""<!doctype html><meta charset=utf-8><title>Astra test</title>
<style>body{height:2400px}button,[role=button]{display:inline-block;padding:8px;background:#a2bbcc}#film{background:#121212;color:white;position:absolute;top:2010px}#mask{position:absolute;inset:0;background:#ccc}</style>
<button onclick="if(event.isTrusted)setTimeout(()=>this.remove(),120)">Accept all cookies</button>
<span role=button aria-label="Меню" onclick="if(event.isTrusted)this.setAttribute('aria-expanded','true')">...</span>
<span id=caption>Подборка</span><button aria-labelledby=caption onclick="if(event.isTrusted)this.disabled=true">+</button>
<button onclick="if(event.isTrusted)this.textContent='Готово'">Поиск</button>
<button>Повтор</button><button>Повтор</button><button disabled>Выключено</button>
<span style="position:relative;display:inline-block"><button>Закрыто</button><span id=mask></span></span>
<button>Заказать</button><button onclick="document.title='unrelated'">Пусто</button>
<a href="/result">Каталог</a>
<button id=film onclick="if(event.isTrusted)this.setAttribute('aria-pressed',this.getAttribute('aria-pressed')!=='true')">Кино</button>
<button onclick="if(event.isTrusted)location.href='/result?next'">Переход</button>
<button onclick="if(event.isTrusted)v.play()">Play</button>
<video id=v muted playsinline width=210 height=100></video>
<span id=tick></span>
<script>let c=document.createElement('canvas'),x=c.getContext("2d");setInterval(()=>{tick.textContent=Date.now();x.fillText(Date.now(),10,10)},50);v.srcObject=c.captureStream(15)</script>"""

def wv(commands):
    import test_webview111 as embedded
    embedded.OUT=OUT
    embedded.CASES=commands
    embedded.HTML=HTML.replace("'/result?next'","'/index.html?next'")
    read,launch=Path.read_text,subprocess.run
    def isolated(path,*args,**kwargs):
        data=read(path,*args,**kwargs)
        if path.name=="ChatWindow.cs":data=data.replace("SendCatalog();",";")
        return data
    def link(args,**kwargs):
        if str(args[0]).endswith("csc.exe"):
            args=[*args,ROOT/"Remote113.cs"]
        if str(args[0]).endswith("Runner.exe"):
            tmp=Path(kwargs["cwd"])
            assert "https://astra-fixture.test/search.html?q=" in (tmp/"BrowserCommands.cs").read_text("utf8")
            kwargs["timeout"]=105
            kwargs["env"]={**os.environ,"WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS":
                "--disable-background-networking --disable-gpu --renderer-process-limit=2 --disk-cache-size=4194304 --media-cache-size=2097152 --host-resolver-rules=MAP * ~NOTFOUND"}
        return launch(args,**kwargs)
    with patch.object(Path,"read_text",isolated),patch.object(subprocess,"run",link):
        return embedded.run_wv(),OUT/"webview-local.json"

def chrome(commands):
    import test_browser111 as ext
    ext.CASES,ext.HTML,ext.OUT=commands,HTML,OUT
    launch=subprocess.Popen
    def limit(args,*pos,**kw):
        if isinstance(args,list):
            pref="--user-data-dir="
            for arg in args:
                if not str(arg).startswith(pref):continue
                p=Path(arg[len(pref):]).resolve()
                assert p.name=="browser-chrome" and p.parent.name.startswith("tmp")
                assert p.parent.parent==Path(tempfile.gettempdir()).resolve()
                flags=["--renderer-process-limit=2","--disable-gpu","--disable-background-networking","--disk-cache-size=4194304"]
                args=[*args[:-1],*flags,args[-1]]
                kw["creationflags"]=kw.get("creationflags",0)|subprocess.BELOW_NORMAL_PRIORITY_CLASS
        return launch(args,*pos,**kw)
    with patch.object(subprocess,"Popen",limit):
        return ext.run("chrome"),OUT/"chrome-local-headless.json"

def run(name):
    k=ctypes.windll.kernel32
    k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
    trace=json.loads(subprocess.check_output(["node",ROOT/"test_118_browser.js","--fixture"]))
    commands=[[c["action"],c["arg"],c["expected"]] for c in trace]
    assert commands[1][0:2]==["navigate","https://example.com"]
    commands[1][1]="PAGE"
    assert all(c[0] not in ("site","siteNew") and (c[0]!="navigate" or c[1]=="PAGE") for c in commands)
    free=int(subprocess.check_output(["node","-p","require('node:os').freemem()"]))>>20
    disk=shutil.disk_usage(tempfile.gettempdir()).free>>20
    print("Available RAM / disk MiB",free,disk,flush=True)
    if free < (650 if name=="webview" else 550) or disk < 400:
        raise SystemExit("Insufficient RAM or disk space for isolated browser")
    OUT.mkdir(exist_ok=True)
    success,path={"chrome":chrome,"webview":wv}[name](commands)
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
