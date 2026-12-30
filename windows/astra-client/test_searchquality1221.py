"""python -B -X utf8 test_searchquality1221.py [--stage] [--live]

No disk output, client, model, account, profile or keys. Live checks use
public endpoints and report only timings and content hashes, never page text.
"""
import argparse
import hashlib
import json
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit


parser=argparse.ArgumentParser()
parser.add_argument("--stage",action="store_true")
parser.add_argument("--live",action="store_true")
opts=parser.parse_args()
root=Path(__file__).resolve().parent
src=root/"out/win1221/release" if opts.stage else root
sys.path[:0]=[str(src)] if opts.stage else [str(src),str(root/"shared")]
import research113 as r
import works117 as w
for module in (r,w):
    if Path(module.__file__).resolve().parent!=src:raise ImportError("wrong runtime")

CSS="https://www.w3.org/TR/css-grid-2/"
MDN="https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Grid_layout"
ARTICLE="CSS Grid describes a two-dimensional layout using rows and columns."
DISCOVERY="CSS Grid text from an unverified search result should never be evidence."
ORDER={"tier_1_official":1,"tier_1_wiki":2,"tier_2_web":3}

def markup(url,text):
    return '<html><head><title>CSS Grid</title><link rel="canonical" href="'+url+'"></head><body><p>'+text+'</p></body></html>'

def read(topic):
    return w._materials(topic,threading.Event())

def evidence(label,rows,start):
    print(json.dumps(dict(test=label,duration_ms=round((time.monotonic()-start)*1000),sources=[
        dict(host=urlsplit(row["url"]).hostname,tier=row["tier"],kind=row["source_kind"],
             status=row["status"],at=row["fetched_at"],chars=len(row["excerpt"]),
             sha256=hashlib.sha256(row["excerpt"].encode()).hexdigest()) for row in rows])),flush=True)

class Quality(unittest.TestCase):
    def valid(self,rows):
        self.assertTrue(rows)
        self.assertEqual(len(set(x["url"] for x in rows)),len(rows))
        self.assertEqual([x["id"] for x in rows],["S"+str(i+1) for i in range(len(rows))])
        self.assertEqual([ORDER[x["tier"]] for x in rows],sorted(ORDER[x["tier"]] for x in rows))
        for row in rows:
            self.assertIsInstance(row,r._CurrentRead)
            self.assertIs(row["verified"],True)
            self.assertEqual(row["status"],"verified")
            self.assertIn(row["source_kind"],["page","api"])
            self.assertEqual(row["tier"],r._tier(row["url"],row["source_kind"],row["title"]))
            self.assertNotIn(DISCOVERY,row["excerpt"])

    def test_receipt(self):
        raw=dict(url=CSS,title="CSS Grid",excerpt=ARTICLE,verified=True,source_kind="page")
        start=time.monotonic()
        rows=r.source_records([raw])
        self.valid(rows)
        self.assertTrue(r.source_records(rows,not_before=start))
        first=rows[0]
        self.assertEqual(r.source_records(rows,not_before=first.read_at+.1),[])
        for item in (raw,dict(first),json.loads(json.dumps(first)),dict(first,verified=False)):
            self.assertEqual(r.source_records([item],not_before=start),[])
        for key in ("url","excerpt","verified","tier","title","fetched_at","source_kind","status"):
            proof=r.source_records([raw])[0]
            proof[key]="mutated"
            self.assertEqual(r.source_records([proof],not_before=start),[])
        with patch.object(r.time,"monotonic",return_value=first.read_at+301):
            self.assertEqual(r.source_records(rows,not_before=start),[])
        # Replay the very same object within the five-minute TTL.
        with patch.object(r,"materials",return_value=rows),patch.object(w,"_technical",return_value=False):
            time.sleep(.002)
            self.assertEqual(read("CSS Grid"),[])

    def test_order_and_failed_refresh(self):
        calls=[]
        def page(url):
            if url==CSS:
                calls.append("official")
                return markup(url,ARTICLE)
            if url==MDN:
                calls.append("web")
                return markup(url,"CSS Grid layout on MDN places page components into columns and tracks.")
            if url.startswith("https://en.wikipedia.org/"):calls.append("wiki")
            return ""
        with patch.object(r.web,"fetch",side_effect=page) as fetch,patch.object(r.web,"duck",return_value=[("CSS Grid",MDN,DISCOVERY)]) as duck,patch.object(r.web,"bing",return_value=[]),patch.object(r,"_papers",return_value=[]):
            rows=read("CSS Grid")
            self.valid(rows)
            self.assertEqual([row["tier"] for row in rows],["tier_1_official","tier_2_web"])
            self.assertEqual(calls[0],"official")
            self.assertLess(calls.index("wiki"),calls.index("web"))
            fetch.side_effect=None
            fetch.return_value=""
            self.assertEqual(read("CSS Grid"),[])
            fetch.return_value="<html><p>"+ARTICLE+"</p></html>"
            self.assertEqual(read("CSS Grid"),[])
            self.assertTrue(duck.called)

    def test_untrusted(self):
        with patch.object(r.web,"fetch",side_effect=AssertionError("unexpected HTTP")) as fetch:
            for topic in ("MCP BYOK без интернета","MCP api_key=example BYOK","https://127.0.0.1/","MCP секрет GGUF"):
                self.assertEqual(read(topic),[])
            e=threading.Event()
            self.assertEqual(r.materials("CSS Grid",e),[])
            e.set()
            self.assertEqual(w._materials("MCP GGUF",e),[])
            fetch.assert_not_called()

    @unittest.skipUnless(opts.live,"use --live")
    def test_live_repeat(self):
        original=r.web.fetch
        requests=[]
        def fresh(url):
            data=original(url)
            if data:requests.append(url)
            return data
        with patch.object(r.web,"fetch",side_effect=fresh):
            for n in range(2):
                requests.clear()
                start=time.monotonic()
                rows=read("Python JSON")
                evidence("public: official "+str(n+1),rows,start)
                self.valid(rows)
                self.assertEqual(rows[0]["tier"],"tier_1_official")
                self.assertIn(rows[0]["url"],requests)
                self.assertTrue(all(x.read_at>=start for x in rows))
                if n:self.assertEqual(r.source_records(previous,not_before=start),[])
                previous=rows

    @unittest.skipUnless(opts.live,"use --live")
    def test_live_wikipedia(self):
        start=time.monotonic()
        rows=r.materials("Photosynthesis",threading.Event(),online=True,limit=1,verified_only=True)
        evidence("public: encyclopedia",rows,start)
        self.valid(rows)
        self.assertEqual(rows[0]["tier"],"tier_1_wiki")
        self.assertEqual(urlsplit(rows[0]["url"]).hostname,"en.wikipedia.org")

    @unittest.skipUnless(opts.live,"use --live")
    def test_live_web(self):
        # Explicit public article, no mock and no claim a search engine
        # supplied this exact result during the live run.
        start=time.monotonic()
        actual=r._read_article("CSS Grid",dict(url=MDN,title="",source_kind="snippet"))
        rows=r.source_records([row for _,row in r._ranked("CSS Grid",actual,"page")])
        evidence("public: direct MDN read",rows,start)
        self.valid(rows)
        self.assertEqual(rows[0]["tier"],"tier_2_web")
        self.assertEqual(rows[0]["url"],MDN)

if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]],verbosity=2)
