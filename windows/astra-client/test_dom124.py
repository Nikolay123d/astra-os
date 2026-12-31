"""Packaged DOM actions on synthetic local documents. No accounts, external requests or profile."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

source=(Path(__file__).parent/"web/intent_dom.js").read_text("utf8")
exe=next((x for d in (Path.home()/"AppData/Local",Path(os.environ["LOCALAPPDATA"]))
          for x in (d/"ms-playwright").glob("chromium_headless_shell-*/**/chrome-headless-shell.exe")),None)
checks=0
def call(action,arg="",state="VERIFIED"):
    global checks
    value=page.evaluate(source,dict(action=action,arg=arg))
    assert value["state"]==state,(action,arg,state,value)
    checks+=1
    return value
def fixture(text):
    page.set_content('<!doctype html><meta charset="utf-8">'+text)
def click(label,outcome="VERIFIED"):
    xy=call("click",label)
    page.mouse.move(xy["x"],xy["y"])
    call("pointerCheck")
    page.mouse.click(xy["x"],xy["y"])
    result=call("pointerOutcome","last",outcome)
    if outcome=="VERIFIED":assert result.get("confirmed") is True
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=exe,args=["--disable-gpu","--disable-background-networking","--renderer-process-limit=1"])
    try:
        cx=browser.new_context(offline=True,service_workers="block",viewport={"width":800,"height":480})
        page=cx.new_page()
        page.route("**/*",lambda r:r.fulfill(content_type="text/html",body="<html></html>"))
        page.goto("https://fixture.invalid/start")
        fixture('<button aria-controls="panel" onclick="panel.hidden=false"><span>Подборка ужасов</span> <span>24</span></button><div hidden id="panel">Выбрано</div>')
        click("подборку ужасов")
        assert page.locator("#panel").is_visible()
        fixture('<a href="/horror"><h2>Подборка ужасов</h2>20 фильмов</a>')
        assert call("click","подборку ужасов")["link"]=="https://fixture.invalid/horror"
        fixture('<button onclick="this.remove()">Новая подборка ужасов</button>')
        click("новую подборку ужасов")
        fixture('<button role="tab" onclick="this.setAttribute(\'aria-selected\',true)">Добірка жахів</button>')
        click("добірку жахів")
        fixture('<div id="host"></div>')
        page.evaluate("""()=>{host.attachShadow({mode:'open'}).innerHTML='<div style="height:920px"></div><button><b>Новые серии</b></button>';
          const b=host.shadowRoot.querySelector('button');window.count=0;b.onclick=()=>{window.count++;b.ariaPressed='true'}}""")
        click("новые серии")
        assert page.evaluate("window.count") == 1
        fixture('<div id="host"></div><button>Пример</button>')
        page.evaluate("""()=>host.attachShadow({mode:'open'}).innerHTML='<input type=password>'""")
        call("click","пример","PERMISSION_REQUIRED")
        fixture('<div id="host"></div>')
        call("click","поздняя кнопка","NOT_READY")
        page.evaluate("""()=>host.innerHTML='<button onclick="this.remove()">Поздняя кнопка</button>'""")
        click("поздняя кнопка")
        fixture('<button>Подборка ужасов</button>'*2)
        call("click","подборку ужасов","NEEDS_CLARIFICATION")
        fixture('<button disabled>Подборка ужасов</button>')
        call("click","подборку ужасов","FAILED")
        fixture('<button>Подборка ужасов</button><div style="position:fixed;inset:0"></div>')
        call("click","подборку ужасов","FAILED")
        fixture('<button><span>Подборка ужасов</span> Купить</button>')
        call("click","подборку ужасов","PERMISSION_REQUIRED")
        fixture('<div role="dialog">Подтвердите пароль</div><button>Подборка ужасов</button>')
        call("click","подборку ужасов","FAILED")
        fixture('<button onclick="window.count++">Открыть рекомендации</button>')
        page.evaluate("window.count=0")
        click("Открыть рекомендации","FAILED")
        assert page.evaluate("window.count") == 1
        xy=call("click","Открыть рекомендации")
        page.evaluate('document.querySelector("button").disabled=true')
        call("pointerCheck",state="FAILED")
        fixture('<details><summary>Описание фильма</summary>Фильм</details>')
        click("Описание фильма")
        fixture('<div style="height:2000px"></div><div role="dialog" style="position:fixed;inset:0"><my-list id="pane" style="display:block;overflow:auto;height:160px"><div style="height:1400px">Выбор</div></my-list></div>')
        assert call("down","small")["y"]==38
        assert page.evaluate("scrollY")==0 and page.evaluate("pane.scrollTop")==38
        assert call("bottom")["y"]==1240
        assert call("top")["y"]==0
        fixture('<div data-player style="position:relative;width:300px;height:176px"><video muted width=300 height=176></video><button style="position:absolute;inset:0">Play</button></div>')
        page.evaluate("""()=>{const canvas=document.createElement("canvas"),ctx=canvas.getContext("2d");
          window.streamTimer=setInterval(()=>ctx.fillRect(0,0,40,40),50);
          window.v=document.querySelector("video");v.srcObject=canvas.captureStream(12)}""")
        first=call("play")["time"]
        page.wait_for_function("t=>v.currentTime>t",arg=first,timeout=5000)
        call("checkplay",first)
        call("pause")
        assert page.evaluate("v.paused")
        assert abs(call("volume","70")["volume"]-.7)<.001
        call("volume","-4","FAILED")
        call("mute")
        assert page.evaluate("v.muted")
        page.evaluate('clearInterval(streamTimer);v.srcObject.getTracks().forEach(t=>t.stop())')
        print("Verified",checks,"DOM responses, including trusted mouse events, modal scroll and silent local video.")
    finally:browser.close()
