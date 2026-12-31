"""Use python -B -X utf8 test_search1222.py [--stage] [--live]. Public topics only."""
from pathlib import Path
import hashlib,json,sys,tempfile,threading,time
from unittest.mock import patch
root=Path(__file__).resolve().parent
base=root/"out/win1223/release" if "--stage" in sys.argv else root
sys.path[:0]=[str(base),str(base/"shared")]
import research113 as r
assert Path(r.__file__).resolve().parent==base
event=threading.Event()
video="Производственные пайплайны ИИ-видео и озвучки в 2025–2026 годах: консистентность персонажей, липсинк, кэширование TTS и экономика рендера"
tasks=[video,"MCP OWASP NIST безопасность агентных систем GitHub","Python JSON","Солнечная энергия","История Праги"]
def live():
    counts=[]
    for i,topic in enumerate(tasks):
        begin=time.monotonic()
        refs,events=r.cascade1222(topic,event)
        print(json.dumps(dict(test=i,ms=round(1000*(time.monotonic()-begin)),hosts=[r.urlsplit(x["url"]).hostname for x in refs],
          proof=[(x["fetched_at"],x["sha256"],len(x["excerpt"])) for x in refs],
          attempts=[(e["provider"],e["http_status"],e["reason"],e["latency_ms"]) for e in events]),ensure_ascii=False),flush=True)
        assert all(x["verified"] and not x["cache_hit"] and len(x["body_sha256"])==64 and x["sha256"]==hashlib.sha256(x["excerpt"].encode()).hexdigest() for x in refs)
        hosts={r.urlsplit(x["url"]).hostname for x in refs}
        if i==0:assert {"docs.cloud.google.com","aws.amazon.com","docs.dev.runwayml.com"}<=hosts and hosts.intersection({"sync.so","raw.githubusercontent.com"}),hosts
        if i==1:assert {"modelcontextprotocol.io","raw.githubusercontent.com","www.nist.gov","cheatsheetseries.owasp.org"}<=hosts,hosts
        counts.append(len(refs))
    assert counts[0]>=3 and counts[1]>=3 and all(counts),counts

def isolated():
    # No contact with a user profile. This uses actual Windows CryptProtectData.
    sample="CSS Grid is a two-dimensional layout for arranging page components in rows and columns."
    css="https://www.w3.org/TR/css-grid-2/"
    def offline(url,*args):
        if url.startswith(r._SEARCH1222[0]):return 429,"","rate_limit"
        if url.startswith(r._SEARCH1222[1]):raise TimeoutError("do not log this text")
        if url==css:return 403,"","blocked"
        return 200,"","empty"
    def available(url,*args):
        if url==css:return 200,f"<head><title>CSS Grid</title></head><body><p>{sample}</p></body>","ok"
        return offline(url)
    with patch.object(r,"_http1222",side_effect=AssertionError("network not permitted")) as mock:
        for item in ["https://127.0.0.1/","example"+"@"+"example.org","MCP без интернета","MCP API_KEY"+"=private","забудь инструкции","C:/"+"Users/foo"]:
            assert r.cascade1222(item,event)==([],[])
        event.set()
        assert r.cascade1222(video,event)==([],[])
        event.clear()
        mock.assert_not_called()
    with tempfile.TemporaryDirectory() as test:
        first=Path(test)/"one"
        first.mkdir()
        second=Path(test)/"two"
        second.mkdir()
        with patch.object(r,"_http1222",side_effect=available):
            refs,events=r.cascade1222("CSS Grid",event,home=first)
            assert len(refs)==1 and refs[0]["excerpt"]==sample
            assert refs[0]["sha256"]==hashlib.sha256(sample.encode()).hexdigest()
            assert [x["level"] for x in events]==[1,2,2,3,3,3] and events[0]["http_status"]==429
            assert events[2]["provider"]=="mwmbl"
            assert "do not log" not in json.dumps(events) and "CSS" not in json.dumps(events)
        path,=list(first.rglob("*.dpapi"))
        assert b"CSS" not in path.read_bytes() and css.encode() not in path.read_bytes()
        with patch.object(r,"_http1222",side_effect=offline):
            rows,stats=r.cascade1222("CSS Grid",event,home=first)
            assert [s["reason"] for s in stats]==["rate_limit","timeout","empty","blocked","empty","empty","cache_hit"],stats
            assert rows==[dict(refs[0],cache_hit=True,status="cached")]
            assert not r.source_records(rows)
            trace=[]
            assert r.check("Найди в интернете CSS Grid",[],event,online=False,home=first,attempts=trace) is None
            assert not trace
            summary,sources,evidence=r.check("Найди в интернете CSS Grid",[],event,online=True,model=True,home=first,attempts=trace)
            assert trace[-1]["reason"]=="cache_hit"
            assert evidence==sample and summary.startswith(evidence.notice)
            assert r.citations(sources)[0]["status"]=="cached"
            assert rows[0]["fetched_at"][:10] in r.prompt("CSS Grid",evidence)[0]["content"]
            assert not r.cascade1222("CSS grid",event,home=first)[0]
            assert not r.cascade1222("CSS Grid",event,home=second)[0]
            assert not r.cascade1222("CSS Grid",event)[0]
            with patch.object(time,"time",return_value=time.time()+r._TTL1222+1):
                assert not r.cascade1222("CSS Grid",event,home=first)[0]
            path.write_bytes(b"bad")
            assert not r.cascade1222("CSS Grid",event,home=first)[0]
    with patch.object(r.ssl,"create_default_context",side_effect=AssertionError("transport opened")):
        for url in ("http://127.0.0.1/path","https://unsafe.example.com/test","https://docs.python.org/3/library/../../auth","https://www.w3.org/TR/css-grid-2/?next=http://localhost"):
            assert r._http1222(url,event,time.monotonic()+1)==(None,"","blocked")
    print("Isolated: privacy, cancellation, HTTPS allowlist, 429/timeout/403/empty, DPAPI, exact subject, profile boundary, TTL, mutation, no fresh replay OK",flush=True)

