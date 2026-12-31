"""Offline integration of the real chat UI with synthetic resource and chat RPC."""
from pathlib import Path
from urllib.parse import urlparse
import os
from playwright.sync_api import sync_playwright,expect
web=Path(__file__).parent.resolve()/"web"
def local(route):
    url=urlparse(route.request.url)
    name=url.path.removeprefix("/")
    if url.hostname=="astra.test" and "/" not in name and name.endswith((".js",".css","index.html")):
        path=web/name
        if name=="browser_intent.js" and not path.exists():path=web.parents[1]/name
        if path.is_file():
            route.fulfill(path=path)
            return
    route.abort()
bridge=r"""
if(window.top===window){
 localStorage.setItem("astra.3d","no");localStorage.setItem("astra.tour.112","seen");
 window.chrome??={};
 const listeners=[],profile={mode:"commands",providers:{qa:["QA","QA model"]},order:["qa"],states:{qa:"Не задан"},
    access118:{accepted:true,internet:false,pc:false},modules:{},wake:{},speech:{enabled:false,installed:false},
    sessions:[],entered:true,progress:{state:"idle"}};
 const services={
  search:{tavily:{name:"Tavily",kind:"search",quotaType:"free",status:"quota_exhausted"},brave:{name:"Brave Search",kind:"search",quota:"При проверке расходуется квота",quotaType:"trial",status:"invalid_key"}},
  llm:{qa:{name:"QA",kind:"llm",model:"QA Model",quotaType:"regular",status:"rate_limited"}},
  images:{cf_image:{name:"Cloudflare",kind:"image",account:true,quotaType:"regular"},horde_image:{name:"AI Horde",kind:"image",quotaType:"other"},hf_image:{name:"HF",kind:"image",quotaType:"starter"}}
 };
 const add=(slot,layer,completed=false,language="ru")=>{
    const messages=[{role:"user",text:"Нажми кнопку «Новости»"},{role:"assistant",model:"QA",text:"test",noSpeech:true,documentLanguage:language,
       resourceRequest:{id:"aabbccddeeff000"+slot,layer,active:true,completed,allowSkip:layer!=="llm",reason:"exhausted"},
       resourceManifest:{summary:"A → B",events:[{name:"<svg onload='throw Error()'>",status:"quota_exhausted",code:429}]}}];
    profile.sessions.push({id:"s"+slot,title:"Session "+slot,messages});
 };
 add(1,"images");add(2,"search",true);add(3,"llm");add(4,"search");add(5,"images",false,"uk");add(6,"search",true,"en");add(7,"llm");add(8,"images");
 const old=profile.sessions.at(-1);old.messages.push({role:"user",text:"Later request"},{role:"assistant",text:"Latest answer",resourceManifest:{summary:"C → D"}});
 window.calls=[];window.chatCalls=[];
 window.chrome.webview={
   addEventListener:(type,fn)=>{if(type==="message")listeners.push(fn)},
   postMessage:line=>{
    if(!line.startsWith("rpc "))return;
    const {i,op,layer,slot,action,key,account,volunteerConsent,...rest}=JSON.parse(line.slice(4));
    let payload=["init","commands"].includes(op)?profile:{items:[],models:[]};
    if(op==="resource125"){
      calls.push({action,layer,slot,volunteerConsent,hasKey:!!key,hasAccount:!!account});
      if(action==="status")payload={providers:services[layer],order:[]};
      else if(action==="open")payload={ok:true,message:"QA account page"};
      else if(action==="check"){
        payload=key==="fixture-allow"&&(!services[layer][slot].account||account==="qa-id")?{ok:true,message:"OK"}:{ok:false,message:"Ошибка "+key};
        if(payload.ok&&layer==="llm")payload.profile={...profile,mode:"cloud",states:{qa:"OK"}};
      }else throw Error("Unknown action");
    }else if(op==="keys125"&&action==="status"){
      payload={providers:Object.fromEntries(Object.entries(services.search).map(([k,row])=>[k,{...row,connected:true}])),searchOrder:["brave","tavily"]};
    }else if(op==="chat"){
      chatCalls.push(rest);
      const s=profile.sessions.find(s=>s.id===rest.sid);
      payload={session:{...s,messages:[...s.messages.slice(0,-1),{role:"assistant",text:"QA result",noSpeech:true,resourceManifest:{summary:"B → C"}}]}};
    }else if(op==="browser111"||op==="native-button125")throw Error("Recovery incorrectly routed as a UI action");
    const message="reply "+JSON.stringify({i,...payload});
    const reply=()=>listeners.forEach(listener=>listener({data:message}));
    if(window.hold&&action==="check")window.pendingCheck=reply;
    else queueMicrotask(reply);
   }
 };
}
"""
exe=next((x for d in (Path.home()/"AppData/Local",Path(os.environ["LOCALAPPDATA"]))
          for x in (d/"ms-playwright").glob("chromium_headless_shell-*/**/chrome-headless-shell.exe")),None)
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=exe,args=["--disable-gpu","--disable-background-networking","--renderer-process-limit=1"])
    try:
        cx=browser.new_context(offline=True,service_workers="block",reduced_motion="reduce")
        page=cx.new_page()
        page.route("**/*",local)
        page.add_init_script(bridge)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        consent=[]
        def respond(d):
            assert "добровольца" in d.message
            consent.append(True)
            if len(consent)==1:return d.dismiss()
            d.accept()
        page.on("dialog",respond)
        page.set_default_timeout(5000)
        ev=page.evaluate
        page.goto("https://astra.test/index.html")
        loc=page.locator
        card=loc(".resourceCard125")
        button=lambda name:card.locator('[data-action="'+name+'"]')
        switch=lambda n:ev('n=>{sid="s"+n;render()}',n)
        slot=lambda s:card.locator('[data-slot="'+s+'"]')
        def choose(s,value="fixture-allow"):
            row=slot(s)
            row.locator("input[type=checkbox]").check()
            row.locator("input[type=password]").last.fill(value)
        def received(layer,seq,action,order):
            expect(card).to_have_count(0)
            expect(loc("#messages")).to_contain_text("QA result")
            c=ev("chatCalls.at(-1)")
            assert c["sid"]=="s"+str(seq) and c["resourceResume"]=="aabbccddeeff000"+str(seq)
            assert c["resourceAction"]==action and c["resourceOrder"]==order
            assert c["text"]=="Нажми кнопку «Новости»"
            assert "fixture-" not in str(c)
            expect(loc("#draft")).to_have_value("Оставь черновик")
            expect(loc(".resourceTrail125")).to_contain_text("B → C")
        expect(loc("#chat")).to_be_visible()
        switch(1)
        page.fill("#draft","Оставь черновик")
        expect(card).to_be_visible()
        expect(loc(".resourceTrail125")).to_contain_text("A → B")
        expect(loc(".resourceTrail125 svg")).to_have_count(0)
        for action in ["choose","skip"]:button(action).evaluate("e=>e.click()")
        assert ev("!calls.length&&!chatCalls.length")
        button("choose").click()
        for title in ["Регулярные квоты","Стартовые и пробные","Другие условия"]:expect(card).to_contain_text(title)
        slot("cf_image").locator("button").click()
        expect(card).to_contain_text("QA account page")
        choose("hf_image","fixture-deny")
        button("check").evaluate("e=>e.click()")
        assert ev("!calls.some(c=>c.action==='check')")
        button("check").click()
        expect(card).to_contain_text("Нет проверенных ключей")
        assert "fixture-deny" not in card.text_content() and not ev("chatCalls.length")
        slot("hf_image").locator("input[type=password]").fill("fixture-deny")
        choose("horde_image");choose("cf_image")
        button("check").click()
        expect(card).to_contain_text("Заполни поля")
        slot("cf_image").locator("input[type=password]").first.fill("qa-id")
        for w,h in [(1280,800),(940,590)]:
            page.set_viewport_size(dict(width=w,height=h))
            assert card.evaluate("e=>e.scrollWidth<=e.clientWidth+1&&e.closest('#messages').scrollWidth<=e.closest('#messages').clientWidth+1")
        button("check").click()
        assert len(consent)==1 and ev("calls.filter(c=>c.action==='check').length===1")
        button("check").click()
        received("images",1,"retry",["horde_image","cf_image"])
        assert len(consent)==2
        assert ev("calls.filter(c=>c.volunteerConsent).length===1&&calls.at(-1).hasAccount")
        switch(2);button("choose").click()
        expect(card).to_contain_text("При проверке расходуется квота")
        expect(card).to_contain_text("Квота исчерпана")
        choose("brave");button("check").click()
        expect(card).to_contain_text("Подключено для следующих запросов")
        button("skip").click()
        switch(8);expect(card).to_have_count(0)
        expect(loc(".resourceTrail125").last).to_contain_text("C → D")
        switch(2);expect(card).to_have_count(0);assert ev("chatCalls.length===1")
        switch(3);button("models").click()
        expect(loc("#modelsView")).to_be_visible()
        loc("#inCloud112").click()
        expect(loc("#searchKeys125 .serviceCard125")).to_have_count(2)
        expect(loc("#searchKeys125 .serviceCard125").first).to_contain_text("Brave Search")
        for label in ["При проверке расходуется квота","Ключ не принят","Квота исчерпана","№1","№2"]:
            expect(loc("#searchKeys125")).to_contain_text(label)
        expect(loc('#searchKeys125 [data-service="tavily"] [data-op="prefer"]')).to_be_visible()
        loc("#talk112").click()
        button("local").click()
        received("llm",3,"local",[])
        switch(4);button("skip").click();received("search",4,"skip",[])
        switch(5);expect(card).to_contain_text("Продовжити без генерації зображень")
        button("skip").click();received("images",5,"skip",[])
        switch(6);expect(card).to_contain_text("Choose services")
        button("choose").click();choose("tavily")
        ev("window.hold=true")
        button("check").click()
        expect(button("check")).to_be_disabled()
        switch(7);ev("window.hold=false;window.pendingCheck()")
        assert ev("chatCalls.length===4")
        button("choose").click();choose("qa");button("check").click()
        received("llm",7,"retry",["qa"])
        expect(loc("#active")).to_have_value("qa")
        assert ev("chatCalls.length===5")
        assert not errors,errors
        print("OK • trusted chat UI, 3 layers, 8 sessions, 5 resumes, Brave + Tavily, account and Horde consent, key masking, quota/status, draft, history, stale replies, current model, 2 widths, synthetic host")
    finally:browser.close()
