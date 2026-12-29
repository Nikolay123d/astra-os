"""Offline test fixture. No user windows, cookies or production port. Use --public separately."""
import argparse, contextlib, http.server, json, os, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
from unittest.mock import patch
import browser111 as b
OUT=Path(__file__).parent/"out"/"recovery111"
OUT.mkdir(exist_ok=True,parents=True)
HTML="""<!doctype html><meta charset=utf-8><title>Astra test</title>
<style>body{height:2400px}button{background:#aaa}#blue{background:#2375eb}</style>
<h1>Тестовая страница</h1><input type="search" aria-label="Поиск">
<button onclick="this.textContent='Готово'">Поиск</button>
<button id="blue" onclick="this.textContent='Сработало'">Цвет</button>
<button>Два</button><button>Два</button><button>Оплатить</button>
<p>Скачать</p><a data-result href="/result">Тестовый результат</a>
<video id="v" muted playsinline width=210 height=100></video>
<script>let c=document.createElement('canvas'),x=c.getContext("2d");setInterval(()=>{x.fillText(Date.now(),10,10)},50);v.srcObject=c.captureStream(15);v.play()</script>"""
class Server(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        raw=HTML.replace("Astra test","Astra result" if "/result" in self.path else "Astra test").encode()
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(raw)))
        self.end_headers();self.wfile.write(raw)

CASES=[
    ("open",""),("new",""),("prev",""),("next",""),("close",""),
    ("navigate","PAGE"),("focus",""),("type","фильмы ужасов"),("find","Скачать"),
    ("click","Поиск"),("color","blue"),("click","Два","NEEDS_CLARIFICATION"),
    ("click","Оплатить","PERMISSION_REQUIRED"),("click","Missing","FAILED"),
    ("down",""),("up","small"),("bottom",""),("top",""),
    ("pause",""),("play",""),("volume","70"),("louder",""),("softer",""),
    ("mute",""),("unmute",""),("fullscreen",""),("exitfull",""),("pause",""),
    ("new",""),("video",""),("play",""),("refresh",""),("result","1"),
    ("back",""),("forward",""),("resultNew","1"),("close",""),
    ("search","фильмы ужасов"),("searchNew","погода в Праге"),("prev",""),
    ("next",""),("tab","Неверное имя","NEEDS_CLARIFICATION")]
# On this installation the visible text of example.com is localised, while the
# document title is still English. Only visible page text is searchable.
PUBLIC=[("navigate","https://example.com/"),("find",os.environ.get("ASTRA_EXAMPLE_WORD","домен")),("search","фильмы ужасов")]

def run(name,public=False,headed=False):
    mode=("public" if public else "local")+("-window" if headed else "-headless")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, http.server.ThreadingHTTPServer(("127.0.0.1",0),Server) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        page=f"http://astra.test:{server.server_port}/"
        real=subprocess.Popen
        def launch(args,**kw):
            extra=[] if public else ["--host-resolver-rules=MAP astra.test 127.0.0.1","--no-proxy-server"]
            if not headed:extra.append("--headless=new")
            extra.append("--window-size=1280,800" if headed else "--window-size=1024,720")
            return real([*args[:-1],*extra,args[-1]],**kw)
        version=subprocess.check_output(["powershell.exe","-NoProfile","-Command","(Get-Item -LiteralPath '"+str(b.executable(name))+"').VersionInfo.FileVersion"],text=True,creationflags=subprocess.CREATE_NO_WINDOW).strip()
        results=[]
        processes=[]
        def tracked(*a,**kw):
            process=launch(*a,**kw)
            processes.append(process)
            return process
        try:
            with contextlib.ExitStack() as stack:
                stack.enter_context(patch.object(b.subprocess,"Popen",tracked))
                if not public:
                    stack.enter_context(patch.object(b,"search_url",lambda text:page+"?q="+b.quote_plus(text)))
                before=b.action(Path(tmp),dict(action="next",browser=name))
                assert before["state"]=="FAILED"
                for op,arg,*state in PUBLIC if public else CASES:
                    start=time.perf_counter()
                    res=b.action(Path(tmp),dict(action=op,arg=arg.replace("PAGE",page),browser=name))
                    ms=round((time.perf_counter()-start)*1000)
                    passed=res["state"]==(state[0] if state else "VERIFIED")
                    results.append(dict(action=op,argument=arg,state=res["state"],message=res["message"],ms=ms,passed=passed))
                    if not passed:print(name,op,res,flush=True)
                engine=b.clients.get(name)
                if engine:
                    try:
                        engine.deadline=time.monotonic()+3
                        engine.rpc("Browser.close")
                    except Exception:pass
                b.revoke()
                assert b.action(Path(tmp),dict(action="next",browser=name))["state"]=="FAILED"
                server.shutdown()
        finally:
            b.revoke()
            for proc in processes:
                # Only test executables started above with the throw-away profile.
                try:proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(timeout=3)
            (OUT/f"{name}-{mode}.json").write_text(json.dumps(dict(browser=name,mode=mode,version=version,cases=results),ensure_ascii=False,indent=2),"utf8")
        passed=sum(r["passed"] for r in results)
        print(name,version,mode,passed,len(results),flush=True)
        return passed==len(results)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--public",action="store_true")
    parser.add_argument("--headed",action="store_true")
    parser.add_argument("--browser",choices=["chrome","opera"])
    args=parser.parse_args()
    outcomes=[run(name,args.public,args.headed) for name in ([args.browser] if args.browser else ["chrome","opera"])]
    sys.exit(0 if all(outcomes) else 1)