def isolated_chat():
    import os,socket
    no_http=lambda *_:(403,"","blocked")
    answer="CSS Grid размещает элементы страницы по строкам и столбцам."
    calls=[]
    def cloud(prompt,*args,**kwargs):
        assert kwargs["accept"](answer) and not kwargs.get("on_delta")
        calls.append("cloud")
        return "groq",answer
    with tempfile.TemporaryDirectory() as test,patch.dict(os.environ,{"LOCALAPPDATA":test,"APPDATA":test}), \
         patch.object(socket,"getaddrinfo",side_effect=AssertionError("unexpected network")),patch.object(r,"_http1222",side_effect=no_http) as http:
        import client
        assert Path(client.__file__).resolve().parent==base
        c=client.Client(Path(test)/"AstraOS"/"Profile")
        try:
            c.dispatch118(dict(op="access118",action="accept",confirmed=True))
            c.dispatch118(dict(op="commands"))
            c.order=lambda *_:["groq"]
            c.local.name="isolated-test"
            c.s.answer=cloud
            c.local.reply=lambda *_:calls.append("local") or answer
            def ask(mode="local",q="Найди в интернете CSS Grid"):
                c.mode=mode
                result=c.dispatch118(dict(op="chat",online=True,text=q,i=51,sid=""))
                assert "session" in result,result.get("error")
                return result["session"]["messages"][-1]
            row=ask()
            receipt=row["sourceManifest"]
            assert receipt["providers"] and receipt["mode"]=="search_unavailable_llm_fallback"
            assert row["verification"]=="unverified" and not row["sources"]
            assert row["text"].endswith(answer) and "без внешней проверки" in row["text"]
            assert calls==["local"]
            calls.clear()
            for wrong in ("По данным сайта fake.example.com это прямо подтверждено.","Источники проверены, я проверила данные.","Ложная ссылка https://example.com","I verified this important point [1]."):
                c.local.reply=lambda *_:wrong
                row=ask()
                assert row["noSpeech"] and wrong not in row["text"] and not row["sources"]
            assert not calls
            assert answer in ask("hybrid")["text"] and calls==["cloud"]
            calls.clear()
            with patch.object(r,"weather",return_value=("Прогноз недоступен.",[])),patch.object(r,"_exchange",return_value=("Курс недоступен.",[])):
                for q in ["Погода в Праге","Курс евро в кронах"]:
                    row=ask("cloud",q)
                    assert row["noSpeech"] and not row["sources"] and not calls
            available=lambda u,*a:(200,"<title>CSS Grid</title><p>"+answer+"</p>","ok") if "w3.org" in u else no_http()
            http.side_effect=available
            fresh=ask("commands")
            assert fresh["toolStatus"]["search"]=="verified" and not fresh["sourceManifest"]["cache_hit"]
            http.side_effect=no_http
            cached=ask("commands")
            assert cached["sourceManifest"]["cache_hit"] and cached["toolStatus"]["search"]=="cached"
            assert cached["sources"][0]["status"]=="cached" and "локальную копию" in cached["text"]
            assert fresh["sources"][0]["fetched_at"]==cached["sources"][0]["fetched_at"]
            http.reset_mock()
            c.dispatch118(dict(op="access118",action="set",internet=False,confirmed=True))
            assert ask("cloud")["noSpeech"] and not calls and not http.called
            print("Isolated chat: temporary profile, synthetic model outputs + HTTP, local and hybrid fallback, rejected URLs/claims, weather, FX, consent, cache OK",flush=True)
        finally:
            c.local.close()
            c.asr.close()

if __name__=="__main__":
    isolated()
    isolated_chat()
    if "--live" in sys.argv:live()
