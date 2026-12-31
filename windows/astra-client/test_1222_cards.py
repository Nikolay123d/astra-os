"""RC12.2 desktop geometry in an offline ephemeral Chromium context.
Cards and timers come from the shipping web code, data are synthetic.
"""
import json, os, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
stage = "--stage" in sys.argv
web = (root / "out/win1222/release" if stage else root) / "web"
def read(file):
    return (web/file).read_text("utf8")

html = re.sub(r"<script\b.*?</script>|<meta http-equiv=.*?>", "", read("index.html"), flags=re.S)
html = re.sub(r'<link rel="stylesheet" href="([\w.-]+\.css)">', lambda m:"<style>"+read(m[1])+"</style>", html)
app, aurora = read("app.js"), read("aurora.js")
js = app[app.index("function node("):app.index("function rpc(")]
js += app[app.index("function turn122("):app.index("const frame=")]
js += app[app.index("const startup119="):app.index("let warmed118=")]
js += aurora[aurora.index(" function inline("):aurora.index(" function level(")]
exe = next((x for local in (Path.home()/"AppData/Local",Path(os.environ.get("LOCALAPPDATA",".")))
            for x in (local/"ms-playwright").glob("chromium_headless_shell-*/**/chrome-headless-shell.exe")),None)
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True,executable_path=exe,args=["--disable-gpu","--disable-background-networking","--renderer-process-limit=1"])
    try:
        cx = browser.new_context(offline=True,service_workers="block",reduced_motion="reduce")
        page = cx.new_page()
        page.route("**/*",lambda route:route.abort())
        errors = []
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.set_content(html)
        page.evaluate("""()=>{
          const $=id=>document.getElementById(id),stopping=false,working=false;
        """+js+r"""
          window.Aurora113={stage122,language1221};
          $("gate").hidden=true;$("chat").hidden=false;
          document.body.classList.add("noMotion113");
          document.body.dataset.theme="aurora";
          window.draw=lang=>{
            const task=turn122();
            task.update({document119:"review",documentLanguage:lang});
            const data={id:"e".repeat(16),version:3,search_used:false,entries:[]};
            const area=$("messages");
            area.replaceChildren();
            const render=(text,record,extra={})=>{
              const section=node("section","");section.className="assistant";area.append(section);
              format(section,{role:"assistant",text,documentLanguage:lang,toolStatus:{search:"unavailable",export:"unused"},sourceManifest:record,...extra});
            };
            render("X",data,{noSpeech:true,failedDocument:true,document:{done:0,planned:1}});
            render("Y",{...data,mode:"search_unavailable_llm_fallback",reason:"timeout"});
            const row={url:"https://example.org/article#section",id:"S1",status:"cached",fetched_at:"2024-12-10T12:00:00Z",excerpt:"Test text",title:"A ".repeat(110)};
            render("Z",{...data,checkedAt:"2025-11-12T12:10:00Z",entries:[row],cache_hit:true},{toolStatus:{search:"cached"}});
            const box=el=>el.getBoundingClientRect();
            const visible=["job122","messages","send","check119"].map(id=>box($(id)));
            const targets=Array.from(area.querySelectorAll(".source120,.toolInfo120>span"));
            const result={
              review:$("job122").innerText,
              separate:visible.every((b,i)=>b.height>0&&(!i||b.top>=visible[i-1].bottom-.5)),
              fit:area.scrollWidth<=area.clientWidth+1&&targets.every(n=>n.scrollWidth<=n.clientWidth+1),
              hit:targets.length>4&&targets.every(n=>{n.scrollIntoView({block:"center"});const q=box(n);return n.contains(document.elementFromPoint(q.x+q.width/2,q.y+q.height/2))}),
              lines:Array.from(area.children,el=>el.innerText)
            };
            task.end();
            return result
          };
        }""")
        for w,h,lang,review,speak,model,cache in [
            (920,620,"uk","Звіряю","Озвучити","Відповідь моделі без перевірки","Із кешу"),
            (1280,800,"en","Reviewing","Read aloud","Model answer not verified","From cache"),
            (1536,864,"ru","Проверяю","Озвучить","Ответ модели без проверки","Из кэша"),
        ]:
            page.set_viewport_size(dict(width=w,height=h))
            result = page.evaluate("draw",lang)
            lines = result.pop("lines")
            assert len(lines)==3 and speak not in lines[0] and "0/1" not in lines[0]
            assert model in lines[1] and speak in lines[1]
            assert all(x in lines[2] for x in [cache,"2024","2025"])
            assert result["review"].startswith(review) and page.locator("#job122").is_hidden()
            assert all(result.values()), result
            print(json.dumps(dict(width=w,height=h,language=lang,stage=stage,**result)),flush=True)
        assert not errors,errors
    finally:
        browser.close()
