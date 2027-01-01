"""Image resource settings in offline Chromium, actual service layer in a temporary profile."""
from pathlib import Path
from urllib.parse import urlparse
import json,os,sys,socket,tempfile
from unittest.mock import patch
from playwright.sync_api import sync_playwright,expect
from test_126_img import Reply,HF,HO,TOKENS,MARKER,identity,SCOPE,api,services
web=Path(__file__).resolve().parent/"web"
def route_local(route):
    url=urlparse(route.request.url)
    name=url.path.removeprefix("/")
    if url.hostname=="astra.test" and "/" not in name and name.endswith((".js",".css","index.html")):
        path=web/name
        if name=="browser_intent.js" and not path.exists():path=web.parents[1]/name
        if path.is_file():return route.fulfill(path=path)
    route.abort()
bridge=r"""
if(window.top===window){
 localStorage.setItem("astra.3d","no");localStorage.setItem("astra.tour.112","seen");
 window.chrome??={};
 const listeners=[],profile={mode:"commands",providers:{qa:["QA","QA model"]},order:["qa"],states:{qa:"Не задан"},
    access118:{accepted:true,internet:false,pc:false},modules:{},wake:{},speech:{enabled:false,installed:false},
    sessions:[{id:"s1",title:"QA",messages:[{role:"user",text:"Нарисуй луну"},{role:"assistant",model:"QA",text:"QA",noSpeech:true,documentLanguage:"ru",
       resourceRequest:{id:"aabbccddeeff0001",layer:"images",active:true,completed:false,allowSkip:true,reason:"unconfigured"}}]}],entered:true,progress:{state:"idle"}};
 window.chrome.webview={
   addEventListener:(type,fn)=>{if(type==="message")listeners.push(fn)},
   postMessage:async line=>{
    if(!line.startsWith("rpc "))return;
    const {i,op,...args}=JSON.parse(line.slice(4));
    let payload=["init","commands"].includes(op)?profile:{items:[],models:[]};
    if(op==="keys125"||op==="resource125")payload=await window.offlineImages(args);
    else if(op==="chat")throw Error("A denied key must not start a generation.");
    const message="reply "+JSON.stringify({i,...payload});
    queueMicrotask(()=>listeners.forEach(listener=>listener({data:message})));
   }
 };
}
"""
exe=next((x for d in (Path.home()/"AppData/Local",Path(os.environ["LOCALAPPDATA"]))
          for x in (d/"ms-playwright").glob("chromium_headless_shell-*/**/chrome-headless-shell.exe")),None)
