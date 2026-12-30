"""Verify public metadata and URL boundaries. --live uses anonymous requests."""
import hashlib
import json
import re
import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch

root=Path(__file__).resolve().parent
stage="--stage" in sys.argv
sys.path.insert(0,str(root/"out/win122/release" if stage else root/"shared"))
import videos119 as v
if stage:
    for module in (v,v.lookup,v.lookup.web):
        assert Path(module.__file__).resolve().parent==root/"out/win122/release"

checks=[]
def check(name,ok,**details):
    checks.append(dict(name=name,ok=bool(ok),**details))
    print("ok" if ok else "FAIL",name,flush=True)

def offline():
    cancel=threading.Event()
    positives=["видео о Праге","Топ 5 фильмов ужасов на вечер","Покажи відео про Київ","show video about Paris"]
    negatives=["видео на паузу","Открой вкладку YouTube","Сохрани видео в файл","Погода в Брно"]
    for q in positives:check(q,v.intent(q))
    for q in negatives:check(q,not v.intent(q))
    url=v.RT+"/m/test"
    youtube=v.YT+"/watch?v=a123456789B"
    for u in (url,youtube,v.NASA+"Mars-1"):check(u,v.allow_url(u))
    for u in (url+"/..",youtube+"&list=xxx",v.NASA+"Mars%2Fhome",v.NASA+"%2e%2e","http://127.0.0.1",
              "https://www.youtube.com@example.com/watch?v=a123456789B",v.YT+"/results?search_query=Mars"):
        check("reject "+u,not v.allow_url(u))
    with patch.object(v.lookup.web,"fetch") as fetch:
        v.search(positives[0],cancel)
        v.search("видео о https://example.com",cancel,online=True)
        cancel.set()
        v.search(positives[0],cancel,online=True)
        check("no network before consent, for URL or on cancel",not fetch.called)
        cancel.clear()
        def schema(obj):
            return '<script type="application/ld+json">'+json.dumps(obj)+'</script>'
        movie={"@type":"Movie","name":"Example","genre":["Horror"],"dateCreated":"2016","url":url}
        fetch.return_value=schema(dict(itemListElement=[movie,dict(movie,url="http://127.0.0.1")]))
        check("only direct approved movie pages",v._movie_links(positives[1])==[(url,"","horror","")])
        fetch.return_value=schema(movie)
        check("wrong year excluded",not v._movie(url,"2020","",""))
        check("no invented ratings",v._movie(url,"2016","horror","")["rating"]=="")
        fetch.return_value=schema(dict(movie,url=v.RT+"/m/some_other_movie"))
        check("canonical mismatch",not v._movie(url,"","",""))
        renderer=dict(videoId="a123456789B",title=dict(runs=[dict(text="Prague")]),lengthText=dict(simpleText="4:18"))
        def results():
            return "var ytInitialData = "+json.dumps(dict(contents=dict(videoRenderer=renderer)))+";"
        fetch.return_value=results()
        check("unverified channel skipped",not v._video_ids("Prague"))
        renderer["ownerBadges"]=[dict(metadataBadgeRenderer=dict(style="BADGE_STYLE_TYPE_VERIFIED"))]
        fetch.return_value=results()
        check("verified channel processed",v._video_ids("Prague")==[("a123456789B","4:18","Prague")])
        fetch.return_value=json.dumps(dict(type="video",provider_name="Another",author_name="Author",title="Prague"))
        check("wrong oEmbed",not v._youtube("a123456789B","4:18","Prague"))

def live():
    for q,source,kind in [("Найди видео о Праге","YouTube","video"),("Топ 5 фильмов ужасов на вечер","Rotten Tomatoes","movie"),
                          ("Покажи видео про Марс от NASA","NASA","video"),("Найди фильм «The Shining»","Rotten Tomatoes","movie")]:
        begin=time.monotonic()
        answer,cards=v.search(q,threading.Event(),online=True)
        elapsed=round(time.monotonic()-begin,3)
        ok=bool(cards) and all(c["title"] and c["source"].startswith(source) and v.allow_url(c["url"]) and c["kind"]==kind for c in cards)
        if kind=="movie":
            scores=[int(c["rating"][:-1]) for c in cards if re.fullmatch(r"\d{1,3}%",c["rating"]) and c["ratingSource"]=="Tomatometer"]
            ok=ok and len(scores)==len(cards) and scores==sorted(scores,reverse=True)
        if source=="YouTube":ok=ok and any("праг" in c["title"].lower() for c in cards)
        if "Shining" in q:ok=ok and any(c["title"]=="The Shining" for c in cards)
        check(q,ok,seconds=elapsed,answer=answer,cards=cards)

if __name__=="__main__":
    offline()
    if "--live" in sys.argv:live()
    result=dict(passed=sum(c["ok"] for c in checks),total=len(checks),checks=checks,stage=stage,
                command="python -B -X utf8 test_videos122.py"+(" --stage" if stage else "")+(" --live" if "--live" in sys.argv else ""),
                sha256=hashlib.sha256(Path(v.__file__).read_bytes()).hexdigest())
    print(result["passed"],"/",result["total"])
    if "--live" in sys.argv:
        folder=root/"out"/"win122"
        folder.mkdir(parents=True,exist_ok=True)
        (folder/"videos121.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    sys.exit(result["passed"]!=result["total"])
