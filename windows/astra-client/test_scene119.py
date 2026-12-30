"""Render the production GLB on isolated WebGL, without an actual microphone.

python -B test_scene119.py [out/win119/release/web]
"""
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import sync_playwright

from scene119 import headset

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out/win119/headset"
HOST = "https://local.astra.invalid/"
SCENE = "astra_gideon_3d_overlay.html"


def check(web):
    OUT.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=OUT) as src, sync_playwright() as pw:
        staging = Path(src)
        for f in ("avatar.js", "overlay.js", "BufferGeometryUtils.js"):
            shutil.copyfile(web/f, staging/f)
        built = "function headset119(" in (staging/"avatar.js").read_text("utf8")
        if not built:
            headset(staging)
        assert "api.conversation119=" in (staging/"overlay.js").read_text("utf8")
        errors, shots = [], {}

        def asset(route):
            name = urlsplit(route.request.url).path[1:]
            if not route.request.url.startswith(HOST) or "/" in name:
                errors.append("Unexpected navigation")
                return route.abort()
            if name == "embedded":
                return route.fulfill(content_type="text/html", body=(
                    '<style>body{margin:0;background:#091320}iframe{display:block;border:0;width:100vw;height:100vh}</style>'
                    f'<iframe src="{SCENE}"></iframe>'))
            path = staging/name if (staging/name).exists() else web/name
            if not path.is_file():
                errors.append("Missing local file " + name)
                return route.abort()
            mime = {".glb":"model/gltf-binary", ".js":"text/javascript", ".html":"text/html", ".css":"text/css"}
            return route.fulfill(path=path,content_type=mime.get(path.suffix,"image/png"))

        exe = next((Path(os.getenv("LOCALAPPDATA", ""))/"ms-playwright").glob("chromium_headless_shell-*/**/chrome-headless-shell.exe"),None)
        if not exe and Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe").is_file():
            exe = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
        browser=pw.chromium.launch(executable_path=exe,headless=True,args=[
            "--disable-background-networking","--enable-unsafe-swiftshader","--use-angle=swiftshader"])
        try:
            page = browser.new_page(viewport={"width":600,"height":850},service_workers="block")
            page.route("**/*",asset)
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("console",lambda e:errors.append(e.text) if e.type=="error" else None)
            for kind in ("embedded","desktop"):
                page.goto(HOST+("embedded" if kind=="embedded" else SCENE))
                scene = page.frames[-1]
                scene.wait_for_function("() => window.AstraOverlay?.mixamo && !document.querySelector('.astra-loading')",timeout=45000)
                if kind=="desktop":
                    scene.evaluate("document.body.style.background='#091320'")

                def send(*lines):
                    page.evaluate("""lines=>{
                       const w=document.querySelector('iframe')?.contentWindow||window;
                       for(const l of lines)w.postMessage(l,location.origin);
                    }""",lines)

                def capture(label,on,seated=False):
                    scene.wait_for_function("""([on,seat])=>AstraOverlay.headset119===on &&
                         AstraOverlay.seated===seat && !AstraOverlay.loadError""",arg=[on,seated],timeout=15000)
                    page.wait_for_timeout(220)
                    key=kind+'-'+label
                    im=Image.open(io.BytesIO(page.screenshot(path=OUT/(key+'.png')))).convert("RGB")
                    crop=(140,228,436,459) if seated else (140,40,436,262)
                    lit=sum(1 for r,g,b in im.crop(crop).getdata() if r<145 and g>195 and b>183)
                    shots[key]={"headset":on,"seated":seated,"cyanPixels":lit}
                    print(key,lit,flush=True)
                    return lit

                send("speaking 0.6")
                off=capture("tts",False)
                send("mode talk","listening 0")
                on=capture("listen",True)
                assert on>off+180,(kind,on,off)
                send("speaking 0.72","office sit")
                capture("desk",True,True)
                send("office dismiss","mode patrol","idle 0 walk -1")
                capture("patrol",False)
                send("mode talk","playful 0")
                capture("resume",True)
                send("mode off","listening 0")
                assert capture("off",False)+180<on
            assert not errors,errors
            results={"staged":built, "engine":browser.version,"errors":errors,"shots":shots}
            (OUT/"result.json").write_text(json.dumps(results,indent=2),"utf8")
        finally:
            browser.close()


if __name__=="__main__":
    check(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"out/win119/release/web")
