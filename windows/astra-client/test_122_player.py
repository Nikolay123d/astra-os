"""RC12 isolated playback. --webview uses a temporary WebView2 with no network.
The URLs are synthetic HTML responses in-process. No account or movie required.
"""
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch
import unittest
import browser111 as b

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"out"/"win122"/"player"
WATCH="https://www.youtube.com/watch?v=ABCDEFG0123"
PAGE="https://astra-fixture.test/index.html"
TITLE="Лютый фильм ужасов"

class Sim(b.Browser):
    def __init__(self):
        self.address=PAGE
        self.actions=[]
        self.target=WATCH
        self.fail=False
        self.notready=True
        self.block=False
        self.switch=False
    def page121(self,sid):return self.address
    def go121(self,sid,url):
        self.actions.append(("navigate",url))
        self.address=url
    def evaluate(self,sid,action,arg=""):
        self.actions.append((action,arg))
        if self.block:raise b.Stop("manual","PERMISSION_REQUIRED")
        if action in ("playTitle","playYouTube"):return dict(link=self.target)
        if action=="play":
            if self.notready:
                self.notready=False
                raise b.Stop("no element","NOT_READY")
            if self.switch:self.address="https://example.org/switched"
            return dict(time=18)
        if action=="checkplay":
            if self.fail:raise b.Stop("paused")
            return dict(message="playing")
        raise AssertionError(action)

@patch.object(b.time,"sleep",return_value=None)
class TestPlayer(unittest.TestCase):
    def test_external_chain(self,_):
        p=Sim()
        self.assertEqual(p.play121("sid","playYouTube",TITLE),"playing")
        key=p.played121[2]
        self.assertRegex(key,"^[0-9a-f]{32}$")
        self.assertEqual(p.actions,[("navigate","https://www.youtube.com/results?search_query="+b.quote_plus(TITLE)),("playYouTube",TITLE),
            ("navigate",WATCH),("play",key),("play",key),("checkplay",18)])
    def test_identity(self,_):
        self.assertTrue(b.destination121(WATCH+"&attr=1",WATCH))
        for bad in (WATCH.replace(".com",".com.invalid"),WATCH.replace("https:","http:"),WATCH+"X",WATCH+"&v=abcdefghijk",WATCH.replace("ABCDEFG","HIJKLMN"),WATCH.replace("www.","www.youtube.com@")):
            self.assertFalse(b.destination121(bad,WATCH))
        self.assertFalse(b.destination121(PAGE+"?new",PAGE))
    def test_nonmatch(self,_):
        for target in ("https://fixture.example.org/video","https://www.youtube.com/watch?v=0",WATCH.replace(".com",".com.invalid")):
            p=Sim()
            p.target=target
            with self.assertRaises(b.Stop):p.play121("sid","playTitle",TITLE)
            self.assertEqual(len(p.actions),1)
    def test_handoff(self,_):
        p=Sim()
        p.block=True
        with self.assertRaises(b.Stop) as err:p.play121("sid","playTitle",TITLE)
        self.assertEqual(err.exception.state,"PERMISSION_REQUIRED")
        self.assertEqual(len(p.actions),1)
    def test_stop_on_changed_page(self,_):
        p=Sim()
        p.switch=True
        with self.assertRaises(b.Stop):p.play121("sid","play","")
        self.assertNotIn("checkplay",dict(p.actions))
    def test_no_blind_replay(self,_):
        p=Sim()
        p.fail=True
        p.notready=False
        with self.assertRaisesRegex(b.Stop,"paused"):p.play121("sid","play","")
        self.assertEqual(sum(name=="play" for name,_ in p.actions),1)
        self.assertEqual(p.actions.count(("checkplay",18)),6)
    def test_foreign_button_navigation(self,_):
        p=Sim()
        def rpc(name,sid,**params):
            if name=="Page.getFrameTree":return {"frameTree":{"frame":{"url":p.address}}}
            if params.get("type")=="mouseReleased":p.address="https://another.example.org/page"
        p.rpc=rpc
        p.evaluate=lambda *args:{"ready":True,"active":True}
        with self.assertRaises(b.Stop) as err:p.click("sid","click","Example",{"x":40,"y":50})
        self.assertEqual(err.exception.state,"NEEDS_CLARIFICATION")
    def test_same_link_not_verified(self,_):
        p=Sim()
        p.rpc=lambda *args:{"frameTree":{"frame":{"url":p.address}}}
        with self.assertRaises(b.Stop):p.click("sid","click","Example",{"link":PAGE})
        self.assertFalse(p.actions)
    def test_navigation_during_outcome_check(self,_):
        p=Sim()
        p.rpc=lambda *a,**kw:{"frameTree":{"frame":{"url":p.address}}}
        def changed(sid,action,*args):
            if action=="pointerOutcome":
                p.address="https://another.example.org/"
                raise b.Stop("Context changed")
        p.evaluate=changed
        with self.assertRaises(b.Stop) as err:p.click("sid","click","Example",{"x":40,"y":50})
        self.assertEqual(err.exception.state,"NEEDS_CLARIFICATION")
    def test_fullscreen_identity(self,_):
        for sid,url in (("other",PAGE),("sid",WATCH),("sid",PAGE)):
            p=Sim()
            p.seq=1;p.first=False;p.closed=False
            p.tabs=lambda:[{"targetId":"1"}]
            p.visible=lambda tabs:tabs[0]
            p.attach=lambda tid:"sid"
            p.played121=sid,url,"launch"
            def evaluate(tab,action,arg=""):
                p.actions.append((action,arg));return dict(message="ok")
            p.evaluate=evaluate
            if (sid,url)==("sid",PAGE):
                self.assertEqual(p.run("fullscreen","afterPlay121"),"ok")
                self.assertEqual(p.actions,[("fullscreen","launch"),("checkfull","launch")])
            else:
                with self.assertRaises(b.Stop) as err:p.run("fullscreen","afterPlay121")
                self.assertEqual(err.exception.state,"NEEDS_CLARIFICATION")
                self.assertFalse(p.actions)
            p.actions.clear()
            with self.assertRaises(b.Stop):p.run("fullscreen","afterPlay121")
            self.assertEqual(p.run("fullscreen",""),"ok")
            self.assertEqual(p.actions,[("fullscreen",""),("checkfull","")])

