"""RC12.4. Exercise actual page, release styles and chat events with a local-only WebView host."""
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect

import sys
base = Path(__file__).resolve().parent
web = (base / "out/win1224/release" if "--stage" in sys.argv else base) / "web"
def route_local(route):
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

host = r"""
if(window.top===window){
 localStorage.setItem("astra.3d","no");
 localStorage.setItem("astra.tour.112","seen");
 window.chrome??={};
 const listeners=[];
 window.emit=data=>listeners.forEach(listener=>listener({data}));
 const record={id:"one",title:"Документ",messages:[
  ...Array.from({length:15},()=>({role:"assistant",text:"Пример раннего сообщения в истории чата."})),
  {role:"user",text:"Сделай файл"},
  {role:"assistant",text:"Документ для чтения. ".repeat(110),documentLanguage:"ru",document:{planned:1,done:1},
   toolStatus:{export:"saved",search:"disabled"},file:{suggested:"Заметки.txt",size:1137,name:"notes.txt"},
   model:"Astra Core",ms:50,noSpeech:true}]};
 const profile={mode:"commands",providers:{groq:["Groq","GPT"]},order:["groq"],states:{groq:"Не задан"},
    access118:{accepted:true,internet:false,pc:false},modules:{},wake:{},speech:{enabled:false,installed:false},
    sessions:[record],entered:true,progress:{state:"idle"}};
 window.chrome.webview={
   addEventListener:(type,fn)=>{if(type==="message")listeners.push(fn)},
   postMessage:line=>{
    if(!line.startsWith("rpc "))return;
    const {i,op}=JSON.parse(line.slice(4));
    const reply=obj=>emit("reply "+JSON.stringify({i,...obj}));
    if(op==="chat"){
       window.finish=()=>reply({session:record});
       reply({document119:"review",documentLanguage:"ru",document:{done:13,planned:27}});
       return;
    }
    queueMicrotask(()=>reply(["init","commands"].includes(op)?profile:{items:[],models:[]}));
   }
 };
}
"""
layout=r"""()=>{
 const ids=["head112","startup119","job122","notice","reminder","messages","send","check119"];
 const bad=[],rows={},rect=id=>$(id).getBoundingClientRect();
 const panel=rect("conversation112");
 let bottom=panel.top;
 for(const id of ids){
    const box=rect(id);if(!box.height)continue;
    rows[id]=[Math.round(box.y),Math.round(box.height)];
    if(box.top<bottom-.5||box.bottom>panel.bottom+.5||box.left<panel.left-.5||box.right>panel.right+.5)bad.push(id);
    if(id==="messages"&&box.height<60)bad.push("chat too small");
    if(["notice","startup119","job122"].includes(id)&&$(id).scrollWidth>$(id).clientWidth+1)bad.push("overflow "+id);
    bottom=box.bottom;
 }
 for(const id of ["draft",$("stop").hidden?"submit":"stop"]){
    const r=rect(id),hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
    if(!r.width||!r.height||!$(id).contains(hit))bad.push("obscured "+id);
 }
 return {bad,rows,view:$("chat").dataset.view};
}"""
exe = next((p for base in (Path.home()/"AppData/Local",Path(os.environ.get("LOCALAPPDATA",".")))
            for p in (base/"ms-playwright").glob("chromium_headless_shell-*/**/chrome-headless-shell.exe")),None)
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=exe,args=["--disable-gpu","--disable-background-networking","--renderer-process-limit=1"])
    try:
        cx=browser.new_context(offline=True,service_workers="block",reduced_motion="reduce")
        page=cx.new_page()
        page.route("**/*",route_local)
        page.add_init_script(host)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.set_default_timeout(3900)
        ev=page.evaluate
        page.goto("https://astra.test/index.html")
        expect(page.locator("#chat")).to_be_visible()
        expect(page.locator(".file117")).to_have_count(1)
        def verify(*elements):
            result=ev(layout)
            assert result["view"]=="chat" and not result["bad"] and set(elements)<=result["rows"].keys(),result
            assert ev('()=>$("draft").value')=="Недописанный текст"
            return result["rows"]["messages"][1]
        cases=0
        for w,h in [(1280,800),(1024,600),(900,520),(800,450)]:
            page.set_viewport_size(dict(width=w,height=h))
            minimum=h
            for theme in ("aurora","nova"):
                ev('(value)=>document.body.dataset.theme=value',theme)
                page.fill("#draft","Недописанный текст")
                ev('''async()=>{
                    $("messages").scrollTop=$("messages").scrollHeight;
                    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
                }''')
                ev('()=>emit("appstatus Документ сохранён.")')
                expect(page.locator("#notice")).to_have_text("Документ сохранён.")
                page.wait_for_function('()=>{const log=$("messages");return log.scrollHeight-log.scrollTop-log.clientHeight<2}')
                verify("notice","messages","send")
                page.locator("#notice").click()
                expect(page.locator("#notice")).to_be_hidden()
                ev('()=>{$("messages").scrollTop=21;emit("appstatus Документ сохранён.")}')
                page.locator("#notice").click()
                position=ev('()=>{const m=$("messages");return [m.scrollTop,m.scrollHeight,m.clientHeight]}')
                assert position[0]==21,position
                page.fill("#draft","Составь короткий документ про зиму.")
                page.click("#submit")
                page.wait_for_function('()=>working&&$("job122").textContent.includes("13/27")')
                page.fill("#draft","Недописанный текст")
                ev('''()=>{
                    loading119("voice","Подготовка голоса");
                    emit("appstatus Документ сохранён.");
                }''')
                verify("startup119","job122","notice","messages","send")
                ev('''()=>{
                   loading119("model","Очень длинное название локальной модели ".repeat(15));
                   emit("appstatus "+"Сохранение".repeat(130));
                   reminderQueue.push("Длинный текст напоминания. ".repeat(45));
                   displayReminder();
                }''')
                minimum=min(minimum,verify("notice","reminder","job122","startup119","messages","send"))
                page.click("#reminderOk")
                page.click("#notice")
                ev('()=>{loading119("model");loading119("voice");finish()}')
                page.wait_for_function('()=>!working&&$("job122").hidden')
                verify("messages","send")
                expect(page.locator("#startup119")).to_be_hidden()
                page.click("#models")
                ev('()=>emit("appstatus Статус другого раздела")')
                expect(page.locator("#notice")).to_be_visible()
                page.click("#talk112")
                verify("messages","send")
                expect(page.locator("#notice")).to_be_hidden()
                cases+=1
            print(f"{w}x{h} both themes, smallest visible chat {minimum}px")
        # Archived answers need no diagnostics. Current providers are rendered
        # as inert text, including potentially hostile machine-supplied errors.
        details=page.locator("#messages .searchDiagnostics1224")
        expect(details).to_have_count(0)
        ev('''()=>{
           window.readBack=[];
           say=line=>readBack.push(line);
           window.paintSearch=(lang,list)=>{
             $("messages").replaceChildren();
             message({role:"assistant",text:"Short answer",documentLanguage:lang,
                  toolStatus:{search:"verified",export:"unused"},sourceManifest:{id:"audit",version:3,providers:list}});
           };
           paintSearch("ru",[]);
        }''')
        expect(details).to_have_count(0)
        url="https://example.org/search?q="+"Слово%20"*110+"&page=1#heading"
        warning='<a href="https://example.org">plaintext</a><script>window.injected=true</script>'
        rows=[None,{},{"provider":"Provider-A","level":0,"request_url":url,"http_status":429,
               "timeout_ms":1500,"latency_ms":0,"raw_count":12,"count":3,"error":warning,
               "reason":"retry","rejected":{"dup":7,"irrelevant":2},
               "requests":[{"http_status":503,"latency_ms":178,"reason":"busy","error":"retry-later"},
                           {"http_status":200,"latency_ms":84}]},{"provider":"Legacy-B"}]
        for language,title,read,labels in [
                ("ru","Диагностика поиска","Озвучить",["Уровень 0","Получено 12","Отобрано 3","Ошибка","Отсеяно","Запросы"]),
                ("uk","Діагностика пошуку","Озвучити",["Рівень 0","Отримано 12","Відібрано 3","Помилка","Відсіяно","Запити"]),
                ("en","Search diagnostics","Read aloud",["Level 0","Raw results 12","Selected 3","Error","Rejected","Requests"])]:
            ev("([lang,list])=>paintSearch(lang,list)",[language,rows])
            expect(details).to_have_count(1)
            summary=details.locator("summary")
            expect(summary).to_have_text(title+" · 2")
            expect(details.locator("code")).to_be_hidden()
            summary.click()
            expect(details.locator("code")).to_be_visible()
            assert details.locator("code").text_content()==url
            assert details.locator("a,script,button").count()==0
            assert details.locator("ol li").count()==2
            text=details.inner_text()
            for value in [*labels,warning,"HTTP 429","HTTP 503","HTTP 200","1500","178","84","retry-later","busy","dup × 7","irrelevant × 2","Legacy-B"]:
                assert value in text,value
            assert ev('''()=>!window.injected&&["#messages",".searchDiagnostics1224",".searchDiagnostics1224 code"].every(
                x=>{const box=document.querySelector(x);return box.scrollWidth<=box.clientWidth+1})''')
            verify("messages","send")
            page.get_by_role("button",name=read,exact=True).click()
            assert ev("()=>readBack.at(-1)")=="Short answer"
            summary.click()
            expect(details.locator("code")).to_be_hidden()
        assert ev("()=>readBack.length") == 3
        print("Passed search diagnostics RU/UK/EN, long URL, legacy records, text-only rendering and speech boundary.")
        assert not errors,errors
        print(f"Passed {cases} combinations, isolated Chromium, synthetic RPC events, no native save or audio.")
    finally:
        browser.close()
