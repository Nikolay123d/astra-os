"""RC12.3 isolated renderer regression. No desktop host, accounts, microphone or network."""
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect

web = Path(__file__).resolve().parent / "web"
def local(route):
    url = urlparse(route.request.url)
    name = url.path.removeprefix("/")
    if url.hostname == "astra.test" and "/" not in name and name.endswith((".js",".css","index.html")):
        path = web / name
        if name == "browser_intent.js" and not path.exists():
            path = web.parents[1] / name
        if path.is_file():
            route.fulfill(path=path)
            return
    route.abort()

bridge = r"""
if(window.top===window){
 localStorage.setItem("astra.3d","no");
 localStorage.setItem("astra.tour.112","seen");
 window.chrome??={};
 window.calls=[];window.hold=new Set();window.queue={};
 const start=location.search==="?cloud";
 const sample={id:"one",title:"Пример",messages:[
   {role:"user",text:"Привет"},{role:"assistant",text:"Добрый день.",model:"Astra Core",ms:50,noSpeech:true}]};
 const profile=mode=>({mode,providers:{groq:["Groq","GPT"]},order:["groq"],states:{groq:mode==="cloud"?"OK":start?"Сохранён":"Не задан"},
    access118:{accepted:true,internet:true,pc:false},modules:{},wake:{},speech:{enabled:false,installed:false},
    sessions:[sample],entered:true,progress:{state:"idle"}});
 const listeners=[];
 window.release=(op,extra)=>{const send=queue[op];delete queue[op];hold.delete(op);send(extra)};
 if(start)hold.add("test");
 window.chrome.webview={
   addEventListener:(type,fn)=>{if(type==="message")listeners.push(fn)},
   postMessage:line=>{
    if(!line.startsWith("rpc "))return;
    const {i,op}=JSON.parse(line.slice(4));calls.push(op);
    if(window.fail===op){window.fail=null;throw Error("synthetic transport fault")}
    const data={
     init:start?{...profile("cloud"),states:{groq:"Сохранён"}}:profile("commands"),
     commands:profile("commands"),enter:profile("cloud"),test:{status:"OK",entered:true},
     models:{models:[{name:"Model QA",kind:"GGUF",id:"demo",compatible:true}]},
     memory:{items:[],activity:[]},chat:{session:sample},
     download:{progress:{state:"downloading",total:100,done:7}},
     "connect-model":{progress:{state:"starting"}},
     "local-status":{...profile("local"),localName:"Model QA",progress:{state:"ready"}}
    }[op]||{};
    const send=(extra)=>queueMicrotask(()=>listeners.forEach(listener=>listener({data:"reply "+JSON.stringify({i,...data,...extra})})));
    if(hold.has(op))queue[op]=send;else send();
   }
 };
}
"""
exe = next((p for base in (Path.home()/"AppData/Local",Path(os.environ.get("LOCALAPPDATA",".")))
            for p in (base/"ms-playwright").glob("chromium_headless_shell-*/**/chrome-headless-shell.exe")),None)
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=exe,args=["--disable-gpu","--disable-background-networking","--renderer-process-limit=1"])
    try:
        cx=browser.new_context(offline=True,service_workers="block",reduced_motion="reduce")
        page=cx.new_page()
        page.route("**/*",local)
        page.add_init_script(bridge)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.set_default_timeout(3700)
        ev=page.evaluate
        wait=page.wait_for_function
        click=page.click
        find=page.locator
        draft="Мой текст\n  ещё не готов "
        def visit(query=""):
            page.goto("https://astra.test/index.html"+query)
            expect(find("#chat")).to_be_visible(timeout=3700)
            expect(find("#latency")).to_have_text("Astra Core · 0.05 с")
            page.fill("#draft",draft)
        def browse():
            expect(find("#models")).to_be_enabled(timeout=1200)
            click("#models")
            expect(find("#modelsView")).to_be_visible()
            expect(find(".machine112")).to_have_count(2)
            expect(find("#draft")).to_have_value(draft)
        try:
            visit()
            browse()
            click("#talk112")
            expect(find("#draft")).to_have_value(draft)
            ev('()=>{hold.add("chat")}')
            find("#messages button").filter(has_text="Повторить").last.click()
            wait('()=>!!queue.chat')
            browse()
            expect(find(".machine112 button").first).to_be_disabled()
            expect(find("#hybrid112")).to_be_disabled()
            ev('async()=>{await startModel("demo");await changeMode("local");await enter()}')
            assert ev('()=>!calls.some(x=>["connect-model","mode","download","enter"].includes(x))')
            ev('()=>release("chat")')
            expect(find(".machine112 button").first).to_be_enabled()
            expect(find("#draft")).to_have_value(draft)
            ev('()=>{hold.add("local-status")}')
            find(".machine112 button").first.click()
            wait('()=>!!queue["local-status"]')
            click("#continueCommands")
            click("#talk112")
            browse()
            expect(find(".machine112 button").first).to_be_disabled()
            click("#advanced112")
            expect(find("#pauseLocal")).to_be_visible()
            ev('()=>release("local-status",{progress:{state:"paused"}})')
            expect(find("#closeModels")).to_be_enabled()
            click("#closeModels")
            ev('()=>{window.fail="connect-model"}')
            find(".machine112 button").last.click()
            expect(find("#modelStatus")).to_contain_text("Не удалось")
            click("#closeModels")
            find(".machine112 button").last.click()
            wait('()=>config.mode==="local"')
            expect(find("#draft")).to_have_value(draft)
            assert ev('()=>!working&&!connecting')
            print("OK • Astra Core 50ms, draft, retry, generation lock, background transfer, pause, bridge error, switch")
            visit("?cloud")
            wait("()=>!!queue.test")
            browse()
            click("#inCloud112")
            click("#connect112")
            ev('()=>release("test")')
            wait("()=>testing.size===0")
            assert ev('()=>!calls.includes("enter")')
            click("#back")
            wait('()=>config.mode==="cloud"')
            assert ev('()=>calls.filter(x=>x==="enter").length===1')
            expect(find("#draft")).to_have_value(draft)
            expect(find("#active")).to_be_enabled()
            print("OK • saved cloud restored after leaving settings")
            visit("?cloud")
            wait("()=>!!queue.test")
            ev('()=>release("test",{status:"Timeout"})')
            wait('()=>!startupJobs119.has("model")')
            assert ev('()=>config.mode==="commands"&&!calls.includes("enter")')
            browse()
            expect(find(".machine112 button").first).to_be_enabled()
            print("OK • failed check never enters cloud")
        finally:
            assert not errors,errors
    finally:
        browser.close()