HTML="""<!doctype html><meta charset=utf-8><title>Страница результатов</title>
<p>Техасская резня бензопилой упоминается в обзоре. Этот текст не является ссылкой.</p>
<div style="height:1400px"></div>
<a href="/result.html"><h3>Техасская резня бензопилой (1974)</h3></a>
<a href="/result.html"><h3>10 отличных фильмов ужасов</h3></a>
<a href="/result.html"><h3>Лютый фильм ужасов</h3></a>
<a href="https://outside.example.org/other">Чужое видео</a>
<a href="#" onclick="event.preventDefault()">Пустая ссылка</a>
<button onclick="location.href='https://www.youtube.com/watch?v=ABCDEFG0123'">Внешняя страница</button>
<button id="btn" onclick="if(event.isTrusted){this.remove();show()}">Новая серия</button>
<script>
function show(){
 document.title="10 отличных фильмов ужасов";
 const holder=document.createElement("section");holder.id="movie_player";
 holder.style="margin-top:1100px";document.body.appendChild(holder);
 const v=document.createElement('video');v.className="html5-main-video";v.muted=true;v.playsInline=true;v.width=320;v.height=160;
 holder.appendChild(v);
 const canvas=document.createElement('canvas'),x=canvas.getContext("2d");
 setInterval(()=>{x.fillText(Date.now(),10,10)},50);
 setTimeout(()=>{v.srcObject=canvas.captureStream(15)},320);
}
if (location.pathname==="/results"){
 document.body.innerHTML='<a id="video-title" href="/watch?v=ABCDEFG0123">Лютый фильм ужасов</a><a href="/watch?v=ABCXXXX0123" id="video-title">Обзор новостей</a>';
}else if (location.pathname==="/watch" || location.pathname==="/result.html"){
 document.body.innerHTML="";show()
}
</script>"""

HOOK=r"""
    void Fixture121(Microsoft.Web.WebView2.Core.CoreWebView2 core){
        core.AddWebResourceRequestedFilter("https://www.youtube.com/*",Microsoft.Web.WebView2.Core.CoreWebView2WebResourceContext.All);
        core.WebResourceRequested+=(sender,args)=>{
            var path=new Uri(args.Request.Uri).AbsolutePath;
            var bytes=File.ReadAllBytes(Path.Combine(Root,"fixture","index.html"));
            bool ok=path=="/results"||path=="/watch";
            args.Response=environment.CreateWebResourceResponse(new MemoryStream(bytes),ok?200:404,ok?"OK":"Missing","Content-Type: text/html; charset=utf-8");
        };
    }
"""
CHECK=r"""
                  try{
                    message=await Execute111(input[0],input[1],browserGeneration);
                    if(input[0]=="play"||input[0]=="playTitle"||input[0]=="playYouTube"){
                        var played=await page.CoreWebView2.ExecuteScriptAsync("(()=>{const v=document.querySelector('video');return !v.paused&&v.currentTime>0&&scrollY>0})()");
                        if(played!="true")throw new Exception("No playback or no scroll");
                        if(input[0]=="playYouTube" && page.CoreWebView2.Source!="https://www.youtube.com/watch?v=ABCDEFG0123")throw new Exception("Unexpected watch path");
                    }
                    if(input[0]=="click"&&!page.CoreWebView2.Source.EndsWith("/result.html"))throw new Exception("Wrong link");
                    if(input[0]=="fullscreen"&&await page.CoreWebView2.ExecuteScriptAsync("document.fullscreenElement===document.querySelector('video')")!="true")throw new Exception("Wrong fullscreen");
                  }
"""

