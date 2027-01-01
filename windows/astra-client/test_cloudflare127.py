"""Cloudflare contract tests. Only generated credentials, no external calls."""
import base64
import json
import secrets
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import test_imageproviders125 as fixtures
import services125 as svc
import documents117 as docs
import resources125 as resources
from PIL import Image
import io
api=fixtures.api

class Cloudflare(unittest.TestCase):
    def setUp(self):
        self.home=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.http=self.enterContext(patch.object(api.http.client,"HTTPSConnection"))
        self.enterContext(patch.object(socket,"getaddrinfo",side_effect=AssertionError("network")))
        self.enterContext(patch.object(api,"_probe_tls",return_value=object()))
        self.enterContext(patch.object(api.ssl,"create_default_context",return_value=object()))
        self.auth="cfut_"+secrets.token_urlsafe(34)
        self.account=secrets.token_hex(16)
        self.ok=dict(success=True,result=dict(status="active"))
        self.catalog=dict(success=True,result=[dict(name=api.PROVIDERS["cf_image"]["model"])])
        self.link=self.http.return_value
        self.ray=secrets.token_hex(8)+"-PRG"

    def queue(self,*items):
        self.link.getresponse.side_effect=[fixtures.Reply(code,data,{"cf-ray":self.ray}) for code,data in items]

    def submit(self,**params):
        return svc.manage(self.home,dict(dict(action="check",slot="cf_image",key=self.auth,account=self.account),**params),True)

    def private(self,reply):
        for secret in (self.auth,self.account,self.account.upper()):
            self.assertNotIn(secret,json.dumps(reply,ensure_ascii=False))

    def test_six_unreachable_ipv6_records(self):
        import time
        from unittest.mock import MagicMock
        addresses=[(socket.AF_INET6,1,6,"",("2001:db8::"+str(i),443,0,0)) for i in range(1,7)]
        addresses.append((socket.AF_INET,1,6,"",("192.0.2.1",443)))
        v6,v4=MagicMock(),MagicMock()
        v6.connect.side_effect=TimeoutError()
        with patch.object(socket,"getaddrinfo",return_value=addresses),patch.object(socket,"socket",side_effect=[v6,v4]):
            result=api._probe_socket(("api.cloudflare.com",443),time.monotonic()+12,lambda:False,lambda _:None,False)
            self.assertIs(result,v4)
            v6.close.assert_called_once()
            v6.settimeout.assert_called_once_with(.8)
            v4.connect.assert_called_once_with(("192.0.2.1",443))

    def test_roundtrip(self):
        self.queue((200,self.ok),(200,self.catalog))
        r=self.submit(key="\n "+self.auth+" ",account="\t"+self.account.upper()+" ")
        self.assertTrue(r["ok"],r)
        self.assertEqual(r["http"],200)
        self.private(r)
        self.private(svc.manage(self.home,dict(action="status"),True))
        self.assertEqual(svc._read(self.home)["cf_image"],dict(key=self.auth,account=self.account))
        raw=svc._path(self.home).read_bytes()
        self.assertNotIn(self.auth.encode(),raw)
        self.assertNotIn(self.account.encode(),raw)
        calls=self.link.request.call_args_list
        self.assertEqual([x.args[0] for x in calls],["GET","GET"])
        self.assertEqual(calls[0].args[1],"/client/v4/user/tokens/verify")
        self.assertEqual(calls[1].args[1],"/client/v4/accounts/"+self.account+"/ai/models/search?search=flux-1-schnell")
        for c in calls:
            self.assertEqual(c.kwargs["headers"]["Authorization"],"Bearer "+self.auth)
            self.assertNotIn(self.auth,c.args[1])
            self.assertIsNone(c.kwargs["body"])
        self.assertTrue(all(c.args[0]=="api.cloudflare.com" for c in self.http.call_args_list))

    def test_denied_catalog(self):
        err=dict(success=False,errors=[dict(code=10000,message="Authentication error"),
                                       dict(code=9109,message=self.auth+" "+self.account)])
        self.queue((200,self.ok),(403,err))
        r=self.submit()
        self.private(r)
        self.assertEqual((r["ok"],r["reason"],r["http"]),(False,"cf_access",403))
        self.assertEqual(r["cloudflare"],dict(stage="catalog",codes=[10000,9109],messages=["Authentication error"],
                          ray=self.ray,status=403,token_active=True))
        self.assertIn("Workers AI",r["message"])
        self.assertFalse(svc._path(self.home).exists())

    def test_invalid_key(self):
        self.queue((401,dict(errors=[dict(code=1000,message="Invalid API Token")])))
        r=self.submit()
        self.assertEqual(r["cloudflare"]["stage"],"token")
        self.assertEqual(r["reason"],"invalid_key")
        self.assertEqual(self.link.request.call_count,1)
        self.private(r)

    def test_unknown_403(self):
        self.queue((403,b"<!doctype html><title>Error</title>"))
        r=self.submit()
        self.assertEqual(r["reason"],"forbidden")
        self.assertEqual(r["cloudflare"]["codes"],[])
        self.assertNotIn("html",r["message"])
        self.assertEqual(self.link.request.call_count,1)

    def test_replacement_account_isolation(self):
        self.queue((200,self.ok),(200,self.catalog),(200,self.ok),(403,{}),(200,self.ok),(403,{}))
        self.assertTrue(self.submit()["ok"])
        self.assertFalse(self.submit(account=secrets.token_hex(16))["ok"])
        manager=resources.ResourceCascadeManager(self.home)
        self.assertEqual(manager.status("images","cf_image"),"active")
        self.assertEqual(svc._read(self.home)["cf_image"]["account"],self.account)
        self.assertFalse(self.submit()["ok"])
        self.assertEqual(manager.status("images","cf_image"),"disabled")
        self.assertEqual(manager.image_reason("cf_image"),"cf_access")

    def test_format_and_routing(self):
        for kw in [dict(account=self.auth,key=self.account),dict(key=self.auth[:20]),dict(account="../account"),
                   dict(key="Bearer "+self.auth),dict(key=self.account),dict(slot="tavily"),dict(slot="hf_image")]:
            r=self.submit(**kw)
            self.assertFalse(r["ok"])
            self.private(r)
        self.assertTrue(docs.secret_rule("Test "+self.auth))
        self.http.assert_not_called()

    def test_inference(self):
        data=fixtures.picture()
        self.queue((200,dict(success=True,result=dict(image=base64.b64encode(data).decode()))))
        result=api.generate("cf_image",self.auth,"A test image",threading.Event(),self.account)
        call=self.link.request.call_args
        self.assertEqual(call.args,("POST","/client/v4/accounts/"+self.account+"/ai/run/"+api.PROVIDERS["cf_image"]["model"]))
        self.assertEqual(json.loads(call.kwargs["body"]),dict(prompt="A test image",steps=4))
        self.assertEqual(call.kwargs["headers"]["Authorization"],"Bearer "+self.auth)
        with Image.open(io.BytesIO(result)) as im:im.verify()

if __name__=="__main__":unittest.main()
