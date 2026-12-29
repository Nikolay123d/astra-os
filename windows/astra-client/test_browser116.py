"""Short RC6 command smoke. Isolated profiles and local site fixtures only."""
from pathlib import Path
from unittest.mock import patch
import ctypes
import json
import os
import subprocess
import sys
import tempfile
import time
import test_browser111 as ext
import test_webview111 as embedded

def run(name):
    if name not in ("webview","opera","chrome"):raise ValueError(name)
    k=ctypes.windll.kernel32
    k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
    cases=[
        ("open",""),("site","Gemini"),("site","Gemini"),
        ("ordinal","3","NEEDS_CLARIFICATION"),("new",""),("prev",""),
        ("tab","Gemini"),("siteNew","Gemini"),("site","Gemini","NEEDS_CLARIFICATION"),
        ("close",""),("site","Gemini"),("tab","Astra test"),
        ("tab","Неизвестная","NEEDS_CLARIFICATION"),("ordinal","1"),
        ("search","фильмы ужасов"),("searchNew","современный триллер"),("prev",""),
        ("site","https://example.com/","UNSUPPORTED")]
    if "--quick" in sys.argv:
        cases=cases[:7]+[cases[14],cases[15],cases[16]]
    ext.CASES=embedded.CASES=cases
    ext.OUT=embedded.OUT=Path(__file__).parent/"out"/"smoke116"
    ext.OUT.mkdir(exist_ok=True)
    if name=="webview":
        os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"]="--disable-gpu --disable-background-networking --renderer-process-limit=2"
        read=Path.read_text
        launch=subprocess.run
        def isolated(path,*args,**kwargs):
            data=read(path,*args,**kwargs)
            if path.name=="ChatWindow.cs":data=data.replace("SendCatalog();",";")
            if path.name=="BrowserCommands.cs":
                data=data.replace("https://gemini.google.com/","https://astra-fixture.test/index.html")
            return data
        def link(args,**kwargs):
            if str(args[0]).endswith("csc.exe"):args=[*args,embedded.SRC/"Remote113.cs"]
            try:return launch(args,**kwargs)
            except subprocess.TimeoutExpired:
                data=Path(kwargs["cwd"])/"results.jsonl"
                if data.exists():print(data.read_text("utf8")[-900:])
                raise
        with patch.object(Path,"read_text",isolated),patch.object(subprocess,"run",link):
            return embedded.run_wv()
    server=ext.http.server.ThreadingHTTPServer
    def fixture(*args,**kwargs):
        stub=server(*args,**kwargs)
        ext.b.SITES["Gemini"]=f"http://astra.test:{stub.server_port}/"
        return stub
    real=subprocess.Popen
    trace_path=ext.OUT/(name+"-diagnostics.json")
    events=[]
    processes=[]
    def record(event,**fields):
        events.append(dict(event=event,**fields))
        trace_path.write_text(json.dumps(events,ensure_ascii=False,indent=2),"utf8")
    def own_profile(value):
        profile=Path(value).resolve()
        return (profile.name=="browser-"+name and profile.parent.name.startswith("tmp")
                and profile.parent.parent==Path(tempfile.gettempdir()).resolve())
    def limit(args,*pos,**kw):
        test_profile=isinstance(args,list) and any(str(a).startswith("--user-data-dir=") and
                                                   own_profile(str(a).split("=",1)[1]) for a in args)
        if test_profile:
            args=[*args[:-1],"--renderer-process-limit=2","--disable-gpu","--disable-background-networking",args[-1]]
        elif isinstance(args,list) and any(str(a).startswith("--user-data-dir=") for a in args):
            raise RuntimeError("Only an isolated temporary test profile is allowed")
        child=real(args,*pos,**kw)
        if test_profile:
            processes.append(child)
            record("start",pid=child.pid)
            wait=child.wait
            def finish(timeout=None):
                begin=time.monotonic()
                try:
                    result=wait(15 if timeout==3 else timeout)
                    record("exit",code=result,ms=round((time.monotonic()-begin)*1000))
                    return result
                except subprocess.TimeoutExpired:
                    record("wait-timeout",pid=child.pid,code=child.poll())
                    raise
            child.wait=finish
        return child
    rpc=ext.b.Browser.rpc
    def tracked_rpc(engine,method,session="",**params):
        if engine.p not in processes:raise RuntimeError("Not a test browser")
        def ordinal(tid):
            return engine.owned.index(tid)+1 if tid in engine.owned else 0
        if method=="Browser.close":
            # Private test teardown only. Release still only closes the IPC pipe.
            # Preserve the normal tab-close scenario above; do not throw away
            # any browser-created pages or touch other targets at teardown.
            record("teardown",count=len(results),pid=engine.p.pid)
            engine.deadline=time.monotonic()+10
            if "--raw-close" not in sys.argv:
                for target in engine.tabs():
                    tid=target["targetId"]
                    if tid in engine.owned:engine.rpc("Target.closeTarget",targetId=tid)
                for _ in range(25):
                    if not engine.tabs():break
                    time.sleep(.08)
            record("Browser.close",open=len(engine.tabs()))
        try:
            result=rpc(engine,method,session,**params)
        except Exception as exc:
            record("rpc-error",op=method,reason=type(exc).__name__)
            raise
        if method=="Target.getTargets":
            owned={ordinal(t["targetId"]):"fixture" if t["url"].startswith("http://astra.test:") else "blank" if t["url"]=="about:blank" else "other" for t in result["targetInfos"] if ordinal(t["targetId"])}
            record("targets",step=len(results),owned=owned)
        elif method=="Runtime.evaluate" and params.get("expression")=="document.visibilityState":
            tid=next((tid for tid,sid in engine.sessions.items() if sid==session),"")
            record("visibility",step=len(results),tab=ordinal(tid),state=result["result"].get("value"))
        elif method in ("Target.closeTarget","Target.activateTarget","Browser.close"):
            record(method+"-ack",step=len(results),tab=ordinal(params.get("targetId")))
        return result
    action=ext.b.action
    results=[]
    def trace(home,data):
        then=time.monotonic()
        response=action(home,data)
        if response["state"]!="FAILED" or data["action"]!="next":
            i=len(results)
            op,arg,*state=cases[i]
            row=dict(action=op,arg=arg,state=response["state"],passed=response["state"]==(state[0] if state else "VERIFIED"),ms=round(1000*(time.monotonic()-then)))
            results.append(row)
            (ext.OUT/(name+"-steps.json")).write_text(json.dumps(results,ensure_ascii=False,indent=2),"utf8")
            print(i,op,row["state"],row["ms"],flush=True)
        return response
    with patch.object(ext.http.server,"ThreadingHTTPServer",fixture),patch.dict(ext.b.SITES),patch.object(subprocess,"Popen",limit),patch.object(ext.b,"action",trace),patch.object(ext.b.Browser,"rpc",tracked_rpc):
        return ext.run(name,headed=name=="opera")

if __name__=="__main__":
    sys.exit(0 if run(sys.argv[1]) else 1)
