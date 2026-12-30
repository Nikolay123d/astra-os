"""Offline RC12.1 document layout and genuine browser clicks. No network or user profile."""
import json, os, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
web = (root / "out/win1221/release" if "--stage" in sys.argv else root) / "web"
read = lambda file: (web / file).read_text("utf8")
html = re.sub(r"<script\b.*?</script>|<meta http-equiv=.*?>", "", read("index.html"), flags=re.S)
html = re.sub(r'<link rel="stylesheet" href="([\w.-]+\.css)">', lambda m:"<style>"+read(m[1])+"</style>", html)
app, aurora = read("app.js"), read("aurora.js")
js = app[app.index("function node("):app.index("function rpc(")]
js += app[app.index("function turn122("):app.index("const frame=")]
js += app[app.index("const startup119="):app.index("let warmed118=")]
js += aurora[aurora.index(" function inline("):aurora.index(" function level(")]
exe = next((x for local in (Path.home()/"AppData/Local", Path(os.environ.get("LOCALAPPDATA",".")), Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH","ms-playwright")).parent)
            for x in (local/"ms-playwright").glob("chromium_headless_shell-*/**/chrome-headless-shell.exe")), None)
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, executable_path=exe, args=["--disable-gpu","--disable-background-networking","--renderer-process-limit=1"])
    try:
        cx = browser.new_context(offline=True, service_workers="block", reduced_motion="reduce")
        page = cx.new_page()
        page.route("**/*", lambda route: route.abort())
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content(html)
        page.evaluate("""()=>{
          const $=id=>document.getElementById(id),stopping=false,working=false;
          const sid="m",sessions=[{id:sid,messages:[]}];
        """+js+r"""
          window.Aurora113={stage122,language1221};
          $("gate").hidden=true;$("chat").hidden=false;
          document.body.classList.add("noMotion113");
          document.body.dataset.theme="aurora";
          $("draft").value="preserved";
          $("send").onsubmit=e=>{
            e.preventDefault();
            window.result=takeRecovery1221(e.target,$("draft").value);
          };
          const section=node("section","");section.className="assistant";$("messages").append(section);
          window.draw=(lang,pending=false)=>{
            window.task?.end();
            loading119("voice","Подготовка голоса");
            $("latency").textContent="Previous · 99.87 s";
            window.task=turn122();
            task.update({document119:"review",done:1,planned:3,documentLanguage:lang});
            const entries=["fetched","unverified","unavailable"].map((status,i)=>({status,id:"S"+(i+1),tier:"tier_2_web",url:"https://example.org/article#"+i,title:"[нет данных]",note:"Без прямого посилання в тексті"}));
            const m={role:"assistant",text:"A document body.\n\n| A | B |\n|---|---|\n| 1 | 2 |",
              explanation:"Summary · ".repeat(24),draft:"b".repeat(32),resumable:true,
              file:pending?null:{format:"txt",size:2500,suggested:"a-very-long-name-".repeat(4)+".txt"},documentLanguage:lang,
              document:{done:pending===true?1:3,planned:3},toolStatus:{search:"verified",export:pending?"unavailable":"saved"},
              sourceManifest:{id:(typeof pending==="string"?pending:"a").repeat(16),version:3,entries}};
            sessions[0].messages=[m];section.replaceChildren();format(section,m);
          };
        }""")
        for w,h,lang,label in [(920,620,"uk","Наступний розділ"), (1280,800,"en","Write the next chapter"), (1536,864,"ru","Следующая глава")]:
            page.set_viewport_size(dict(width=w,height=h))
            page.evaluate("draw",lang)
            page.wait_for_timeout(120)
            result=page.evaluate(r"""()=>{
              const $=id=>document.getElementById(id),box=el=>el.getBoundingClientRect();
              const areas=["head112","startup119","job122","messages","send","check119"].map(id=>box($(id)));
              const cards=[...document.querySelectorAll(".source120")];
              const separate=nodes=>nodes.every((b,i)=>b.height>0&&(!i||b.top>=nodes[i-1].bottom-.5));
              const controls=Array.from(document.querySelectorAll(".file117,.source120,.docWarning122,.explain1221"));
              const text=$("messages").innerText;
              return {
                separate:separate(areas)&&areas.at(-1).bottom<=innerHeight+1,
                progress:$("job122").textContent.includes("1/3")&&!$("latency").textContent.includes("99.87")&&text.includes("3/3"),
                one:$("messages").children.length===1&&controls.length===6&&controls.every(b=>b.closest(".assistant")===$("messages").firstElementChild),
                links:cards.length===3&&cards.every(b=>b.innerText.includes("https://example.org/article#"))&&!/нет данных|Без прямого посилання/.test(text),
                fit:$("messages").scrollWidth<=$("messages").clientWidth+1&&controls.every(b=>b.scrollWidth<=b.clientWidth+1),
                hit:controls.every(b=>{b.scrollIntoView({block:"center"});const q=box(b);return b.contains(document.elementFromPoint(q.x+q.width/2,q.y+q.height/2))})
              }
            }""")
            print(json.dumps({"width":w,"height":h,"lang":lang,**result}),flush=True)
            assert all(result.values()), result
            button = page.get_by_role("button", name=label, exact=True)
            assert not button.count()
            page.evaluate("lang=>{window.result=null;draw(lang,true)}",lang)
            button.click(timeout=2500)
            assert page.evaluate("window.result") == dict(doc_id="b"*32,manifest_id="a"*16)
            assert page.locator("#draft").input_value() == "preserved"
            for attempt in ("c", "d"):
                page.evaluate("([lang,k])=>{window.result=null;draw(lang,k)}",[lang,attempt])
                assert not button.count()
                retry = dict(ru="Повторить экспорт", uk="Повторити експорт", en="Retry export")[lang]
                page.get_by_role("button", name=retry, exact=True).click(timeout=2500)
                assert page.evaluate("window.result") == dict(doc_id="b"*32,manifest_id=attempt*16)
                assert page.locator("#draft").input_value() == "preserved"
            page.evaluate("task.end()")
            assert page.locator("#job122").is_hidden()
        assert not errors, errors
    finally:
        browser.close()
