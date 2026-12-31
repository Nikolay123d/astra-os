"""Preview the shipping in-flow generation row with synthetic events. No external traffic or host."""
import base64, os, re, sys, json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
web=Path(__file__).resolve().parent/"web"
def read(name):return (web/name).read_text("utf8")
html=re.sub(r"<script\b.*?</script>|<meta http-equiv=.*?>","",read("index.html"),flags=re.S)
html=re.sub(r'<link rel="stylesheet" href="([\w.-]+\.css)">',lambda m:"<style>"+read(m[1])+"</style>",html)
app=read("app.js");ui=read("aurora.js")
js=app[app.index("function node("):app.index("function rpc(")]+ui[ui.index(" function inline("):ui.index(" function level(")]
exe=next((x for local in (Path.home()/"AppData/Local",Path(os.environ["LOCALAPPDATA"]))
          for x in (local/"ms-playwright").glob("chromium_headless_shell-*/**/chrome-headless-shell.exe")),None)
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=exe,args=["--disable-gpu","--disable-background-networking","--renderer-process-limit=1"])
    try:
        cx=browser.new_context(offline=True,service_workers="block")
        page=cx.new_page()
        page.route("**/*",lambda route:route.abort())
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.set_default_timeout(3700)
        page.set_content(html)
        ev=page.evaluate
        ev('''()=>{
          const $=window.$=id=>document.getElementById(id);
        '''+js+'''
          document.body.dataset.theme="aurora";
          $("chat").hidden=false;$("gate").hidden=true;$("chat").dataset.view="chat";
          $("draft").value="Черновик";
          window.start=(kind,language)=>{
             window.actions=[];
             window.card=skeleton124({kind,language,onPause:p=>{actions.push(p)}});
          };
          window.check=()=>{
             const r=el=>el.getBoundingClientRect(),a=r($("messages")),c=r(card.el);
             return [card.el.parentNode===$("messages"),c.left>=a.left,c.right<=a.right,
                     a.bottom<=r($("send")).top,$("messages").scrollWidth<=$("messages").clientWidth+1,
                     $("draft").value==="Черновик",getComputedStyle(card.el).position==="static",
                     card.el.scrollWidth<=card.el.clientWidth+1];
          };
        }''')
        loc=page.locator
        card=loc(".generation124")
        pause=loc(".pause124")
        steps=0
        for w,h in [(1280,800),(900,540),(800,450)]:
            page.set_viewport_size(dict(width=w,height=h))
            for kind,lang,heading in [("both","ru","Генерация документа и фото"),("document","uk","Створення документа"),("photo","en","Photo search")]:
                ev("([k,l])=>start(k,l)",[kind,lang])
                expect(card).to_have_count(1)
                expect(loc(".generationHead124 strong")).to_have_text(heading)
                expect(loc(".generationCount124")).to_be_hidden()
                assert "%" not in card.inner_text()
                assert loc(".generationPaper124").is_visible()==(kind!="photo")
                assert loc(".generationPhoto124").is_visible()==(kind!="document")
                ev('()=>card.update({document119:"outline",done:1,planned:3})')
                expect(loc(".generationCount124")).to_have_text("1/3")
                assert all(ev("check()")),ev("check()")
                if "--preview" in sys.argv and kind=="both":
                    print(base64.b64encode(card.screenshot()).decode("ascii"))
                    break
                ev('()=>card.update({document119:"compress",part:2,parts:9})')
                expect(loc(".generationStage124")).to_contain_text("2/9")
                ev('()=>card.update({document119:"review",document:{done:2,planned:3}})')
                expect(loc(".generationCount124")).to_have_text("2/3")
                expect(loc(".generationStage124")).not_to_contain_text("2/9")
                pause.click()
                expect(pause).to_be_disabled()
                assert not ev('card.el.classList.contains("paused124")')
                ev('()=>card.update({paused:true})')
                assert ev('card.el.classList.contains("paused124")')
                pause.click()
                ev('()=>card.update({paused:false})')
                assert ev("actions")==[True,False]
                controls=loc(".generationControls124 button")
                controls.nth(1).click()
                expect(loc(".generationData124")).to_be_visible()
                ev('()=>card.update({providers:[{provider:"QA",http_status:429,error:"<script>",request_url:"https://example.org/"+"b".repeat(900)}]})')
                expect(loc(".generationData124 code")).to_be_visible()
                assert loc(".generationData124 a,.generationData124 script").count()==0
                controls.nth(2).click()
                expect(loc(".generationLog124")).to_be_visible()
                ev('()=>card.update({sourceManifest:{providers:[{provider:"QA",http_status:200,count:3}]}})')
                expect(loc(".generationData124")).to_contain_text("HTTP 200")
                assert "429" not in loc(".generationData124").inner_text()
                assert all(ev("check()")),ev("check()")
                ev('()=>card.update({document119:"image125",kind:"photo",queue:{queue_position:889,wait_time:1291}})')
                expect(loc(".generationCount124")).to_be_hidden()
                expect(loc(".generationStage124")).to_contain_text("889")
                expect(loc(".generationStage124")).to_contain_text("22")
                expect(loc(".generationStage124")).not_to_contain_text("%")
                assert all(ev("check()")),ev("check()")
                ev('()=>card.end()')
                ev('()=>card.update({done:3,planned:3})')
                expect(card).to_have_count(0)
                steps+=1
            if "--preview" in sys.argv:break
        assert not errors,errors
        if "--preview" not in sys.argv:
            page.emulate_media(reduced_motion="reduce")
            ev('()=>start("document","en")')
            assert ev('getComputedStyle(document.querySelector(".generationBody124"),"::after").animationName')=="none"
            ev('()=>card.end()')
            assert card.count()==0
            print(json.dumps({"combinations":steps,"geometry":True,"liveDiagnostics":True,"confirmedPauseResume":True,"reducedMotion":True,"realRpc":False}))
    finally:browser.close()
