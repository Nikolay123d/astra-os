"""Tavily transport and localized search response tests. No network or personal data."""
import json, sys, time, threading, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).parent/"shared"))
import research113 as r, services125 as svc

class Priority(unittest.TestCase):
    def setUp(self):
        token=r.SEARCH_PROFILE.set(Path.cwd())
        self.addCleanup(r.SEARCH_PROFILE.reset,token)
        self.enterContext(patch("socket.getaddrinfo",side_effect=AssertionError("real request")))
        self.enterContext(patch.object(svc,"search_key",return_value="test-credential"))
        self.query="how tidal power works"
        self.stop=threading.Event()

    def test_secrets_never_become_queries_or_image_keys(self):
        for prefix in ("tvly-","hf_","csk-"):
            fake=prefix+"a"*22
            self.assertEqual(r.privacy_rule("Сгенерируй фото "+fake),"provider_key")
            self.assertFalse(r._public("search "+fake))
        with patch("imageproviders125.check") as probe:
            reply=svc.manage(Path.cwd(),dict(slot="cf_image",action="check",key="tvly-"+"a"*22),True)
            self.assertFalse(reply["ok"])
            probe.assert_not_called()

    def test_transport(self):
        event=r._PublicPost(self.query)
        with patch("http.client.HTTPSConnection") as conn:
            response=conn.return_value.getresponse.return_value.__enter__.return_value
            response.status=429
            response.getheader.return_value="1"
            with patch.dict(r._BACKOFF1222,{},clear=True):
                status,_,_=r._http1222(event,self.stop,time.monotonic()+2)
            self.assertEqual(status,429)
            self.assertEqual(conn.call_args.args[0],"api.tavily.com")
            call=conn.return_value.request.call_args
            self.assertEqual(call.args,("POST","/search"))
            self.assertEqual(call.kwargs["headers"]["Authorization"],"Bearer test-credential")
            self.assertEqual(json.loads(call.kwargs["body"])["query"],self.query)
        for text in ["my password", "test@example.org", "file:///tmp/x"]:
            with self.assertRaises(ValueError):r._PublicPost(text)
        metric=r._ProviderEvent(event,reason="timeout")
        self.assertNotIn(self.query,json.dumps(metric))
        self.assertEqual(metric.diagnostic()["public_query"],self.query)
        self.assertNotIn("test-credential",json.dumps(metric.diagnostic()))

    def test_outage_and_empty(self):
        for result in [(429,"","rate_limit"),(200,'{"results":[]}',"ok"),(None,"","timeout")]:
            def transport(url,*args):
                return result if url==r._TAVILY else (403,"","blocked")
            with patch.object(r,"_http1222",side_effect=transport):
                refs,trace=r.cascade1222(self.query,self.stop)
            self.assertFalse(refs)
            self.assertEqual([x["provider"] for x in trace[:2]],["tavily","bing"])
            self.assertIn("wikipedia",[x["provider"] for x in trace])
            self.assertEqual(sum(x["provider"]=="tavily" for x in trace),1)

    def test_translation_keeps_each_citation_and_measurement(self):
        en="Water drives 2 turbines [1]. Power reaches 8 MW [3]."
        ru="Вода вращает 2 турбины [1]. Мощность достигает 8 МВт [3]."
        self.assertTrue(r.same_facts(en,ru,"ru"))
        for bad in (en,ru.replace("8","9"),ru.replace("[1]","[3]"),ru+" Кстати.",ru+" https://example.com"):
            self.assertFalse(r.same_facts(en,bad,"ru"))
        self.assertTrue(r.answer_language("Вода обертає турбіну [1].","uk"))
        self.assertFalse(r.answer_language("Вода обертає турбіну [1].","ru"))

if __name__=="__main__":unittest.main()
