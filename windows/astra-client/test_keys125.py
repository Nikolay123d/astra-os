"""RC12.5 model service panels. Real renderer, synthetic host, no credentials or network."""
from pathlib import Path
import os
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright,expect
web=Path(__file__).parent.resolve()/"web"
def route_local(route):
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
 const listeners=[],order=Array.from({length:7},(_,i)=>'cloud'+i);
 const profile={mode:"commands",providers:Object.fromEntries(order.map(id=>[id,[id,"QA Model"]])),
    order,states:Object.fromEntries(order.map(id=>[id,"Не задан"])),
    access118:{accepted:true,internet:false,pc:false},modules:{},wake:{},speech:{enabled:false,installed:false},
    sessions:[],entered:true,progress:{state:"idle"}};
 const services={
    tavily:{name:"Tavily",kind:"search",account:false,quota:"QA",url:"https://app.tavily.com/",connected:false},
    horde_image:{name:"AI Horde",kind:"image",model:"QA",account:false,connected:false,quota:"QA"},
    a:{name:"Image QA one",kind:"image",model:"QA",account:false,connected:false,quota:"QA"},
    b:{name:"Image QA two",kind:"image",model:"QA",account:true,connected:false,quota:"QA"}
 };
 let priority=[];
 window.calls=[];
 window.chrome.webview={
   addEventListener:(type,fn)=>{if(type==="message")listeners.push(fn)},
   postMessage:line=>{
    if(!line.startsWith("rpc "))return;
    const {i,op,slot,action,key,account,volunteerConsent}=JSON.parse(line.slice(4));
    let data=["init","commands"].includes(op)?profile:{items:[],models:[]};
    if(op==="keys125"){
      calls.push({action,slot,volunteerConsent,hasKey:!!key,hasAccount:!!account});
      data={ok:true,message:"OK"};
      if(action==="status") data={providers:services,order:priority};
      else if(action==="check"){
        if(key!=="dummy-test-value"||services[slot].account&&account!=="dummy-id")data={ok:false,message:"Ошибка "+key};
        else {
          services[slot].connected=true;
          if(slot!=="tavily"&&!priority.includes(slot))priority.push(slot);
        }
      } else if(action==="remove"){
        services[slot].connected=false;
        priority=priority.filter(x=>x!==slot);
      } else if(action==="prefer") priority=[slot,...priority.filter(x=>x!==slot)];
      else if(action!=="open")throw Error("Unexpected action");
    }
    const message="reply "+JSON.stringify({i,...data});
    queueMicrotask(()=>listeners.forEach(listener=>listener({data:message})));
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
        page.route("**/*",route_local)
        page.add_init_script(bridge)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        consent=[]
        def respond(d):
            if "добровольца" in d.message:
                consent.append(d.message)
                if len(consent)==1:return d.dismiss()
            d.accept()
        page.on("dialog",respond)
        page.set_default_timeout(3900)
        ev=page.evaluate
        page.goto("https://astra.test/index.html")
        click=page.click
        loc=page.locator
        expect(loc("#chat")).to_be_visible()
        page.fill("#draft","Оставь черновик")
        click("#models")
        ev('()=>{$("imagesTab125").click();$("inCloud112").click()}')
        assert ev("calls.length")==0
        click("#inCloud112")
        expect(loc("#slots112>div")).to_have_count(7)
        expect(loc("#searchKeys125")).to_contain_text("Поиск · Tavily")
        panel=lambda slot:loc('[data-service="'+slot+'"]')
        btn=lambda slot,action:panel(slot).locator('[data-op="'+action+'"]')
        key=lambda slot:panel(slot).locator("input").last
        expect(btn("tavily","open")).to_have_attribute("title","https://app.tavily.com/")
        ev('()=>document.querySelector("[data-op=open]").click()')
        assert ev("calls.length")==1
        btn("tavily","open").click()
        assert ev("calls.at(-1).action==='open'&&calls.at(-1).slot==='tavily'")
        key("tavily").fill("dummy-error-value")
        btn("tavily","check").click()
        expect(panel("tavily")).to_contain_text("Ошибка")
        expect(panel("tavily")).not_to_contain_text("dummy-error-value")
        expect(key("tavily")).to_have_value("")
        key("tavily").fill("dummy-test-value")
        btn("tavily","check").click()
        expect(panel("tavily")).to_contain_text("Подключён")
        click("#imagesTab125")
        expect(loc("#imageKeys125 .serviceCard125")).to_have_count(3)
        assert loc("#imageKeys125 input:not([type=password])").count()==0
        key("a").fill("dummy-test-value")
        key("b").fill("dummy-test-value")
        btn("a","check").click()
        expect(panel("a")).to_contain_text("Сгенерируй картинку")
        expect(key("b")).to_have_value("dummy-test-value")
        btn("b","check").click()
        expect(panel("b")).to_contain_text("идентификатор")
        panel("b").locator("input").first.fill("dummy-id")
        btn("b","check").click()
        expect(btn("b","prefer")).to_be_visible()
        btn("b","prefer").click()
        expect(panel("b")).to_contain_text("№1")
        expect(panel("a")).to_contain_text("№2")
        key("horde_image").fill("dummy-test-value")
        btn("horde_image","check").click()
        assert not ev("calls.some(c=>c.slot==='horde_image')")
        btn("horde_image","check").click()
        expect(panel("horde_image")).to_contain_text("Подключён")
        assert len(consent)==2 and ev("calls.some(c=>c.slot==='horde_image'&&c.volunteerConsent===true)")
        btn("a","remove").click()
        expect(panel("a")).to_contain_text("Не подключён")
        assert ev("calls.filter(c=>c.action!=='check').every(c=>!c.hasKey&&!c.hasAccount)")
        for w,h in [(1280,800),(920,590),(800,450)]:
            page.set_viewport_size(dict(width=w,height=h))
            for tab,target in [("inCloud112","providers112"),("imagesTab125","imageKeys125")]:
                click("#"+tab)
                expect(loc("#"+target+" .serviceCard125").first).to_be_visible()
                assert ev('''id=>[$(id),$("modelsView"),$("modelsView").querySelector(".tabs112")].every(e=>e.scrollWidth<=e.clientWidth+1)''',target),(w,h,tab)
        key("a").fill("temporary-dummy")
        click("#talk112")
        expect(loc("#imageKeys125 input")).to_have_count(0)
        expect(loc("#draft")).to_have_value("Оставь черновик")
        assert not errors,errors
        print("OK • trusted UI only, 7 regular slots + Tavily + image cascade, key masking, failure, priority, removal, cleanup, 6 geometry checks (synthetic RPC)")
    finally:browser.close()
