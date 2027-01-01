"""Serper contract tests. Mocked HTTPS, no credentials, no profile access."""
import json,sys,threading,unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent/"shared"))
import research113 as web
import searchproviders125 as api
import services125 as services
import resources125 as resources

KEY="0123456789abcdef"*2+"01234567"
URL="https://ocean.institute.org/reports/sea-ice"
RESULT={"organic":[{"link":URL,"title":"Sea ice thickness"},{"link":"http://localhost"}],
        "ads":[{"link":"https://ads.example.org"}]}

class Serper(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.socket.connect",side_effect=AssertionError("network")))
        self.enterContext(patch("ssl.create_default_context",return_value=object()))
        self.enterContext(patch.dict(web._BACKOFF1222,{},clear=True))
        self.enterContext(patch.object(services,"_read",return_value={"serper":{"key":KEY},"exa":{"key":"other"}}))
        self.http=self.enterContext(patch("http.client.HTTPSConnection"))
        self.conn=self.http.return_value
        self.res=self.conn.getresponse.return_value.__enter__.return_value
        self.res.getheader.side_effect=lambda n,d="":"application/json" if n=="Content-Type" else d
        self.home=Path("unused-serper-test")
        self.addCleanup(web.SEARCH_PROFILE.reset,web.SEARCH_PROFILE.set(self.home))
        self.manager=resources.ResourceCascadeManager(self.home).begin()
        self.addCleanup(self.manager.end)
        self.enterContext(patch.object(self.manager,"_load",return_value={}))
        self.enterContext(patch.object(self.manager,"_write"))

    def reply(self,status,data):
        self.res.status=status
        self.res.read1.side_effect=[json.dumps(data).encode(),b""]

    def batch(self):
        task=("serper",1,web._PublicPost("Sea ice thickness","serper",keyed=True),web._serper_rows)
        result=web._batch1222([task],threading.Event(),2)
        self.assertFalse(KEY in repr((result,self.manager.events)))
        return result[0]

    def test_check(self):
        for bad in ["","sk-"+KEY,"tvly-"+KEY,"BSA"+KEY,KEY+"\r\n"]:
            self.assertFalse(api.check("serper",bad)[0])
        self.http.assert_not_called()
        self.reply(200,RESULT)
        self.assertTrue(api.check("serper",KEY)[0])
        self.assertEqual(self.http.call_args.args[0],"google.serper.dev")
        self.assertEqual(json.loads(self.conn.request.call_args.kwargs["body"]),dict(q="example.com",num=1))
        self.reply(200,{"organic":[]})
        self.assertFalse(api.check("serper",KEY)[0])

    def test_search(self):
        self.assertEqual(services.search_slots(self.home),["serper","exa"])
        self.assertEqual(services.search_key(self.home,"exa"),"other")
        self.reply(200,RESULT)
        self.assertEqual(list(map(str,self.batch())),[URL])
        call=self.conn.request.call_args
        self.assertEqual(self.http.call_args.args[0],"google.serper.dev")
        self.assertEqual(call.args,("POST","/search"))
        self.assertEqual(json.loads(call.kwargs["body"]),dict(q="Sea ice thickness",num=6))
        self.assertTrue(call.kwargs["headers"].get("X-API-KEY")==KEY)

    def test_no_redirect_or_echo(self):
        self.reply(302,{})
        self.assertFalse(self.batch())
        self.http.assert_called_once()
        self.reply(200,dict(RESULT,echo=KEY))
        self.assertFalse(self.batch())

    def test_invalid_key(self):
        self.reply(403,{"error":KEY})
        self.assertFalse(self.batch())
        self.assertEqual(self.manager.status("search","serper"),"invalid_key")
        self.assertTrue(self.manager.available("search","exa"))

if __name__=="__main__":unittest.main()
