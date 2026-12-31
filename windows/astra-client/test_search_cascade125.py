"""Fixture-only tests for BYOK priority, quota accounting, consent and isolation."""
import io
import json
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

root=Path(__file__).parent
if "--stage" in sys.argv:
    sys.argv.remove("--stage")
    root=root/"out"/"win125"/"release"
    if not (root/"searchproviders125.py").exists():raise SystemExit("stage missing")
sys.path[:0]=[str(root),str(root/"shared")]
import research113 as r
import services125 as services
import resources125 as resources
import searchproviders125 as brave


class Reply:
    def __init__(self,status,obj,**headers):
        self.status=status
        self.getheader={"Content-Type":"application/json",**headers}.get
        data=io.BytesIO(obj if isinstance(obj,bytes) else json.dumps(obj).encode())
        self.read1=self.read=data.read
    def __enter__(self):return self
    def __exit__(self,*args):pass


class Search(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.getaddrinfo",side_effect=AssertionError("real DNS")))
        self.enterContext(patch("socket.socket.connect",side_effect=AssertionError("real network")))
        self.enterContext(patch("ssl.create_default_context",return_value=object()))
        self.enterContext(patch.dict(r._BACKOFF1222,{},clear=True))
        self.enterContext(patch.object(r,"_mw_slot",return_value=True))
        self.stop=threading.Event()
        self.q="Sea ice thickness"
        self.keys={"brave":"BSA"+"x"*20,"tavily":"tvly-"+"y"*19}
        self.home=Path.cwd()/"unused-fixture-profile"
        self.addCleanup(r.SEARCH_PROFILE.reset,r.SEARCH_PROFILE.set(self.home))
        self.slots=self.enterContext(patch.object(services,"search_slots",return_value=["brave","tavily"]))
        self.key=self.enterContext(patch.object(services,"search_key",side_effect=lambda home,slot="tavily":self.keys.get(slot,"")))
        self.now=2000
        self.manager=resources.ResourceCascadeManager(self.home,clock=lambda:self.now).begin()
        self.addCleanup(self.manager.end)
        self.state={}
        self.enterContext(patch.object(self.manager,"_load",return_value=self.state))
        self.enterContext(patch.object(self.manager,"_write"))
        self.page="https://ocean.institute.org/reports/sea-ice"
        self.result=dict(url=self.page,title=self.q,description="untrusted snippet")
        self.response={"web":{"results":[self.result]}}

    def batch(self,reply,slot="brave"):
        url=r._PublicPost(self.q,slot,keyed=True)
        parse=r._brave_rows if slot=="brave" else r._tavily_rows
        with patch("http.client.HTTPSConnection") as connector:
            connector.return_value.getresponse.return_value=reply
            items,events=r._batch1222([(slot,1,url,parse)],self.stop,2)
            return items,events[0],connector

    def test_explicit_safe_check_and_failures(self):
        for raw,expected in [(Reply(200,self.response),True),(Reply(200,{}),False),
                             (Reply(302,{"error":self.keys["brave"]}),False),
                             (Reply(422,{"error":{"code":"SUBSCRIPTION_TOKEN_INVALID","detail":"private"}}),False),
                             (Reply(429,{"error":{"code":"RATE_LIMITED"}}),False)]:
            with patch("http.client.HTTPSConnection") as conn:
                conn.return_value.getresponse.return_value=raw
                ok,msg=brave.check("brave",self.keys["brave"])
                self.assertIs(ok,expected)
                self.assertNotIn(self.keys["brave"],msg)
                self.assertNotIn("private",msg)
                self.assertEqual(conn.call_args.args[0],"api.search.brave.com")
                self.assertEqual(conn.return_value.request.call_count,1)
                call=conn.return_value.request.call_args
                self.assertEqual(call.args,("POST","/res/v1/web/search"))
                self.assertEqual(json.loads(call.kwargs["body"])["q"],"example.com")
                self.assertNotIn(self.keys["brave"],call.kwargs["body"])
        with patch("http.client.HTTPSConnection") as conn:
            for key in ("","x\r\n","hf_"+"i"*30,self.keys["tavily"]):self.assertFalse(brave.check("brave",key)[0])
            conn.assert_not_called()

    def test_isolated_headers_and_diagnostics(self):
        for slot,reply in (("tavily",dict(results=[self.result])),("brave",self.response)):
            items,event,connector=self.batch(Reply(200,reply),slot)
            self.assertEqual(items,[self.page])
            call=connector.return_value.request.call_args
            self.assertEqual(call.args[0],"POST")
            self.assertNotIn(self.q,call.args[1])
            headers=call.kwargs["headers"]
            if slot=="brave":
                self.assertEqual(headers["X-Subscription-Token"],self.keys[slot])
                self.assertNotIn("Authorization",headers)
            else:
                self.assertEqual(headers["Authorization"],"Bearer "+self.keys[slot])
                self.assertNotIn("X-Subscription-Token",headers)
            for key in self.keys.values():
                self.assertNotIn(key,str(event.diagnostic())+call.kwargs["body"]+str(self.manager.report()))
            self.assertNotIn(self.q,str(event)+str(self.manager.report()))
            self.assertNotIn("snippet",str(event.diagnostic()))

    def test_skip_search_on_both_attempts(self):
        self.manager.skip_search=True
        with patch.object(r,"_http1222",return_value=(200,"{}","ok")) as send:
            q="Солнечная энергия"
            _,events=r.cascade1222(q,self.stop)
            _,retry=r.retry_public123(q,events,self.stop,None,lambda _:"solar energy")
            self.assertTrue(retry)
            for trace in (events,retry):
                self.assertIn("bing",[x["provider"] for x in trace])
                self.assertFalse(any(x["provider"] in self.keys for x in trace))
            self.assertFalse(any(isinstance(c.args[0],r._PublicPost) for c in send.call_args_list))
        self.key.assert_not_called()
        self.slots.assert_not_called()

    def test_no_keys_public_services_preserved(self):
        self.slots.return_value=[]
        self.keys.clear()
        with patch.object(r,"_http1222",return_value=(200,"{}","ok")) as send:
            _,events=r.cascade1222(self.q,self.stop)
            self.assertEqual(events[0]["provider"],"bing")
            posts=[c.args[0] for c in send.call_args_list if isinstance(c.args[0],r._PublicPost)]
            self.assertEqual(posts,[r._TAVILY])
            self.assertFalse(posts[0].keyed)
        with patch("http.client.HTTPSConnection") as conn:
            conn.return_value.getresponse.return_value=Reply(403,{})
            r._batch1222([("tavily",2,posts[0],r._tavily_rows)],self.stop,2)
            headers=conn.return_value.request.call_args.kwargs["headers"]
            self.assertEqual(headers["X-Tavily-Access-Mode"],"keyless")
            self.assertNotIn("Authorization",headers)
            self.assertTrue(self.manager.available("search","tavily"))

    def test_brave_429_monthly_and_reset(self):
        reply=Reply(429,{"error":{"code":"QUOTA_LIMITED"}},**{"X-RateLimit-Reset":"1, 1500000"})
        _,event,conn=self.batch(reply)
        self.assertEqual(event["http_status"],429)
        self.assertEqual(conn.return_value.request.call_count,1)
        self.assertEqual(self.manager.status("search","brave"),"quota_exhausted")
        self.now+=1499999
        _,event,conn=self.batch(Reply(200,self.response))
        self.assertEqual(event["reason"],"cooldown")
        conn.assert_not_called()
        self.now+=2
        self.assertTrue(self.batch(Reply(200,self.response))[0])

    def test_zero_monthly_limit_is_unlimited(self):
        for monthly,expected in ((0,"active"),(100,"quota_exhausted")):
            reply=Reply(200,self.response,**{"X-RateLimit-Limit":"50, "+str(monthly),
                                "X-RateLimit-Remaining":"49, 0","X-RateLimit-Reset":"1, 1500000"})
            self.assertTrue(self.batch(reply)[0])
            self.assertEqual(self.manager.status("search","brave"),expected)

    def test_rate_limit_and_tavily_plan_limit(self):
        self.batch(Reply(429,{"error":{"code":"RATE_LIMITED"}},**{"X-RateLimit-Reset":"2, 1500000"}))
        self.assertEqual(self.manager.status("search","brave"),"rate_limited")
        self.now+=3
        self.assertTrue(self.manager.available("search","brave"))
        self.batch(Reply(432,{}),"tavily")
        self.assertEqual(self.manager.status("search","tavily"),"quota_exhausted")

    def test_invalid_key_redirect_and_untrusted_addresses(self):
        for bad in (brave.URL,brave.URL+"?q=abc","https://api.search.brave.com/bad"):
            self.assertEqual(r._get1224(bad,self.stop,time.monotonic()+2)[2],"blocked")
        _,event,conn=self.batch(Reply(302,{},Location="https://example.invalid"))
        self.assertEqual(event["reason"],"redirect_blocked")
        self.assertEqual(conn.call_count,1)
        self.batch(Reply(422,{"error":{"code":"SUBSCRIPTION_TOKEN_INVALID"}}))
        self.assertEqual(self.manager.status("search","brave"),"invalid_key")
        self.assertTrue(self.manager.available("search","tavily"))

    def test_provider_preference_and_reserve(self):
        for order in (["brave","tavily"],["tavily","brave"]):
            self.state.clear()
            self.manager.events.clear()
            self.slots.return_value=order
            with patch.object(r,"_http1222",return_value=(429,"","rate_limit")):
                _,events=r.cascade1222(self.q,self.stop)
                self.assertEqual([x["provider"] for x in events[:3]],order+["bing"])
                self.assertEqual([e["slot"] for e in self.manager.events[:3]],order+["bing"])
            self.assertEqual(self.manager.status("search","bing"),"rate_limited")
            self.assertFalse(any("." in e["slot"] for e in self.manager.events))

    def test_only_read_pages_count_and_stop_successful_cascade(self):
        urls=[self.page.replace("ocean",x) for x in ("ocean","sea","water")]
        def fake(url,*args):
            if url==brave.URL:
                rows=[dict(self.result,url=u) for u in urls+["https://127.0.0.1/sea-ice"]]
                return 200,json.dumps(dict(web=dict(results=rows))),"ok"
            if url in urls:
                return 200,"<title>Sea ice thickness</title><p>Sea ice thickness depends on weather conditions, ocean currents and the age of ice in winter.</p>","ok"
            return 500,"","http_error"
        with patch.object(r,"_http1222",side_effect=fake):
            refs,events=r.cascade1222(self.q,self.stop)
        self.assertEqual({row["url"] for row in refs},set(urls))
        self.assertNotIn("untrusted",str(refs))
        self.assertEqual(len(events),4)
        self.assertEqual(events[0]["rejected"]["unsafe_url"],1)
        self.assertEqual([e["slot"] for e in self.manager.events],["brave"])

    def test_no_private_topics_and_no_cancelled_requests(self):
        with patch.object(r,"_http1222") as send:
            for q in ["search "+self.keys["brave"],"test@example.org","my password","не ищи в интернете"]:
                self.assertFalse(r.cascade1222(q,self.stop)[0])
            self.stop.set()
            self.assertFalse(r.cascade1222(self.q,self.stop)[0])
            send.assert_not_called()
            self.slots.assert_not_called()


if __name__=="__main__":unittest.main()
