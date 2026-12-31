"""Offline test of image BYOK storage, consent, failover and verified chat PNG."""
from pathlib import Path
import tempfile,sys,unittest,io,threading,hashlib
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/"shared")]
from PIL import Image
import client,services125 as service,imageproviders125 as providers, research113 as r

class ImageBridge(unittest.TestCase):
 def setUp(self):
    self.enterContext(patch("socket.getaddrinfo",side_effect=AssertionError("network not allowed")))
    self.home=Path(self.enterContext(tempfile.TemporaryDirectory()))
    self.a=client.Client(self.home)
    self.addCleanup(self.a.local.close)
    self.addCleanup(self.a.asr.close)
    self.a.dispatch118(dict(op="access118",action="accept",confirmed=True))
    self.a.dispatch118(dict(op="commands"))
    self.a.unlocked=True
    self.a.mode="local"
    self.events=[]
    self.a.stream=lambda _,data:self.events.append(data)
    self.key="test_"+"k"*32
    self.check=self.enterContext(patch.object(providers,"check",return_value=(True,"ok")))
    self.image=self.enterContext(patch.object(providers,"generate"))
 def keys(self,action,slot="hf_image"):
    return self.a.dispatch118(dict(op="keys125",action=action,slot=slot,key=self.key,account=""))
 def ask(self):
    return self.a.dispatch118(dict(op="chat",text="Сгенерируй картинку оранжевого шара",i=9,online=True,sid=""))["session"]["messages"][-1]
 def test_volunteer_consent(self):
    self.assertFalse(self.keys("check","horde_image")["ok"])
    self.check.assert_not_called()
    reply=self.a.dispatch118(dict(op="keys125",action="check",slot="horde_image",key=self.key,volunteerConsent=True))
    self.assertTrue(reply["ok"])
    self.assertTrue(service._read(self.home)["horde_image"]["volunteerConsent"])
    self.assertTrue(self.keys("remove","horde_image")["ok"])
    self.assertFalse(self.keys("status")["order"])
 def test_storage(self):
    self.check.return_value=(False,"denied")
    self.assertFalse(self.keys("check")["ok"])
    self.assertEqual(self.keys("status")["order"],[])
    self.check.return_value=(True,"ok")
    self.keys("check")
    self.assertNotIn(self.key.encode(),service._path(self.home).read_bytes())
    self.assertNotIn(self.key,str(self.keys("status")))
    self.assertEqual(self.keys("status")["order"],["hf_image"])
    self.keys("check","cf_image")
    self.keys("prefer","cf_image")
    self.assertEqual(self.keys("status")["order"],["cf_image","hf_image"])
    self.keys("remove","cf_image")
    self.assertEqual(self.keys("status")["order"],["hf_image"])
 def test_image(self):
    self.keys("check");self.keys("check","cf_image")
    f=io.BytesIO()
    Image.new("RGB",(32,32),(20,30,40)).save(f,format="PNG")
    self.image.side_effect=[providers.TryNext("HTTP 429"),f.getvalue()]
    msg=self.ask()
    self.assertNotIn(self.key,str(msg)+str(self.events))
    self.assertEqual([x.args[0] for x in self.image.call_args_list],["hf_image","cf_image"])
    self.assertEqual([x.args[2] for x in self.image.call_args_list],["оранжевого шара"]*2)
    self.assertTrue(any(x.get("document119")=="image125" for x in self.events))
    out=msg["generated125"]
    file=self.home/"Documents117"/out["name"]
    self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(),out["sha256"])
    self.assertTrue(self.a.dispatch118(dict(op="generated-preview125",**out))["jpg"])
    self.assertIn("error",service.preview(self.home,dict(out,sha256="0"*64)))
    self.assertIn("error",service.preview(self.home,dict(out,name="../bad")))
 def test_no_retry_after_unknown_or_safety(self):
    self.keys("check");self.keys("check","cf_image")
    for exc in (ValueError("Фильтр безопасности"),ValueError("Результат неизвестен"),TimeoutError()):
        self.image.reset_mock()
        self.image.side_effect=exc
        self.assertNotIn("generated125",self.ask())
        self.image.assert_called_once()
 def test_opt_out(self):
    self.assertNotIn("generated125",self.ask())
    self.keys("check")
    self.a.dispatch118(dict(op="access118",action="set",internet=False,confirmed=True))
    self.assertNotIn("generated125",self.ask())
    self.image.assert_not_called()
 def test_not_commands(self):
    for q in ["Найди картинку лодки","Не создавай изображение","Как нарисовать картинку?","Напиши отчёт с фото","Расскажи, как создать картинку"]:
        self.assertIsNone(service.prompt(q))
    for q in ["Нарисуй лодку","Створи зображення човна","Generate an image of a boat"]:
        self.assertTrue(service.prompt(q))
 def test_no_secret_in_transport_or_model_context(self):
    with patch.object(service,"search_key",return_value=self.key),patch.object(r.http.client,"HTTPSConnection") as connector:
        conn=connector.return_value
        res=conn.getresponse.return_value.__enter__.return_value
        res.status=403
        token=r.SEARCH_PROFILE.set(self.home)
        try:
            u=r._PublicPost("parking policies in cities")
            _,events=r._batch1222([("tavily",2,u,r._tavily_rows)],threading.Event(),2)
        finally:r.SEARCH_PROFILE.reset(token)
        self.assertEqual(conn.request.call_args.args,("POST","/search"))
        self.assertEqual(conn.request.call_args.kwargs["headers"]["Authorization"],"Bearer "+self.key)
        self.assertNotIn(self.key,str(events[0].diagnostic())+conn.request.call_args.kwargs["body"])
        self.assertNotIn("parking",str(events[0]))
        self.assertEqual(events[0].diagnostic()["public_query"],"parking policies in cities")
        self.assertEqual(len(events),1)
    self.assertIsNone(r.SEARCH_PROFILE.get())
    self.assertFalse(r._CROSS_RECORD.fullmatch("https://api.crossref.org/works/10.0000/foo?key=123"))
    self.assertFalse(r._cross_allowed("https://api.crossref.org/works?query.title=other"))
if __name__=="__main__":unittest.main()
