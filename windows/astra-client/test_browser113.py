"""Aurora release checks. Run one real adapter at a time; no normal browser profiles."""
import sys
from pathlib import Path
from unittest.mock import patch
import test_browser111 as external
import test_webview111 as embedded

def run(name):
    cases=external.CASES[:2]+[("ordinal","1"),("ordinal","2"),("ordinal","11","NEEDS_CLARIFICATION")]+external.CASES[2:]
    cases.append(("search","фильм ужасов"))
    external.CASES=embedded.CASES=cases
    external.OUT=embedded.OUT=external.OUT.parent/"smoke113"
    external.OUT.mkdir(exist_ok=True)
    if name=="webview":
        read=Path.read_text
        def isolated(path,*args,**kwargs):
            data=read(path,*args,**kwargs)
            if path.name=="ChatWindow.cs":
                # This harness has no app launcher. Do not query real shortcuts.
                data=data.replace("SendCatalog();",";")
            return data
        run=embedded.subprocess.run
        def link(args,**kwargs):
            if str(args[0]).endswith("csc.exe"):
                args=[*args,embedded.SRC/"Remote113.cs"]
            return run(args,**kwargs)
        with patch.object(Path,"read_text",isolated),patch.object(embedded.subprocess,"run",link):
            return embedded.run_wv()
    if name not in ("chrome","opera"): raise ValueError("adapter")
    return external.run(name,headed=True)

if __name__=="__main__":
    sys.exit(0 if run(sys.argv[1]) else 1)
