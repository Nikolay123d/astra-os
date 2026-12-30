"""Local UI contract only. No chat profile, prompts to APIs or installer execution."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent
WEB=ROOT/"web"
def text(name):
    return (WEB/name).read_text("utf8")

def compile_setup():
    csc=Path(os.environ["SystemRoot"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    src=(ROOT/"Setup.cs").read_text("utf8")
    assert src.count("return AskUser(prompt);")==2 and src.count("prompt.ShowDialog(this)")==1
    assert "bar.BringToFront()" in src and "bar.Visible=false;go.Text=" in src
    assert "Color.Transparent" not in src.split("void ButtonAt(",1)[1].split("void ToggleAudio(",1)[0]
    with tempfile.TemporaryDirectory(prefix="astra-rc12-layout-") as work:
        unit=Path(work)/"setup.cs"
        unit.write_text(src+"\npartial class Setup{static Blob[] parts={};}","utf8")
        refs=["System.Drawing","System.Windows.Forms","System.IO.Compression","System.IO.Compression.FileSystem","System.Core","Microsoft.CSharp"]
        subprocess.run([csc,"/nologo","/optimize+","/codepage:65001","/platform:x64","/target:winexe","/out:syntax-only.exe",
            *["/r:"+n+".dll" for n in refs],unit],cwd=work,check=True)
    print("C# setup compiled in isolation. No payload, installer UI or installation.",flush=True)

def layout():
    raw=text("index.html")
    raw=re.sub(r"<script\b.*?</script>|<meta http-equiv=.*?>","",raw,flags=re.S)
    raw=re.sub(r'<link rel="stylesheet" href="([\w.-]+\.css)">',lambda m:"<style>"+text(m[1])+"</style>",raw)
    js=text("aurora.js")
    snippet=js[js.index(" function inline("):js.index(" function level(")]
    app=text("app.js")
    factory=app[app.index("function node("):app.index("function rpc(")]
    css='body{--wall:none!important}'
    raw=raw.replace("</head>","<style>"+css+"</style></head>")
    checks=[]
    roots=[Path.home()/"AppData/Local",Path(os.environ["LOCALAPPDATA"])]
    exe=next((x for d in roots for x in (d/"ms-playwright").glob("chromium_headless_shell-*/**/chrome-headless-shell.exe")),None)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=exe,args=["--disable-gpu","--disable-background-networking","--renderer-process-limit=1"])
        context=browser.new_context(offline=True,service_workers="block",reduced_motion="reduce")
        page=context.new_page()
        page.route("**/*",lambda route:route.abort())
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.set_content(raw)
        page.evaluate("""() => {
        const $=id=>document.getElementById(id);
        """+factory+snippet+r"""
        $('gate').hidden=true;$('chat').hidden=false;
        document.body.classList.add('noMotion113');
        document.body.dataset.theme="aurora";
        $('title112').textContent="Проверка длинного заголовка заметки ".repeat(3);
        $('latency').textContent="Модель · 1,62 с";
        $('mode119').textContent="· Локально · Имя выбранной модели ".repeat(3);
        $('modalTitle').textContent="Обновление";
        const el=node("section","");el.className="assistant";$('messages').append(el);
        format(el,{role:"assistant",text:"## Сравнение #1\n| A | B | C | D | E | F |\n|---|---|---|---|---|---|\n| Данные | Ячейка | Слово | 1 | 2 | 3 |\n\n## Источники\nОбзор — раздел\nhttps://example.org/article#part",
            sources:[{title:"Обзор",note:"раздел",url:"https://example.org/article#part",status:"verified"}],
            toolStatus:{search:"verified",export:"unavailable"},sourceManifest:{id:"f".repeat(64),version:1}});
        }""")
        for w,h in [(1280,800),(920,620),(1536,864)]:
            page.set_viewport_size(dict(width=w,height=h))
            page.wait_for_timeout(200)
            result=page.evaluate("""() => {
             const $=id=>document.getElementById(id),box=el=>el.getBoundingClientRect();
             const visible=el=>{
               const b=box(el),hit=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);
               return b.height>0&&b.top>=0&&b.bottom<=innerHeight+1&&el.contains(hit)
             };
             const tbl=document.querySelector('.scrollTable120'),m=$('messages'),btn=document.querySelector('.source120');
             const areas=['aiInfo119','check119','submit','send'];
             const result={hints:areas.every(id=>visible($(id))),layout:box($('send')).bottom<=box($('check119')).top&&
               box($('aiInfo119')).bottom<=box(m).top&&$('check119').scrollWidth<=$('check119').clientWidth+1,
               table:tbl.querySelectorAll('th').length===6&&tbl.querySelectorAll('td').length===6&&m.scrollWidth<=m.clientWidth+1,
               sources:document.querySelectorAll('.source120').length===1&&btn.title.endsWith("#part")&&m.textContent.includes("Экспорт недоступен")};
             const dialogs=[$('modal'),$('modelDialog')];let modal=true;
             for(const el of dialogs){
               el.showModal();
               const style=getComputedStyle(el),back=getComputedStyle(el,'::backdrop');
               modal=modal&&visible(el)&&!style.backgroundColor.startsWith('rgba')&&Number(style.zIndex)>5000&&
                 back.backgroundColor.startsWith("rgba")&&parseFloat(back.backgroundColor.split(",").at(-1))>=.65;
               el.close();
             }
             result.modal=modal;return result
            }""")
            print(json.dumps({"width":w,"height":h,**result}),flush=True)
            checks.append(all(result.values()))
        browser.close()
        assert all(checks) and not errors,errors

if __name__=="__main__":
    compile_setup()
    layout()
