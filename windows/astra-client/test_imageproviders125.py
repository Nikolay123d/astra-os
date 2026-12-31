"""Transport contract fixtures. No credentials, real requests or quota use."""
import base64
import io
import json
import socket
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image

if "--stage" in sys.argv:
    sys.argv.remove("--stage")
    stage=Path(__file__).parent/"out"/"win125"/"release"
    if not (stage/"imageproviders125.py").is_file():raise SystemExit("stage missing")
    sys.path.insert(0,str(stage))
import imageproviders125 as api

CF,HF,ST,HO="cf_image","hf_image","stability_image","horde_image"
KEY={CF:"a"*30,HF:"hf_"+"f"*23,ST:"sk-"+"s"*21,HO:"h"*22}
JOB="00000000-0000-4000-8000-0123456789ab"
USER=dict(id=14,username="sensitive#14")
ACCOUNT="d"*32
PROMPT="Космонавт на Луне"


def picture(fmt="PNG",width=4):
    buf=io.BytesIO()
    Image.new("RGB",(width,4),"blue").save(buf,fmt)
    return buf.getvalue()


class Reply:
    def __init__(self,status,body,headers):
        body=body if isinstance(body,bytes) else json.dumps(body).encode()
        self.status=status
        self.getheader=headers.get
        self.read1=self.read=io.BytesIO(body).read