def webview():
    free=int(subprocess.check_output(["node","-p","require('node:os').freemem()"]))>>20
    disk=shutil.disk_usage(tempfile.gettempdir()).free>>20
    print("Available RAM / disk MiB",free,disk,flush=True)
    if free<700 or disk<450:raise SystemExit("Insufficient RAM or disk space for isolated WebView2")
    import test_webview111 as w
    OUT.mkdir(exist_ok=True,parents=True)
    w.OUT,w.HTML=OUT,HTML
    phrases=["на странице написано «техасская резня бензопилой» нажми на ту кнопку",
        "включи фильм на весь экран","ты видишь сейчас на экране в браузере фильм лютый фильм ужасов открой его",
        "включи вот это 10 отличных фильмов ужасов","включи лютый фильм ужасов на youtube и сделай на полный экран"]
    cmd="const a=require('./web/intent111.js');process.stdout.write(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf-8')).map(s=>a.parse(s).steps)));"
    steps=json.loads(subprocess.check_output(["node","-e",cmd],input=json.dumps(phrases).encode(),cwd=ROOT))
    assert [[v["action"] for v in group] for group in steps]==[["click"],["play","fullscreen"],["click"],["playTitle"],["playYouTube","fullscreen"]],steps
    parse=lambda n:[[x["action"],"afterPlay121" if x["action"]=="fullscreen" else x.get("arg","")] for x in steps[n]]
    go=["navigate","PAGE"]
    w.CASES=[["open",""],go,["click","Пустая ссылка","FAILED"],["click","Внешняя страница","NEEDS_CLARIFICATION"],go,
             *parse(0),*parse(1),["exitfull",""],["pause",""],["fullscreen","afterPlay121","NEEDS_CLARIFICATION"],
             ["fullscreen",""],["exitfull",""],go,*parse(2),go,*parse(3),["pause",""],
             go,["playTitle","Новая серия"],["pause",""],go,["playTitle","Чужое видео","NEEDS_CLARIFICATION"],
             *parse(4),["exitfull",""],["pause",""],["playYouTube","Отсутствующее видео","FAILED"]]
    w.HARNESS=w.HARNESS.replace("    [STAThread] static void Probe(){",HOOK+"\n    [STAThread] static void Probe(){")
    w.HARNESS=w.HARNESS.replace("try{message=await Execute111(input[0],input[1],browserGeneration);}",CHECK)
    assert HOOK in w.HARNESS and CHECK in w.HARNESS
    read,launch=Path.read_text,subprocess.run
    def isolated(path,*args,**kw):
        txt=read(path,*args,**kw)
        if path.name=="ChatWindow.cs":
            txt=txt.replace("SendCatalog();",";").replace("var core = tab.CoreWebView2;","var core = tab.CoreWebView2;Fixture121(core);")
        return txt
    def run(args,**kw):
        if str(args[0]).endswith("csc.exe"):args=[*args,ROOT/"Remote113.cs"]
        if str(args[0]).endswith("Runner.exe"):
            assert "Fixture121(core);" in (Path(kw["cwd"])/"ChatWindow.cs").read_text("utf8")
            kw["env"]={**os.environ,"WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS":
                "--disable-background-networking --disable-gpu --renderer-process-limit=2 --disk-cache-size=4194304 --media-cache-size=2097152 --host-resolver-rules=MAP * ~NOTFOUND"}
        return launch(args,**kw)
    with patch.object(Path,"read_text",isolated),patch.object(subprocess,"run",run):
        success=w.run_wv()
    file=OUT/"webview-local.json"
    data=json.loads(file.read_text("utf8"))
    data.update(phrases=phrases,scope="Synthetic in-process HTML with local video. YouTube host intercepted, network disabled. No public playback or login.")
    assert len(data["cases"])==len(w.CASES)
    file.write_text(json.dumps(data,ensure_ascii=False,indent=2),"utf8")
    return success

if __name__=="__main__":
    passed=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestPlayer)).wasSuccessful()
    if passed and "--webview" in sys.argv:passed=webview()
    sys.exit(0 if passed else 1)
