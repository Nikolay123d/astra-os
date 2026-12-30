"use strict";
// node test_122_browser.cjs [--stage] [--dom]
// --dom needs Python Playwright and Edge. The synthetic pages are served by
// Playwright routes only. No websites, user browser profile or mic are used.
const path=require("node:path"),assert=require("node:assert/strict");
const dir=path.join(__dirname,process.argv.includes("--stage")?"out/win122/release/web":"web");
const {parse}=require(path.join(dir,"intent111.js"));
const {info}=require(path.join(dir,"clarify117.js"));
let count=0;
function plan(text,action,arg="",browser="",full=false){
 const expected=[{action,arg,browser}];
 if(full)expected.push({action:"fullscreen",arg:"",browser});
 assert.equal(info(text),false,text+" routed as information");
 assert.deepEqual(parse(text)?.steps,expected,text);count++;
}
plan("пролистай страницу еще ниже","down");
plan("пролистай страницу ещё ниже","down");
plan("включи лютый фильм ужасов на youtube","playYouTube","лютый фильм ужасов");
plan("ты видишь сейчас на экране в браузере фильм лютый фильм ужасов открой его","click","лютый фильм ужасов");
plan("на странице написано «техасская резня бензопилой» нажми на ту кнопку","click","техасская резня бензопилой");
plan("на странице написано «погода в Праге» нажми на ту кнопку","click","погода в Праге");
plan("включи вот это 10 отличных фильмов ужасов","playTitle","10 отличных фильмов ужасов");
plan("включи фильм X на весь экран","playYouTube","X","",true);
plan("включи вот этот фильм X на весь экран","playTitle","X","",true);
plan("включи на этой странице фильм Сияние","playTitle","Сияние");
plan("включи фильм ужасов","playYouTube","фильм ужасов");
plan("включи лютый фильм ужасов","playYouTube","лютый фильм ужасов");
plan("включи фильм Сияние на ютубе","playYouTube","Сияние");
plan("включи фильм на весь экран","play","","",true);
plan("включи фильм X в Опере на весь экран","playYouTube","X","opera",true);
plan("включи в браузере лютый фильм ужасов на youtube","playYouTube","лютый фильм ужасов","webview");
plan("включи видео «Кино» на ютубе на весь экран","playYouTube","Кино","",true);
plan("включи лютый фильм ужасов на ютубе в Опере","playYouTube","лютый фильм ужасов","opera");
for(const text of ["не включай фильм X на весь экран","на странице написано «Подтвердить» нажми на ту кнопку","ты видишь фильм на экране?","включи фильм «Купить»","включи фильм https://example.com","включи видео в чат","почему ты не включила фильм X на весь экран","найди видео в чат"]){
 assert.notEqual(parse(text)?.state,"RECOGNIZED",text);count++;
}
console.log(JSON.stringify({parser:count,stage:process.argv.includes("--stage")}));
if(!process.argv.includes("--dom"))process.exit(0);
const test=String.raw`
from pathlib import Path
import sys, json
from playwright.sync_api import sync_playwright
source=Path(sys.argv[1],"intent_dom.js").read_text(encoding="utf-8")
calls=0
def check(action,arg="",state="VERIFIED"):
    global calls
    result=p.evaluate(source,dict(action=action,arg=arg))
    assert result["state"]==state,(action,arg,result)
    calls+=1
    return result
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="msedge",headless=True,args=["--disable-gpu","--disable-background-networking","--autoplay-policy=no-user-gesture-required"])
    p=b.new_page(viewport=dict(width=800,height=500),service_workers="block")
    p.route("**/*",lambda route:route.fulfill(content_type="text/html",body="<html></html>"))
    p.goto("https://www.google.com/search?q=movies")
    title="Техасская резня бензопилой"
    link='<a href="https://example.test/1974" target="_blank" ping="/trace"><span>example.test</span><h3>'+title+' (1974)</h3><span>Кино</span></a>'
    p.set_content('<div style="height:1200px"></div><div data-text-ad>'+link.replace("1974","2003")+'</div>'+link)
    check("down")
    assert check("click",title)["link"]=="https://example.test/1974"
    p.set_content(link+link.replace("1974","2003"))
    check("click",title,"NEEDS_CLARIFICATION")
    p.set_content(link+'<div style="position:fixed;inset:0;background:#eee"></div>')
    check("click",title,"FAILED")
    p.set_content(link+'<iframe src="/captcha"></iframe>')
    check("click",title,"PERMISSION_REQUIRED")
    for href in ("http://127.0.0.1:8080/","javascript:alert(0)","https://user:pass@example.test","https://example.test/checkout"):
        p.set_content('<a href="'+href+'">'+title+'</a>')
        check("click",title,"PERMISSION_REQUIRED")
    p.set_content('<button onclick="this.textContent=&quot;Открыто&quot;">'+title+'</button>')
    point=check("click",title)
    check("pointerCheck")
    p.mouse.click(point["x"],point["y"])
    assert check("pointerOutcome","last")["confirmed"]
    point=check("click","Открыто")
    p.evaluate("document.querySelector('button').disabled=true")
    check("pointerCheck",state="FAILED")
    p.goto("https://www.youtube.com/results?search_query=test")
    video="Лютый фильм ужасов"
    vid='<a id="video-title" href="/watch?v=0123456789A&amp;t=50"><h3>'+video+'</h3></a>'
    check("playYouTube",video,"NOT_READY")
    p.set_content('<ytd-ad-slot-renderer>'+vid.replace("0123456789A","0123456789B")+'</ytd-ad-slot-renderer>'+vid)
    assert check("playYouTube",video)["link"]=="https://www.youtube.com/watch?v=0123456789A"
    p.set_content(vid+vid.replace("0123456789A","0123456789B"))
    check("playYouTube",video,"NEEDS_CLARIFICATION")
    p.set_content(vid.replace(video,video+" — трейлер"))
    check("playYouTube",video,"FAILED")
    p.set_content(vid+'<div role="dialog">Принять всё</div>')
    check("playYouTube",video,"PERMISSION_REQUIRED")
    p.goto("https://www.youtube.com/watch?v=0123456789A")
    p.set_content('<h1>'+video+'</h1><div style="height:900px"></div><div id="movie_player"><video class="html5-main-video" muted width="300" height="180"></video></div>')
    check("play",state="NOT_READY")
    p.evaluate("""() => {
      const canvas=document.createElement("canvas"),ctx=canvas.getContext("2d");
      setInterval(()=>ctx.fillRect(0,0,100,100),45);
      document.querySelector("video").srcObject=canvas.captureStream(12);
    }""")
    assert check("playTitle",video)["player"]
    start=check("play")["time"]
    p.wait_for_function("t=>document.querySelector('video').currentTime>t",arg=start,timeout=5000)
    check("checkplay",str(start))
    p.evaluate("document.querySelector('#movie_player').className='ad-showing'")
    assert "реклама" in check("checkplay",str(start),"FAILED")["message"]
    check("play",state="FAILED")
    p.evaluate("document.querySelector('#movie_player').className=''; document.querySelector('video').parentElement.id='inline-preview-player'")
    check("play",state="NOT_READY")
    b.close()
print(json.dumps(dict(dom=calls,externalPages=0,source="local fixtures in Edge")))
`;
const r=require("node:child_process").spawnSync("python",["-B","-X","utf8","-c",test,dir],{stdio:"inherit",timeout:60000});
if(r.error)throw r.error;
process.exit(r.status??1);
