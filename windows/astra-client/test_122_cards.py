"""RC12 local UI geometry and lazy image loads. No profiles, network, or synthesis."""
import base64,json,os,re,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
STAGE="--stage" in sys.argv
WEB=(ROOT/"out"/"win122"/"release" if STAGE else ROOT)/"web"
read=lambda name:(WEB/name).read_text("utf8")
html=re.sub(r"<script\b.*?</script>|<meta http-equiv=.*?>","",read("index.html"),flags=re.S)
html=re.sub(r'<link rel="stylesheet" href="([\w.-]+\.css)">',lambda m:"<style>"+read(m[1])+"</style>",html)
app=read("app.js")
aurora=read("aurora.js")
js=app[app.index("function node("):app.index("function rpc(")]+app[app.index("function turn122("):app.index("const frame=")]
js+=app[app.index("const startup119="):app.index("let warmed118=")]
js+=aurora[aurora.index(" function inline("):aurora.index(" function level(")]
exe=next((x for local in (Path.home()/"AppData/Local",Path(os.environ["LOCALAPPDATA"]),Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH","ms-playwright")).parent) for x in (local/"ms-playwright").glob("chromium_headless_shell-*/**/chrome-headless-shell.exe")),None)
data=base64.b64encode((WEB/"orbit.png").read_bytes()).decode()
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=exe,args=["--disable-gpu","--disable-background-networking","--renderer-process-limit=1"])
    try:
        cx=browser.new_context(offline=True,service_workers="block",reduced_motion="reduce")
        page=cx.new_page()
        page.route("**/*",lambda route:route.abort())
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.set_content(html)
        page.evaluate("""image=>{
        const $=id=>document.getElementById(id),stopping=false,working=false;
        window.hits=[];
        const rpc=async(op,{key})=>{if(op!=="thumb117")throw Error(op);hits.push(key);return {jpg:image}};
        """+js+r"""
        window.Aurora113={stage122};
        $("gate").hidden=true;$("chat").hidden=false;
        document.body.classList.add("noMotion113");
        document.body.dataset.theme="aurora";
        $("title112").textContent="Тестовый заголовок ".repeat(6);
        $("latency").textContent="Previous · 99.87 s";
        loading119("voice","Подготовка голоса");
        loading119("model","Загрузка локальной модели");
        window.task=turn122();
        const section=node("section","");section.className="assistant";$("messages").append(section);
        window.draw=lang=>{
         task.update({document119:"review",done:1,planned:3,documentLanguage:lang});
         section.replaceChildren();
         const entries=["fetched","unverified","unavailable"].map((status,i)=>({status,id:"S"+(i+1),tier:"tier_2_web",url:"https://example.org/article#"+i,title:"A long multilingual heading ".repeat(4)}));
         format(section,{role:"assistant",text:"A document body.\n\n| A | B |\n|---|---|\n| 1 | 2 |",
         file:{format:"txt",size:2500,suggested:"a-very-long-name-".repeat(4)+".txt"},documentLanguage:lang,
         document:{done:2,planned:3},toolStatus:{search:"fetched",export:"partial"},
         sourceManifest:{id:"a".repeat(64),version:3,entries,sections:[{section:"Section 1",source:"S1"}]}});
        };
        window.photos=()=>{
          task.end();loading119("model","");loading119("voice","");
          section.replaceChildren();
          format(section,{role:"assistant",text:"Test grid",documentLanguage:"uk",toolStatus:{search:"verified"},pictures:Array.from({length:10},(_,i)=>({id:String(i),url:"https://example.org/"+i,title:"Card "+i,by:"Local fixture",license:"test"}))});
        };
        }""",data)
        for w,h,lang in [(920,620,"uk"),(1280,800,"en"),(1536,864,"ru")]:
            page.set_viewport_size(dict(width=w,height=h))
            page.evaluate("draw",lang)
            page.wait_for_timeout(120)
            result=page.evaluate("""()=>{
             const $=id=>document.getElementById(id),box=el=>el.getBoundingClientRect();
             const areas=["head112","startup119","job122","messages","send","check119"].map(id=>box($(id)));
             const cards=[...document.querySelectorAll(".source120")];
             const separate=nodes=>nodes.every((b,i)=>b.height>0&&(!i||b.top>=nodes[i-1].bottom-.5));
             const controls=Array.from(document.querySelectorAll(".file117,.source120,.docWarning122"));
             return {
                separate:separate(areas)&&areas.at(-1).bottom<=innerHeight+1,
                progress:$("job122").textContent.includes("1/3")&&!$("latency").textContent.includes("99.87")&&$("messages").textContent.includes("2/3"),
                split:cards.length===3&&cards.every(b=>separate([...b.children].map(box))&&b.innerText.includes("\\n")),
                fit:$("messages").scrollWidth<=$("messages").clientWidth+1&&controls.length===5&&controls.every(b=>b.scrollWidth<=b.clientWidth+1),
                hit:controls.every(b=>{b.scrollIntoView({block:"center"});const q=box(b);return b.contains(document.elementFromPoint(q.x+q.width/2,q.y+q.height/2))})
             }
            }""")
            print(json.dumps({"width":w,"height":h,"lang":lang,**result}),flush=True)
            assert all(result.values()),result
        page.evaluate("photos()")
        assert "Пошук · перевірено" in page.locator(".toolInfo120").inner_text()
        cards=page.locator(".images117 button")
        assert cards.count()==10
        for i in range(10):
            cards.nth(i).scroll_into_view_if_needed()
            try:page.wait_for_function("i=>document.querySelectorAll('.images117 img')[i].naturalWidth>0",arg=i,timeout=3000)
            except Exception:
                print("Index",i,"requests",page.evaluate("window.hits"),"errors",errors,"bounds",cards.nth(i).bounding_box(),page.locator("#messages").bounding_box())
                raise
        assert sorted(page.evaluate("hits"))==list(map(str,range(10)))
        assert page.locator("#job122").is_hidden() and page.locator("#startup119").is_hidden()
        assert not errors,errors
        print(json.dumps(dict(stage=STAGE,thumbnails=10,offline=True,fixture="local orbit.png",remotePhotos=False)))
    finally:browser.close()
