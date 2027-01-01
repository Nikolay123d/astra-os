"""Synthetic, offline image generation regressions. No desktop or real account."""
import base64,io,json,socket,sys,tempfile,threading,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch,Mock

ROOT=Path(__file__).resolve().parent
ROOT=ROOT/"out/win127/release" if "--stage" in sys.argv else ROOT
sys.path[:0]=[str(ROOT),str(ROOT/"shared")]
import client,services125 as svc,imageproviders125 as api,visual_generator as visual,resources125 as gates
from PIL import Image

assert all(Path(x.__file__).resolve().parent==ROOT for x in (client,svc,api,visual,gates))
SLOT="pollinations_image"
KEY="sk_"+"offline"*5
BALANCE=b'{"balance":1,"accountBalance":{"total":1,"tier":1,"paid":0}}'

class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(socket,"getaddrinfo",side_effect=AssertionError("network")))
        self.cancel=threading.Event()
        frame=io.BytesIO()
        Image.new("RGB",(100,100),"navy").save(frame,format="PNG")
        self.png=frame.getvalue()

    def test_geometry_and_errors(self):
        for request in ("собака на уницикле","собакИе, которая едет на одном колесе на велосипеде"):
            for candidate in ("A cat on a bicycle","Dog on a bike",None,"A dog riding a unicycle"):
                result,model=visual.rewrite_scene(request,lambda *_:("LLM",candidate))
                self.assertIn("dog",result)
                self.assertIn("one visible wheel",result)
                self.assertNotIn("cat",result)
                self.assertEqual(model,"LLM" if candidate=="A dog riding a unicycle" else "local-rules")

    def test_title_and_tone(self):
        for scene in ("ведущие комедийного шоу „Сам дурак“ в студии","ведущие комедийного шоу в студиишу «Сам дурак"):
            def rewriter(rules,data):
                self.assertIn("Sam durak",json.loads(data)["titles"])
                return "LLM","Two hosts of Sam durak at a comedy studio."
            text,source=visual.rewrite_scene(scene,rewriter)
            self.assertEqual(source,"LLM")
            self.assertIn("Sam durak",text)
            self.assertIn("laughing",text)

    def test_count_style_and_secrets(self):
        q="Три собаки, акварель"
        for invalid in ("Two dogs in watercolor.","Three tiny dogs in oil.","Three dogs in watercolor. "+KEY):
            self.assertEqual(visual.rewrite_scene(q,lambda *_:("LLM",invalid)),(q,"original"))
        self.assertEqual(visual.rewrite_scene(q,lambda *_:("LLM","Three dogs in watercolor."))[1],"LLM")
        with self.assertRaises(ValueError):visual.rewrite_scene("Рисунок "+KEY,None)

    def test_paid_missing_or_empty_balance_disabled(self):
        for data in ({},{"balance":12},{"balance":0,"accountBalance":{"tier":2,"paid":0}},
                     {"balance":4,"accountBalance":{"tier":1,"paid":3}}):
            with patch.object(api,"_request",return_value=json.dumps(data).encode()) as call:
                self.assertFalse(api.check(SLOT,KEY)[0])
                with self.assertRaises(api.TryNext):api.generate(SLOT,KEY,"Sea",self.cancel)
                self.assertEqual([x.args[1] for x in call.call_args_list],["/account/balance"]*2)

    def test_quest_post_no_generated_url(self):
        ok=json.dumps(dict(data=[dict(b64_json=base64.b64encode(self.png).decode())])).encode()
        with patch.object(api,"_request",side_effect=[BALANCE,BALANCE,ok]) as call:
            self.assertTrue(api.check(SLOT,KEY)[0])
            self.assertEqual(self.png,api.generate(SLOT,KEY,"Trees",self.cancel))
            args=call.call_args.args
            self.assertEqual(args[:2],("gen.pollinations.ai","/v1/images/generations"))
            self.assertEqual(json.loads(args[4])["prompt"],"Trees")
            self.assertNotIn(KEY,str(args[4]))
        with patch.object(api,"_request",side_effect=[BALANCE,b'{"data":[{"url":"http://127.0.0.1/"}]}']) as call:
            with self.assertRaises(ValueError):api.generate(SLOT,KEY,"Trees",self.cancel)
            self.assertEqual(call.call_count,2)

    def test_timeout_before_send(self):
        with patch.object(api.ssl,"create_default_context"),patch.object(api.http.client,"HTTPSConnection") as factory:
            factory.return_value.connect.side_effect=TimeoutError()
            with self.assertRaises(api.TryNext) as ctx:api._request("example.invalid","/image","",self.cancel,b"test")
            self.assertTrue(ctx.exception.before_send)
            self.assertEqual(ctx.exception.reason,"timeout")
            factory.return_value.request.assert_not_called()

    def test_failover_same_prompt(self):
        for http,reason in ((429,"rate_limited"),(402,"quota_exhausted"),(0,"timeout")):
            folder=Path(self.enterContext(tempfile.TemporaryDirectory()))
            model=SimpleNamespace(invoke=Mock(return_value=("A dog riding a unicycle on a beach.","")),
                                  load=lambda:{"gemini":"synthetic"})
            a=SimpleNamespace(stream=None,mode="cloud",s=model,order=lambda:["gemini"],home=folder,cancel=self.cancel,
                              job124=SimpleNamespace(checkpoint=lambda *_:True),access_state118=lambda:dict(internet=True))
            vault={name:dict(key="offline",account="") for name in ("cf_image",SLOT)}
            with patch.object(svc,"_read",return_value=vault),patch.object(api,"generate",side_effect=[api._failure(reason,"failure",http),self.png]) as gen:
                _,meta=svc.create(a,dict(i=1,text="Нарисуй",online=True),"Собака на уницикле")
            model.invoke.assert_called_once()
            self.assertEqual([c.args[0] for c in gen.call_args_list],list(vault))
            self.assertEqual([c.args[2] for c in gen.call_args_list],[meta["visual127"]["promptEn"]]*2)
            self.assertEqual(meta["visual127"]["status"],"ok")
            if http:self.assertEqual(gates.ResourceCascadeManager(folder).status("images","cf_image"),reason)

    def test_local_mode_never_uses_cloud_language_model(self):
        a=SimpleNamespace(mode="local",access_state118=lambda:dict(internet=True),cancel=self.cancel,order=Mock())
        text,provider=svc._rewrite(a,"Собака на уницикле",None)
        a.order.assert_not_called()
        self.assertEqual(provider,"local-rules")


if __name__=="__main__":unittest.main(argv=[sys.argv[0]])
