"""RC7. Feed parsed RU/UK commands into a fresh local-only WebView2 test."""
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from unittest.mock import patch

import test_webview111 as embedded


def run():
    k=ctypes.windll.kernel32
    k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
    free=int(subprocess.check_output(["node","-p","require('node:os').freemem()"]))
    tmp_free=shutil.disk_usage(tempfile.gettempdir()).free
    print("Available RAM / disk MiB",free>>20,tmp_free>>20,flush=True)
    if free < 650*1024**2 or tmp_free < 400*1024**2:
        raise SystemExit("Insufficient RAM or disk space for isolated WebView2")
    out=embedded.SRC/"out"/"smoke117"
    out.mkdir(exist_ok=True)
    commands=json.loads(subprocess.check_output(["node",embedded.SRC/"test_117_browser.js","--fixture"]))
    assert commands[1][0:2]==["navigate","https://example.com"]
    commands[1][1]="PAGE"
    assert all(c[0] not in ("site","siteNew") and (c[0]!="navigate" or c[1]=="PAGE") for c in commands)
    embedded.CASES=commands
    embedded.OUT=out
    embedded.HTML=embedded.HTML.replace('<input type="search" aria-label="Поиск">',
        '<input id="distractor" type="text"><input id="target" type="text" aria-label="Пошук">').replace('>Поиск</button>','>Пошук</button>')
    # Another input has focus at the moment of typeSearch. Check the actual contents of both.
    embedded.HARNESS=embedded.HARNESS.replace('try{message=await Execute111(input[0],input[1],browserGeneration);}',r"""
                try{
                    if(input[0]=="typeSearch")await page.CoreWebView2.ExecuteScriptAsync("document.getElementById('distractor').focus()");
                    message=await Execute111(input[0],input[1],browserGeneration);
                    if(input[0]=="typeSearch"){
                        var confirmed=await page.CoreWebView2.ExecuteScriptAsync("document.getElementById('target').value==='Фільми жахів' && document.getElementById('distractor').value===''");
                        if(confirmed!="true")throw new Exception("Target or unrelated text field mismatch");
                    }
                }
    """)
    assert "Target or unrelated" in embedded.HARNESS
    read=Path.read_text
    launch=subprocess.run
    def isolated(path,*args,**kwargs):
        data=read(path,*args,**kwargs)
        if path.name=="ChatWindow.cs":data=data.replace("SendCatalog();",";")
        return data
    def link(args,**kwargs):
        if str(args[0]).endswith("csc.exe"):
            args=[*args,embedded.SRC/"Remote113.cs"]
        if str(args[0]).endswith("Runner.exe"):
            tmp=Path(kwargs["cwd"])
            assert "https://astra-fixture.test/search.html?q=" in (tmp/"BrowserCommands.cs").read_text("utf8")
            kwargs["timeout"]=105
            kwargs["env"]={**os.environ,"WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS":
                "--disable-background-networking --disable-gpu --renderer-process-limit=2 --disk-cache-size=4194304 --media-cache-size=2097152 --host-resolver-rules=MAP * ~NOTFOUND"}
            result=launch(args,**kwargs)
            print("Temporary runner and profile MiB",sum(f.stat().st_size for f in tmp.rglob("*") if f.is_file())>>20)
            return result
        return launch(args,**kwargs)
    with patch.object(Path,"read_text",isolated),patch.object(subprocess,"run",link):
        success=embedded.run_wv()
    report=json.loads((out/"webview-local.json").read_text("utf8"))
    return success and len(report["cases"])==len(commands)


if __name__=="__main__":
    raise SystemExit(0 if run() else 1)
