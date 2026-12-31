"""Deterministic checks of the reviewer boundary. Uses no profile or network."""
import sys
import json
import threading
from types import SimpleNamespace
from pathlib import Path
if "--stage" in sys.argv:
    sys.path.insert(0,str(Path(__file__).parent/"out/win1222/release"))
import review1222 as rev
import editorial120 as ed

refs=[dict(title="Rated output",excerpt="Мощность составляет 15 кВт.",verified=True)]
draft="Мощность составляет 45 кВт [1].\n\n| Параметр | Значение |\n|---|---|\n| Мощность | 45 кВт [1] |"
def fixes(*changes):
    return json.dumps(dict(verdict="revise",checked=[1],fixes=list(changes)))
patch=fixes(dict(line=1,new="Мощность составляет 15 кВт [1]."),dict(line=5,new="| Мощность | 15 кВт [1] |"))
def review(payload,*args):
    if len(json.loads(payload)["text"])==3:return '{"verdict":"ok","checked":[1],"fixes":[]}'
    return patch
client=SimpleNamespace(s=SimpleNamespace(review_document=review),cancel=threading.Event())
m=ed.Manifest(client)
assert ed.evidence_issue(draft,refs,"ru","Отчёт")
updated,issue=rev.review(client,m,draft,refs,"model","Отчёт","ru")
assert not issue and updated==draft.replace("45","15") and m.review[0]["corrections"]==2 and m.review[-1]["scope"]=="table"
for invalid in [dict(line=5,new="15 кВт"),dict(line=0,new="x"),dict(line=1,new="https://invalid.invalid"),
                dict(line=1,new="55 [8]"),dict(line=4,new="|abc|def|"),dict(line=1,new="a\nb")]:
    assert rev.decode(fixes(invalid),draft,refs) is None
assert rev.decode(patch,draft,[]) is None
assert rev.decode('{"verdict":"ok","checked":[]}',draft,refs) is None
client.s.review_document=lambda *_:None
assert rev.review(client,m,draft,refs,"model","Отчёт","ru")[1]
assert m.review[-1]["status"]=="rules_only"
print("review1222: text and table corrected, malformed responses, unsupported citations and unavailable reviewer checked")
