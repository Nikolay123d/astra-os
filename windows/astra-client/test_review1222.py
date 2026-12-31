"""Deterministic checks of the reviewer boundary. Uses no profile or network."""
import sys
import json
import threading
from types import SimpleNamespace
from pathlib import Path
if "--stage" in sys.argv:
    sys.path.insert(0,str(Path(__file__).parent/"out/win1223/release"))
import review1222 as rev
import editorial120 as ed

refs=[dict(title="Rated output",excerpt="Мощность составляет 15 кВт.",verified=True)]
draft="Мощность составляет 45 кВт [1].\n\n| Параметр | Значение |\n|---|---|\n| Мощность | 45 кВт [1] |"
def fixes(*changes):
    return json.dumps(dict(verdict="revise",checked=[1],fixes=list(changes)))
patch=fixes(dict(line=1,new="Мощность составляет 15 кВт [1]."),dict(line=5,new="| Мощность | 15 кВт [1] |"))
def review(payload,*args):
    if len(json.loads(payload)["text"])==3:return '{"verdict":"ok","checked":[1],"fixes":[]}'
    assert sorted(json.loads(payload)["text"])==["1","2","3","4"]
    return fixes(dict(line=1,new="Мощность составляет 15 кВт [1]."),dict(line=4,new="| Мощность | 15 кВт [1] |"))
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
# Sparse original rows, invalid patch followed by a targeted schema retry.
sparse="Пример текста [1].\n\nПроверяемая строка [1]."
seen=[]
def retry(payload,_,check):
    seen.append(json.loads(payload))
    assert seen[-1]["text"]["2"]=="Проверяемая строка [1]."
    assert seen[-1]["required_checks"]==[1]
    result=fixes(dict(line="2" if "repair" in seen[-1] else 7,new="Исправленная строка [1]."))
    assert check(result)==(len(seen)==2)
    return result
client.s.review_document=retry
updated,issue=rev.review(client,m,sparse,refs,"model","Отчёт","ru")
assert not issue and updated=="Пример текста [1].\n\nИсправленная строка [1]."
assert len(seen)==2 and m.review[-1]["retried"]
client.s.review_document=lambda *_:fixes(dict(line=7,new="Исправленная строка [1]."))
assert rev.review(client,m,sparse,refs,"model","Отчёт","ru")[1]
assert m.review[-1]["status"]=="invalid_patch"
client.s.review_document=lambda *_:None
assert rev.review(client,m,draft,refs,"model","Отчёт","ru")[1]
assert m.review[-1]["status"]=="rules_only"
print("review1222: text and table corrected, malformed responses, unsupported citations and unavailable reviewer checked")
