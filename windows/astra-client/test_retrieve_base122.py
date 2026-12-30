"""Small isolated retrieval checks. --live uses only anonymous public subjects."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
import threading
import time
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"out"/"win122"
STAGE="--stage" in sys.argv
LIVE="--live" in sys.argv
SRC=OUT/"release" if STAGE else ROOT
sys.path[:0]=[str(SRC)] if STAGE else [str(SRC),str(SRC/"shared")]
import research113 as r

tests=[]
TOPIC="Solar energy"
URL="https://www.energy.gov/eere/solar/solar-energy-basics"
SECONDARY="https://www.britannica.com/science/solar-energy"
INTRO="Solar energy is captured by photovoltaic cells and stored for later use."
OTHER="Solar energy technology converts sunlight into heat for residential buildings."
def check(name,ok,**kw):
    tests.append(dict(test=name,ok=bool(ok),**kw))
    print(name,bool(ok),kw.get("ms",""),flush=True)

def rows_ok(rows):
    for i,x in enumerate(rows,1):
        if not (x["id"]=="S"+str(i) and x["url"].startswith("https://") and
                x["tier"] in ("tier_1_official","tier_1_wiki","tier_2_web") and
                x["status"]=="verified" and x["verified"] is True and x["title"] and
                x["excerpt"] and x["fetched_at"].endswith("Z") and
                dt.datetime.fromisoformat(x["fetched_at"].replace("Z","+00:00")).utcoffset()==dt.timedelta(0)):
            return False
    return bool(rows)

def wiki(title=TOPIC,extract=INTRO,**kw):
    data=dict(pageid=42,ns=0,title=title,extract=extract,fullurl="https://en.wikipedia.org/wiki/"+title.replace(" ","_"))
    data.update(kw)
    return json.dumps({"query":{"pages":{"42":data}}})

def query(q=TOPIC,**kw):
    return r.materials(q,threading.Event(),online=True,verified_only=True,**kw)

def offline():
    with patch.object(r.web,"fetch",return_value="") as fetch, patch.object(r.web,"duck",return_value=[]) as duck, \
         patch.object(r.web,"bing",return_value=[]) as bing,patch.object(r,"_papers",return_value=[]) as papers:
        stop=threading.Event()
        check("no network without consent",not r.materials(TOPIC,stop))
        check("explicit opt-out",not query("Расскажи о Солнце, не ищи ссылки в интернете"))
        check("private input",not query("My password is PRIVATE_TEST_ONLY"))
        stop.set()
        check("cancel",not r.materials(TOPIC,stop,online=True))
        check("no network calls",not any(x.called for x in (duck,bing,papers,fetch)))
        fetch.side_effect=lambda url: (wiki("Solar energy technology",OTHER) if "generator=search" in url else wiki())
        rows=query()
        check("encyclopedia via API",rows_ok(rows) and len(rows)==2 and all(
            x["tier"]=="tier_1_wiki" and x["source_kind"]=="api" for x in rows))
        check("no extra search",not any(x.called for x in (duck,bing,papers)))
        for key,bad in [("pageid",0),("ns",4),("fullurl","https://en.wikipedia.org/wiki/Another"),
                        ("fullurl","https://en.wikipedia.org.invalid/wiki/Solar_energy"),
                        ("extract","A swimming competition between the fastest athletes at the Olympic games.")]:
            fetch.side_effect=None
            fetch.return_value=wiki(**{key:bad})
            check("reject mismatched wiki "+str(bad)[:35],not r._wiki_topic(TOPIC,"en"))
        def page(url):
            if "/w/api.php?" in url:return wiki()
            if url==URL:return "<head><title>Solar energy standards</title></head><p>"+OTHER+"</p>"
            if url==SECONDARY:return "<title>Solar energy | Britannica</title><p>Solar energy can be collected in large arrays for commercial production.</p>"
            return ""
        fetch.side_effect=page
        duck.return_value=[(TOPIC,x,INTRO) for x in (SECONDARY,URL)]
        rows=query()
        check("read official and supplement with secondary",rows_ok(rows) and duck.called and
              [x["tier"] for x in rows]==["tier_1_official","tier_1_wiki","tier_2_web"])
        check("page text supersedes snippet",any(x["url"]==URL and x["excerpt"]==OTHER and
              x["title"]=="Solar energy standards" for x in rows))
        fetch.side_effect=None
        fetch.return_value='<link href="https://example.org/stale" rel="canonical"><p>'+OTHER+'</p>'
        check("reject stale canonical",not r._read_article(TOPIC,dict(url=URL,title=TOPIC)))
        fetch.return_value="<script><p>"+INTRO+"</p></script><p>The history of classical music is a rich and fascinating subject.</p>"
        check("reject hidden and unrelated text",not r._read_article(TOPIC,dict(url=URL,title=TOPIC)))
        row=dict(url=URL,title=TOPIC,excerpt=INTRO,verified=True,source_kind="page")
        for url in (URL.replace("gov","gov.invalid"),URL.replace(".gov",".gov:443"),URL+"?x=1",
                    URL+"/../login","https://raw.githubusercontent.com/other/project/master/README.md",
                    "https://someone.example.gov/science/solar"):
            check("reject "+url,not r.source_records([dict(row,url=url)]))
        check("deduplicate",len(r.source_records([row,row]))==1)
        check("reject missing excerpt",not r.source_records([dict(row,excerpt="")]))
        check("reject stale status",not r.source_records([dict(row,status="unverified")]))
        snippet=dict(row,source_kind="snippet")
        marked=r.source_records([snippet],verified_only=False)
        check("snippet can never be verified",not r.source_records([snippet]) and marked and
              marked[0]["status"]=="unverified" and marked[0]["verified"] is False)
        abstract="Solar energy is used to power heat pumps and other industrial equipment."
        record=dict(id="https://openalex.org/W42",is_retracted=False,title=TOPIC,
                    abstract_inverted_index={word:[i] for i,word in enumerate(abstract.split())})
        fetch.return_value=json.dumps(record)
        record_row=dict(title="OpenAlex · аннотация · "+TOPIC,excerpt=abstract,url="https://api.openalex.org/works/W42")
        check("exact abstract",r._read_record(record_row))
        check("stale abstract",not r._read_record(dict(record_row,excerpt=INTRO)))
        fetch.side_effect=lambda url:time.sleep(.18) or ""
        start=time.monotonic()
        result=query(timeout=.05)
        ms=round((time.monotonic()-start)*1000)
        check("deadline",not result and ms<160,ms=ms)
        time.sleep(.21)

def online():
    for q,tier,host in [("Солнечная энергия","tier_1_wiki","ru.wikipedia.org"),
                        ("Python JSON","tier_1_official","docs.python.org")]:
        start=time.monotonic()
        rows=query(q,timeout=6)
        ms=round((time.monotonic()-start)*1000)
        check("public retrieval "+q,rows_ok(rows) and any(
            x["tier"]==tier and r.urlsplit(x["url"]).hostname==host for x in rows),
            ms=ms,sources=rows)

if __name__=="__main__":
    check("selected source",Path(r.__file__).resolve()==SRC/"research113.py" and
          (not STAGE or Path(r.web.__file__).resolve().parent==SRC))
    offline()
    if LIVE:online()
    passed=sum(x["ok"] for x in tests)
    exit_code=int(passed!=len(tests))
    if STAGE or LIVE:
        OUT.mkdir(exist_ok=True,parents=True)
        data=dict(stage=STAGE,live=LIVE,passed=passed,total=len(tests),tests=tests,exit_code=exit_code,
                  sha256=hashlib.sha256(Path(r.__file__).read_bytes()).hexdigest())
        (OUT/("retrieve122.json" if LIVE else "retrieve122-offline.json")).write_text(
            json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    print(passed,len(tests))
    sys.exit(exit_code)