class Images(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(api,"_POLL",0))
        self.enterContext(patch.object(socket,"getaddrinfo",side_effect=AssertionError("network")))
        self.enterContext(patch.object(socket.socket,"connect",side_effect=AssertionError("network")))
        self.enterContext(patch.object(api.ssl,"create_default_context",return_value=object()))
        self.factory=self.enterContext(patch.object(api.http.client,"HTTPSConnection"))
        self.link=self.factory.return_value
        self.cancel=threading.Event()
        self.png=picture()
        self.b64=base64.b64encode(self.png).decode("ascii")

    def response(self,body,status=200,**headers):
        self.link.getresponse.return_value=Reply(status,body,headers)

    def gen(self,slot=CF,prompt=PROMPT):
        return api.generate(slot,KEY[slot],prompt,self.cancel,ACCOUNT if slot==CF else "")

    def blocked(self,slot=CF,expected=ValueError,prompt=PROMPT):
        with self.assertRaises(ValueError) as err:self.gen(slot,prompt)
        self.assertIs(type(err.exception),expected)
        for item in (PROMPT,"sensitive",KEY[slot],ACCOUNT):
            self.assertNotIn(item,str(err.exception))

    def test_check_is_get_only_and_secrets_stay_in_headers(self):
        for slot,reply in ((CF,dict(success=True,result=[dict(name=api.PROVIDERS[CF]["model"])])),
                           (HF,dict(id="sensitive",name="sensitive")),(ST,dict(credits=25))):
            self.response(reply)
            ok,msg=api.check(slot,KEY[slot],ACCOUNT)
            self.assertTrue(ok)
            self.assertNotIn("sensitive",msg)
            call=self.link.request.call_args
            self.assertEqual(call.args[0],"GET")
            self.assertIsNone(call.kwargs["body"])
            self.assertNotIn(KEY[slot],call.args[1])
            self.assertEqual(call.kwargs["headers"]["Authorization"],"Bearer "+KEY[slot])
        self.assertEqual(self.link.request.call_count,3)

    def test_reject_bad_key_account_and_secrets_before_network(self):
        for slot,key,account in ((CF,KEY[CF],"../"),(CF,KEY[CF],""),(ST,KEY[HF],""),
                (ST,"sk-or-"+"x"*35,""),(HF,KEY[ST],""),(HF,KEY[HF]+"\n","")):
            self.assertFalse(api.check(slot,key,account)[0])
        for prompt in ("", " "*3,"x"*2049,"\udc00",KEY[CF],ACCOUNT,"пароль: secret123"):
            self.blocked(prompt=prompt)
        self.factory.assert_not_called()

    def test_invalid_key_unknown_catalog_and_bad_stub(self):
        for body,status in ((b"sensitive",401),({"success":True,"result":[]},200),(b"<html>sensitive",200)):
            self.response(body,status)
            ok,msg=api.check(CF,KEY[CF],ACCOUNT)
            self.assertFalse(ok)
            self.assertNotIn("sensitive",msg)

    def test_cloudflare(self):
        self.response({"success":True,"result":{"image":self.b64}})
        self.assertEqual(self.gen(),self.png)
        call=self.link.request.call_args
        self.assertEqual(self.factory.call_args.args[0],"api.cloudflare.com")
        self.assertEqual(call.args,("POST","/client/v4/accounts/"+ACCOUNT+"/ai/run/"+api.PROVIDERS[CF]["model"]))
        self.assertEqual(json.loads(call.kwargs["body"]),{"prompt":PROMPT,"steps":4})

    def test_huggingface_safety(self):
        body={"images":[{"url":"data:image/png;base64,"+self.b64}],"has_nsfw_concepts":[False]}
        self.response(body)
        self.assertEqual(self.gen(HF),self.png)
        call=self.link.request.call_args
        self.assertEqual(self.factory.call_args.args[0],"router.huggingface.co")
        self.assertEqual(call.args,("POST","/fal-ai/fal-ai/flux/schnell"))
        payload=json.loads(call.kwargs["body"])
        self.assertIs(payload["enable_safety_checker"],True)
        self.assertIs(payload["sync_mode"],True)
        for flags in ([True],[0],None,[]):
            self.response(dict(body,has_nsfw_concepts=flags))
            self.blocked(HF)
        self.response(dict(body,images=[{"url":"https://example.invalid/sensitive"}]))
        self.blocked(HF)
        self.assertEqual(self.factory.call_count,6)

    def test_stability(self):
        self.response(self.png)
        self.assertEqual(self.gen(ST),self.png)
        call=self.link.request.call_args
        self.assertEqual(self.factory.call_args.args[0],"api.stability.ai")
        self.assertEqual(call.args,("POST","/v2beta/stable-image/generate/core"))
        self.assertIn(PROMPT.encode(),call.kwargs["body"])
        self.assertIn(b'name="output_format"\r\n\r\npng',call.kwargs["body"])
        self.assertEqual(call.kwargs["headers"]["Accept"],"image/*")
        self.assertIn("multipart/form-data",call.kwargs["headers"]["Content-Type"])

    def test_pixels_and_budget(self):
        self.assertEqual(api._pixels(picture("JPEG")),picture("JPEG"))
        for raw in (b"sensitive",self.png[:24],picture(width=4097),picture("GIF")):
            self.response(raw)
            self.blocked(ST)
        for length in ("xxx",str(20*1024**2),str(len(self.png)+5)):
            self.response(self.png,**{"Content-Length":length})
            self.blocked(ST)
        self.response({"success":True,"result":{"image":"!!"+self.b64}})
        self.blocked()

    def test_statuses_and_no_redirects(self):
        statuses=(401,402,404,410,429,301,302,307,308,400,403,413,422,500,504)
        for code in statuses:
            self.response({"error":"sensitive"},code,Location="https://example.invalid/")
            self.blocked(expected=api.TryNext if code in (401,402,404,410,429) else ValueError)
        self.assertEqual(self.link.request.call_count,len(statuses))

    def test_unambiguous_auth_vs_content(self):
        body=dict(success=False,errors=[dict(code=10000,message="Authentication error")])
        self.response(body,403)
        self.blocked(expected=api.TryNext)
        self.response({"error":"invalid token"},403)
        self.blocked(HF,api.TryNext)
        self.response(dict(body,reason="content moderation"),403)
        self.blocked()
        self.response(body,403)
        self.blocked(ST)
        self.response(self.png,**{"finish-reason":"CONTENT_FILTERED"})
        self.blocked(ST)

    def test_no_retry_after_send(self):
        self.link.connect.side_effect=OSError("sensitive")
        self.blocked(expected=api.TryNext)
        self.link.request.assert_not_called()
        self.link.connect.side_effect=None
        self.link.request.side_effect=TimeoutError("sensitive")
        self.blocked()
        self.link.request.side_effect=None
        self.link.getresponse.side_effect=OSError("sensitive")
        self.blocked()

    def test_cancel_before_or_during_connect(self):
        self.cancel.set()
        self.blocked()
        self.factory.assert_not_called()
        self.cancel.clear()
        self.link.connect.side_effect=self.cancel.set
        self.blocked()
        self.link.request.assert_not_called()

    def queue(self,*tail):
        self.link.reset_mock()
        self.link.getresponse.side_effect=[Reply(200,USER,{}),Reply(202,dict(id=JOB),{}),*tail]

    def methods(self):
        return [c.args[0] for c in self.link.request.call_args_list]

    def test_horde_get_only(self):
        self.response(USER)
        ok,message=api.check(HO,KEY[HO])
        self.assertTrue(ok)
        self.assertNotIn("sensitive",message)
        self.assertEqual(self.methods(),["GET"])
        self.assertEqual(self.link.request.call_args.args[1],"/api/v2/find_user")
        self.assertEqual(self.link.request.call_args.kwargs["headers"]["apikey"],KEY[HO])

    def test_horde_refuses_anonymous_unknown_user(self):
        self.assertFalse(api.check(HO,"0"*10)[0])
        self.assertFalse(api.check(HO,KEY[ST])[0])
        self.factory.assert_not_called()
        for user in (dict(id=0,username="Anonymous#0"),{},dict(id=14,username="mismatch#15"),dict(USER,anonymous=True)):
            self.response(user)
            self.blocked(HO,api.TryNext)
        self.assertEqual(self.methods(),["GET"]*4)

    def test_horde_submission_poll_and_result(self):
        webp=picture("WEBP")
        item=dict(censored=False,img=base64.b64encode(webp).decode("ascii"),state="ok",gen_metadata=[])
        self.queue(Reply(200,dict(done=False),{}),Reply(200,dict(done=True),{}),
                   Reply(200,dict(done=True,generations=[item]),{}))
        self.assertEqual(self.gen(HO),webp)
        calls=self.link.request.call_args_list
        self.assertEqual(self.methods(),["GET","POST","GET","GET","GET"])
        self.assertEqual(calls[1].args[1],"/api/v2/generate/async")
        self.assertEqual(calls[2].args[1],"/api/v2/generate/check/"+JOB)
        self.assertEqual(calls[4].args[1],"/api/v2/generate/status/"+JOB)
        payload=json.loads(calls[1].kwargs["body"])
        self.assertEqual(payload["prompt"],PROMPT)
        self.assertEqual(payload["params"]["n"],1)
        for name in ("nsfw","r2","shared"):self.assertIs(payload[name],False)
        for name in ("trusted_workers","censor_nsfw","replacement_filter"):self.assertIs(payload[name],True)
        for i,c in enumerate(calls):
            self.assertEqual(self.factory.call_args_list[i].args[0],"aihorde.net")
            headers=c.kwargs["headers"]
            self.assertNotIn("Authorization",headers)
            self.assertEqual(headers.get("apikey"),KEY[HO] if i<2 else None)
            self.assertNotIn(PROMPT,c.args[1])

    def test_horde_never_follows_urls_or_displays_blocked_image(self):
        for fields in (dict(img="https://example.invalid/x.png"),dict(censored=True),
                       dict(state="censored"),dict(gen_metadata=[dict(type="censorship")])):
            item={"img":self.b64,"censored":False,**fields}
            self.queue(Reply(200,dict(done=True),{}),Reply(200,dict(done=True,generations=[item]),{}))
            self.blocked(HO)
            self.assertEqual(self.methods(),["GET","POST","GET","GET"])

    def test_horde_stop_during_submission(self):
        def finish():
            if self.methods()==["GET","POST"]:
                self.cancel.set()
                return Reply(202,dict(id=JOB),{})
            return Reply(200,USER,{})
        self.link.getresponse.side_effect=finish
        self.blocked(HO)
        self.assertEqual(self.methods(),["GET","POST","DELETE"])
        self.assertEqual(self.link.request.call_args.args[1],"/api/v2/generate/status/"+JOB)

    def test_horde_poll_failures_are_terminal(self):
        for failed in (Reply(429,{},{}),Reply(200,dict(done=False,faulted=True),{}),OSError("sensitive")):
            self.queue(failed,Reply(429,{},{}))
            self.blocked(HO)
            self.assertEqual(self.methods(),["GET","POST","GET","DELETE"])

    def test_horde_stop_during_queue(self):
        self.queue(Reply(200,dict(done=False),{}))
        with patch.object(api,"_POLL",3),patch.object(api.time,"sleep",side_effect=lambda _:self.cancel.set()):
            self.blocked(HO)
        self.assertEqual(self.methods(),["GET","POST","DELETE"])

    def test_horde_timeout_after_submission(self):
        self.queue(Reply(200,dict(done=False),{}))
        with patch.object(api,"_QUEUE_LIMIT",.05),patch.object(api,"_POLL",1):
            self.blocked(HO,expected=api.QueueExpired)
        self.assertEqual(self.methods(),["GET","POST","DELETE"])

    def test_horde_never_uses_untrusted_job_id_in_path(self):
        self.link.getresponse.side_effect=[Reply(200,USER,{}),Reply(202,dict(id="https://example.invalid/"),{})]
        self.blocked(HO)
        self.assertEqual(self.methods(),["GET","POST"])


if __name__=="__main__":unittest.main()