with tempfile.TemporaryDirectory() as test_home,sync_playwright() as pw:
    home=Path(test_home)
    browser=pw.chromium.launch(headless=True,executable_path=exe,args=["--disable-gpu","--disable-background-networking","--renderer-process-limit=1"])
    try:
        cx=browser.new_context(offline=True,service_workers="block",reduced_motion="reduce")
        page=cx.new_page()
        page.route("**/*",route_local)
        def local_check(payload):
            assert payload["action"] in ("check","status","remove")
            with patch.object(api.http.client,"HTTPSConnection") as factory,patch.object(api.ssl,"create_default_context",return_value=object()):
                if mode=="cf_access":
                    factory.return_value.getresponse.side_effect=[
                        Reply(200,dict(success=True,result=dict(status="active")),{}),
                        Reply(403,dict(success=False,errors=[dict(code=10000,message="Authentication error")]),{"cf-ray":"1234567890abcdef-PRG"})]
                if mode=="dns":factory.return_value.connect.side_effect=socket.gaierror(MARKER)
                if mode=="401":factory.return_value.getresponse.return_value=Reply(401,{"error":MARKER},{})
                if mode=="scope":factory.return_value.getresponse.return_value=Reply(200,identity(scoped=[]),{})
                if mode=="ok":factory.return_value.getresponse.return_value=Reply(200,identity(**{"global":[SCOPE],"scoped":[]}),{})
                if mode=="heartbeat":factory.return_value.getresponse.return_value=Reply(200,{"message":"OK"},{})
                reply=services.manage(home,payload,True)
                if payload["action"]=="check" and mode!="dns":
                    assert factory.return_value.request.call_args.args[0]=="GET"
                assert not any(token in str(reply) for token in (*TOKENS.values(),MARKER))
                return reply
        mode="scope"
        page.expose_function("offlineImages",local_check)
        page.add_init_script(bridge)
        errors=[]
        page.on("pageerror",lambda e: errors.append(type(e).__name__))
        confirmations=[]
        def consent(d):
            if "без регистрации" in d.message and "публич" in d.message:
                confirmations.append(True)
                if len(confirmations)==1:return d.dismiss()
            return d.accept()
        page.on("dialog",consent)
        page.set_default_timeout(6500)
        page.goto("https://astra.test/index.html")
        click=page.click
        loc=page.locator
        expect(loc("#chat")).to_be_visible()
        page.fill("#draft","Оставь черновик")
        click("#models");click("#imagesTab125")
        anon=loc('[data-service="horde_anon_image"]')
        expect(anon).to_be_visible()
        expect(loc("#imageKeys125")).to_contain_text("4 поставщика · 5 способов подключения")
        expect(loc("#imageKeys125 [data-service]").first).to_have_attribute("data-service","horde_anon_image")
        expect(anon.locator("input")).to_have_count(0)
        enable=anon.locator('[data-op="check"]')
        enable.evaluate("el=>el.click()")
        assert not confirmations
        enable.click()
        expect(anon).to_contain_text("Подключение отменено")
        assert len(confirmations)==1 and not services._read(home)
        mode="heartbeat"
        enable.click()
        expect(anon.locator(".serviceHead125 span")).to_contain_text("Подключён")
        assert len(confirmations)==2 and services._read(home)=={"horde_anon_image":{"volunteerConsent":True}}
        anon.locator('[data-op="remove"]').click()
        expect(anon).to_contain_text("режим AI Horde отключён")
        assert not services._read(home)
        mode="cf_access"
        import secrets
        cf=loc('[data-service="cf_image"]')
        expect(cf).to_contain_text("Workers AI Read")
        expect(cf).to_contain_text("Zone ID")
        cf_fields=cf.locator("input[type=password]")
        expect(cf_fields).to_have_count(2)
        cf_account=secrets.token_hex(16)
        cf_key="cfut_"+secrets.token_urlsafe(34)
        cf_fields.nth(0).fill(cf_account)
        cf_fields.nth(1).fill(cf_key)
        cf.locator('[data-op="check"]').click()
        expect(cf.locator(".serviceHead125 span")).to_contain_text("HTTP 403")
        expect(cf.locator('[role=status]')).to_contain_text("Токен активен")
        expect(cf.locator('[role=status]')).to_contain_text("cf-ray")
        for i in range(2):expect(cf_fields.nth(i)).to_have_value("")
        assert not services._read(home)
        assert not any(s in page.locator("body").inner_text() for s in (cf_account,cf_key))
        mode="scope"
        def submit(slot,expected,key=None):
            panel=loc('[data-service="'+slot+'"]')
            expect(panel.locator("input")).to_have_attribute("type","password")
            panel.locator("input").fill(key or TOKENS[slot])
            panel.locator('[data-op="check"]').click()
            expect(panel.locator(".serviceHead125 span")).to_contain_text(expected)
            expect(panel.locator("input")).to_have_value("")
            expect(panel.locator('[data-op="check"]')).to_be_enabled()
            body=page.locator("body").inner_text()
            assert not any(s in body for s in (*TOKENS.values(),MARKER))
            return panel
        hf=submit(HF,"Нет права")
        expect(hf).to_contain_text("HTTP 200")
        expect(hf).to_contain_text("Make calls to Inference Providers")
        assert not services._read(home)
        mode="dns"
        horde=submit(HO,"Ошибка DNS")
        for marker in ["HTTP-код не получен","VPN","CORS","прокси"]:expect(horde).to_contain_text(marker)
        mode="ok"
        hf=submit(HF,"Подключён")
        assert services._read(home)[HF]["key"]==TOKENS[HF]
        mode="401"
        hf=submit(HF,"HTTP 401","hf_"+"X"*26)
        assert services._read(home)[HF]["key"]==TOKENS[HF]
        expect(hf).to_contain_text("Сохранённый ключ не заменён")
        click("#talk112")
        page.evaluate('()=>{sid="s1";render()}')
        mode="scope"
        click('[data-action="choose"]')
        expect(loc('[data-slot="horde_anon_image"]')).to_be_visible()
        expect(loc('[data-slot="horde_anon_image"] input[type=password]')).to_have_count(0)
        expect(loc('[data-slot="horde_anon_image"] input[type=checkbox]')).not_to_be_checked()
        row=loc('[data-slot="hf_image"]')
        row.locator("input[type=checkbox]").check()
        row.locator("input[type=password]").fill(TOKENS[HF])
        click('[data-action="check"]')
        expect(row.locator('[role=status]')).to_contain_text("HTTP 200")
        expect(row.locator('[role=status]')).to_contain_text("нет права")
        expect(loc("#draft")).to_have_value("Оставь черновик")
        assert not errors,errors
        print("OK • Chromium + isolated credentials store • anonymous opt-in, refusal, removal / missing scope / DNS / acceptance / 401 replacement / chat rejection • GET stub only")
    finally:browser.close()
