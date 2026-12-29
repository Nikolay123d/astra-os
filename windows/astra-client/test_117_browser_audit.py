"""Offline RC7 gates and optional disposable WebView2 handoff checks."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parent
out=root/"out"/"win117"
log=out/"audit-browser117.json"


def record(name,result):
    out.mkdir(exist_ok=True,parents=True)
    data=json.loads(log.read_text("utf8")) if log.exists() else {"revision":"1.1.1-rc7","tests":{}}
    result["timeUTC"]=datetime.now(timezone.utc).isoformat()
    data["tests"][name]=result
    log.write_text(json.dumps(data,ensure_ascii=False,indent=2),"utf8")
    print(name,json.dumps(result,ensure_ascii=False),flush=True)


def memory():
    return int(subprocess.check_output(["node","-p","require('node:os').freemem()"]))>>20


def offline():
    command=["python","-B","-X","utf8","../test_opera_match_core.py","-v"]
    p=subprocess.run(command,cwd=root,capture_output=True,encoding="utf8",errors="replace",timeout=120)
    output=p.stdout+"\n"+p.stderr
    passed=re.findall(r"^(test_\w+) .*? \.\.\. ok$",output,re.M)
    expected=set(re.findall(r"^    def (test_\w+)\(",(root.parent/"test_opera_match_core.py").read_text("utf8"),re.M))
    valid=p.returncode==0 and set(passed)==expected and len(passed)>=22 and "\nOK" in output
    record("chess",dict(command=" ".join(command),exitCode=p.returncode,passed=valid,
        cases=passed,scope="Offline. Native URL + document classifier on 14 static cases. Python controller with fake board, engine and clicks. No real account, captured screen or submitted move.",
        sources={s:hashlib.sha256((root.parent/s).read_bytes()).hexdigest() for s in ("test_opera_match_core.py","opera_match.py","opera_chess.py","OperaBoard.cs")}))
    if not valid:
        print(output[-1600:].replace(str(root.parent),"<project>"))
    if not valid:return False
    for file in ("test_intent111.js","test_intent113.js","test_intent116.js","test_117_browser.js"):
        result=subprocess.run(["node",file],cwd=root,capture_output=True,encoding="utf8",errors="replace",timeout=30)
        record(file,dict(command="node "+file,exitCode=result.returncode,passed=result.returncode==0,
                         scope="Node VM, RPC simulated. No live model or browser.",summary=result.stdout.strip() if not result.returncode else ""))
        if result.returncode:return False
    report=root/"out"/"smoke117"/"webview-local.json"
    if report.is_file():
        cases=json.loads(report.read_text("utf8"))["cases"]
        record("webview",dict(command="python -B -X utf8 test_117_browser_webview.py",
            report="../smoke117/webview-local.json",passed=len(cases)==29 and all(c["passed"] for c in cases),
            count=len(cases),reportSHA256=hashlib.sha256(report.read_bytes()).hexdigest(),
            scope="Previously run real WebView2 test with local fixtures. Status from JSON only."))
    return True


def window():
    ram=memory()
    disk=shutil.disk_usage(tempfile.gettempdir()).free>>20
    print("Available RAM and disk MiB",ram,disk,flush=True)
    if ram<410 or disk<400:raise SystemExit("Resources below handoff test threshold")
    cmd=["python","-B","-X","utf8","-c","import test_window113 as w; w.OUT=w.SRC/'out'/'win117'; raise SystemExit(0 if w.run_wv() else 1)"]
    env={**os.environ,"ASTRA_SMOKE_CAPTURE":"0","WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS":
          "--disable-gpu --disable-background-networking --renderer-process-limit=2 --disk-cache-size=4194304 --media-cache-size=2097152 --host-resolver-rules=MAP * ~NOTFOUND --disable-extensions"}
    out.mkdir(exist_ok=True,parents=True)
    p=subprocess.run(cmd,cwd=root,capture_output=True,encoding="utf8",errors="replace",env=env,timeout=200,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    results=out/"window113.json"
    cases=json.loads(results.read_text("utf8"))["cases"] if p.returncode==0 else []
    passed=[x["action"] for x in cases if x["passed"]]
    essential={"Return to chat and preserve lock","Explicit return","Password causes handoff","No unlock on sensitive form","Full access revocation"}
    valid=p.returncode==0 and len(cases)==len(passed) and essential.issubset(passed)
    record("handoff",dict(command="python -B -X utf8 test_117_browser_audit.py window",target="test_window113.run_wv",exitCode=p.returncode,passed=valid,
        cases=passed,report="window113.json" if cases else "",scope="Real temporary WebView2 with local page, local history and synthetic password input. No credentials, real accounts, external navigation or microphone."))
    if not valid:print((p.stdout+p.stderr)[-1300:].replace(str(root),"<project>"))
    return valid


def external(name):
    import test_browser111 as ext
    from unittest.mock import patch
    ram=memory()
    disk=shutil.disk_usage(tempfile.gettempdir()).free>>20
    print("Available RAM and disk MiB",ram,disk,flush=True)
    if ram<(550 if name=="chrome" else 770) or disk<400:raise SystemExit("Resources below external test threshold")
    commands=json.loads(subprocess.check_output(["node",root/"test_117_browser.js","--fixture"]))
    assert commands[1][0:2]==["navigate","https://example.com"]
    commands[1][1]="PAGE"
    assert all(c[0] not in ("site","siteNew") and (c[0]!="navigate" or c[1]=="PAGE") for c in commands)
    ext.CASES=commands
    ext.OUT=out
    ext.HTML=ext.HTML.replace('<input type="search" aria-label="Поиск">',
        '<input id="distractor" type="text"><input id="target" type="text" aria-label="Пошук">').replace('>Поиск</button>','>Пошук</button>')
    launch=subprocess.Popen
    def limit(args,*pos,**kw):
        if isinstance(args,list):
            pref="--user-data-dir="
            for arg in args:
                if not str(arg).startswith(pref):continue
                p=Path(arg[len(pref):]).resolve()
                assert p.name=="browser-"+name and p.parent.name.startswith("tmp")
                assert p.parent.parent==Path(tempfile.gettempdir()).resolve()
                args=[*args[:-1],"--renderer-process-limit=2","--disable-gpu","--disable-background-networking","--disk-cache-size=4194304",args[-1]]
                kw["creationflags"]=kw.get("creationflags",0)|subprocess.BELOW_NORMAL_PRIORITY_CLASS
        return launch(args,*pos,**kw)
    with patch.object(subprocess,"Popen",limit):
        ok=ext.run(name,headed=name=="opera")
    path=out/(name+"-local-"+("headless" if name=="chrome" else "window")+".json")
    results=json.loads(path.read_text("utf8"))
    valid=ok and len(results["cases"])==29
    record(name,dict(command="python -B -X utf8 test_117_browser_audit.py "+name,exitCode=0 if valid else 1,passed=valid,
        count=len(results["cases"]),version=results["version"],report=path.name,scope="Temporary isolated profile. No real account or public search, local HTML only."))
    return valid

if __name__=="__main__":
    task={"offline":offline,"window":window,"chrome":lambda:external("chrome"),"opera":lambda:external("opera")}[sys.argv[1]]
    raise SystemExit(0 if task() else 1)
