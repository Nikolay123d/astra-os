"""Exercise Astra's external click adapter on a local .test site and disposable profiles only."""
import argparse
import http.server
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import time
from unittest.mock import patch
from urllib.parse import urlsplit

import browser111 as b

HTML="""<!doctype html><meta charset="utf-8"><title>Astra local test</title>
<body style="height:3000px">
<button hidden>Подборка ужасов</button>
<button aria-pressed="false" style="position:absolute;top:2300px" id=films><span>Подборка</span> ужасов</button>
<button disabled>Неактивно</button><button>Оплатить</button>
<button>Раздел</button><button>Раздел</button>
<button id=still>Без эффекта</button>
<button id=swap onmouseenter="this.textContent='Другое'">Меняется</button>
<a href="/news" target="_blank"><h3>Новости недели</h3></a>
<div id=host></div>
<script>
const counts={};
document.addEventListener('click',e=>{
 const button=e.composedPath().find(x=>x.tagName==='BUTTON');
 if(!button || !e.isTrusted)return;
 counts[button.id]=(counts[button.id]||0)+1;
 if(button.id==='still')return;
 button.setAttribute('aria-pressed',String(button.getAttribute('aria-pressed')!=='true'));
},true);
host.attachShadow({mode:'open'}).innerHTML='<button id="inside" aria-label="Новые серии">▶</button>';
function late(){
 setTimeout(()=>document.body.insertAdjacentHTML('beforeend','<button id="late">Список фильмов</button>'),350);
}
function reloadLate(){
 sessionStorage.reload='1';
 setTimeout(()=>location.reload(),150);
}
if(sessionStorage.reload)document.body.insertAdjacentHTML('beforeend','<button id="late2">Новая кнопка</button>');
</script></body>"""


class Fixture(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        body=HTML if self.path=='/' else '<title>News</title><h1>Новости недели</h1>'
        data=body.encode('utf8')
        self.send_response(200)
        self.send_header('Content-type','text/html; charset=utf-8')
        self.send_header('Content-length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def run(name):
    root=Path(__file__).resolve().parent
    if root.drive.upper()!='C:' or b.executable(name).drive.upper()!='C:' or b.clients:
        raise RuntimeError('Expected a new process and C: only')
    with tempfile.TemporaryDirectory(dir=root,prefix='test-click-',ignore_cleanup_errors=True) as home, \
            http.server.ThreadingHTTPServer(('127.0.0.1',0),Fixture) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        origin=f'http://astra.test:{server.server_port}'
        logs=[]
        proc=[]
        real=subprocess.Popen
        def launch(args,**kw):
            assert args[0]==str(b.executable(name))
            assert [x for x in args if x.startswith('--user-data-dir=')]==['--user-data-dir='+str(Path(home)/('browser-'+name))]
            opts=['--headless=new','--disable-background-networking','--disable-gpu','--renderer-process-limit=2',
                  '--window-size=1024,720','--host-resolver-rules=MAP astra.test 127.0.0.1, MAP * ~NOTFOUND',
                  '--no-proxy-server','--disable-sync','--disable-extensions']
            p=real([*args[:-1],*opts,args[-1]],**kw)
            proc.append(p)
            return p
        def act(arg,expected='VERIFIED',op='click'):
            t=time.perf_counter()
            ans=b.action(home,dict(action=op,arg=arg,browser=name))
            logs.append(dict(action=op,arg='fixture' if op=='navigate' else arg,state=ans['state'],
                       ok=ans['state']==expected,message=ans['message'],ms=round((time.perf_counter()-t)*1000)))
            print(name,json.dumps(logs[-1],ensure_ascii=False),flush=True)
            return logs[-1]['ok']
        try:
            with patch.object(b.subprocess,'Popen',launch):
                if not act(origin+'/',op='navigate'):return False
                engine=b.clients[name]
                sid=engine.attach(engine.visible(engine.tabs())['targetId'])
                def check(expr):
                    assert b.same_site(engine.page121(sid),origin)
                    result=engine.rpc('Runtime.evaluate',sid,expression=expr,returnByValue=True)
                    assert 'exceptionDetails' not in result
                    return result['result'].get('value')
                act('Подборка ужасов')
                act('Подборку ужасов')
                act('Раздел','NEEDS_CLARIFICATION')
                act('Оплатить','PERMISSION_REQUIRED')
                act('Меняется','FAILED')
                act('Без эффекта','FAILED')
                act('Новые серии')
                check('late()')
                act('Список фильмов')
                counts=check('counts')
                print(name,'trusted clicks',counts,flush=True)
                ok=counts=={'films':2,'still':1,'inside':1,'late':1}
                check('reloadLate()')
                act('Новая кнопка','FAILED')
                time.sleep(.4)
                ok=(check('counts')=={}) and ok
                act('Новости недели')
                ok=ok and urlsplit(engine.page121(sid)).path=='/news' and check('document.title')=='News'
                return ok and all(m['ok'] for m in logs)
        finally:
            engine=b.clients.get(name)
            if engine:
                try:
                    engine.deadline=time.monotonic()+3
                    engine.rpc("Browser.close")
                except Exception:pass
            b.revoke()
            server.shutdown()
            for p in proc:
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.terminate()
                    p.wait(timeout=4)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--browser',choices=['opera','chrome'],required=True)
    raise SystemExit(0 if run(parser.parse_args().browser) else 1)
