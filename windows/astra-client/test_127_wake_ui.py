"""RC12.7. Trust real Chromium DOM input, isolate the native voice and host bridge.
No Windows microphone, app/profile, model, internet traffic, or actual playback.
"""
import os,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright,expect
import scene119
C=Path(__file__).resolve().parent
live=C/"web"
render=next(d for d in [C/"out/win1227/release/web",C/"out/win1226/release/web",live] if (d/"astra_gideon_3d_overlay.html").exists())
if "--stage" in sys.argv:
    live=render=C/"out/win1227/release/web"
overlay=render/"overlay.js"
ui=overlay.read_text("utf8")
if "--stage" not in sys.argv:ui=scene119.desktop_hints127(ui)
assert "function stance127(" in ui and scene119.desktop_hints127(ui)==ui
def serve(route):
    url=urlparse(route.request.url)
    name=url.path.removeprefix("/")
    if url.hostname=="astra.test" and "/" not in name:
        if name=="overlay.js":return route.fulfill(content_type="text/javascript",body=ui)
        if name.endswith((".js",".css",".html")):
            path=next((x for x in [live/name,render/name] if x.is_file()),None)
            if path:return route.fulfill(path=path)
    route.abort()

BRIDGE=r"""
if(window.top===window){
 localStorage.setItem("astra.3d","no");localStorage.setItem("astra.tour.112","seen");
 window.chrome??={};
 const listeners=[],profile={mode:"commands",providers:{qa:["QA","QA model"]},order:["qa"],states:{qa:"Не задан"},
    access118:{accepted:true,internet:false,pc:false},modules:{},wake:{configured:true,auto:false,consent:true},
    speech:{enabled:false,installed:false},sessions:[],entered:true,progress:{state:"idle"}};
 const qa=window.qa={events:[],posts:[],calls:[],mode:"off",send(data){listeners.forEach(listener=>listener({data}))}};
 window.chrome.webview={
   addEventListener:(type,fn)=>{if(type==="message")listeners.push(fn)},
   postMessage:line=>{
    if(!line.startsWith("rpc ")){qa.posts.push(line);return}
    const {i,op,...args}=JSON.parse(line.slice(4));
    let payload=["init","commands"].includes(op)?profile:{items:[],models:[]};
    if(op==="listen"){
      qa.calls.push(args.mode);
      if(args.mode==="devices")payload={devices:[{id:"default",label:"QA"}]};
      else{
        const event=args.mode==="poll"?(qa.events.shift()||{}):{mode:args.mode};
        if(event.mode)qa.mode=event.mode;
        payload={mode:qa.mode,state:qa.mode==="talk"?"LISTENING_FOR_COMMAND":qa.mode==="off"?"DISABLED":"LISTENING_FOR_WAKE_WORD",...event};
      }
    }
    else if(op==="chat"||op==="voice")throw Error("unexpected model/audio");
    queueMicrotask(()=>qa.send("reply "+JSON.stringify({i,...payload})));
   }
 };
}
"""
def run():
    exe=next((x for d in (Path.home()/"AppData/Local",Path(os.environ["LOCALAPPDATA"])) for x in d.glob("ms-playwright/chromium_headless_shell-*/**/chrome-headless-shell.exe")),None)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=exe,args=["--disable-gpu","--disable-webgl","--disable-background-networking","--renderer-process-limit=1"])
        try:
            ctx=browser.new_context(offline=True,service_workers="block",reduced_motion="reduce")
            page=ctx.new_page()
            page.route("**/*",serve)
            page.add_init_script(BRIDGE)
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.set_default_timeout(5500)
            page.goto("https://astra.test/index.html")
            click=page.click
            loc=page.locator
            ev=page.evaluate
            expect(loc("#chat")).to_be_visible()
            assert not ev("qa.calls.some(x=>x==='patrol'||x==='talk')")
            ev("config.wake.consent=false")
            page.once("dialog",lambda d:d.dismiss())
            click("#patrol")
            assert not ev("qa.calls.some(x=>x==='patrol'||x==='talk')")
            ev("config.wake.consent=true")
            click("#patrol")
            expect(loc("#ears")).to_contain_text("Патруль")
            assert ev("qa.posts.includes('desk-mode patrol')&&qa.posts.includes('minimize')")
            click("#prefs112");click("#permission112")
            click("#hunt")
            expect(loc("#ears")).to_contain_text("Охота")
            assert ev("qa.posts.includes('desk-mode hunt')")
            click("#standby127")
            expect(loc("#ears")).to_contain_text("Патруль")
            click("#talk112")
            page.fill("#draft","Оставить текст")
            ev("window.lines=[];window.addEventListener('astra-mic',e=>{if(e.detail.woken)lines.push(e.detail.mode)})")
            for n in range(6):
                ev("qa.events.push({mode:'talk',woken:true});qa.send('listen-tick 1')")
                page.wait_for_function("n=>lines.length===n",arg=n+1)
                expect(loc("#notice")).to_contain_text("Я слушаю")
                expect(loc("#draft")).to_have_value("Оставить текст")
            for action,stance in [("hunt","Охота"),("patrol","Патруль")]:
                ev("v=>{qa.events.push({mode:'patrol',desktop:v});qa.send('listen-tick 1')}",action)
                expect(loc("#ears")).to_contain_text(stance)
            ev("qa.send('desk-patrol-click 1')")
            expect(loc("#ears")).to_contain_text("Охота")
            ev("qa.send('desk-patrol-click 1')")
            expect(loc("#ears")).to_contain_text("Патруль")
            ev("qa.events.push({expired:true,mode:'off'});qa.send('listen-tick 1')")
            page.wait_for_function("()=>qa.events.length===0&&qa.mode==='patrol'")
            ev("qa.events.push({mode:'off'});qa.send('listen-tick 1')")
            expect(loc("#ears")).to_contain_text("выключен")
            assert ev("lines.length===6")
            assert not errors,errors

            page.goto("https://astra.test/astra_gideon_3d_overlay.html")
            hint=loc("#wake127")
            expect(hint).to_contain_text("Микрофон выключен")
            for w,h in [(128,178),(243,338),(350,486)]:
                page.set_viewport_size(dict(width=w,height=h))
                for stance,label in [("patrol","Скажи «Привет, Астра»"),("talk","Перейди в режим патруля"),("hunt","Охота"),("off","выключен")]:
                    ev("v=>qa.send('stance '+v)",stance)
                    expect(hint).to_contain_text(label)
                    box=hint.bounding_box()
                    assert box and box["x"]>=0 and box["x"]+box["width"]<=w and box["y"]+box["height"]<h*.12,box
            ev("qa.send('badge think')")
            expect(hint).to_be_hidden()
            ev("qa.send('badge none')")
            expect(hint).to_be_visible()
            click("#patrol")
            assert ev("qa.posts.includes('patrol')")
            assert not errors,errors
            print("OK • Chromium • no consent, patrol/hunt, 6 wake signals, draft, voice transitions, desktop toggle, expiry restore, off, 12 overlay layouts, no badge overlap • simulated bridge, no microphone, no WebGL")
        finally:browser.close()
if __name__=="__main__":run()
