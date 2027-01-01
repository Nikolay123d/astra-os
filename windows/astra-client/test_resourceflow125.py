"""Temporary Windows profile, actual dispatch, storage and exporter, stub HTTP/LLM."""
import sys, tempfile, secrets, io, unittest, time, threading
from pathlib import Path
from unittest.mock import patch
from PIL import Image

root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root/"shared")]
import client, resources125 as r, services125 as svc, imageproviders125 as images, resourceflow125 as flow

class Flow(unittest.TestCase):
    def setUp(self):
        self.home=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch("socket.getaddrinfo",side_effect=AssertionError("network")))
        self.app=client.Client(self.home)
        self.addCleanup(self.app.local.close)
        self.addCleanup(self.app.asr.close)
        self.dispatch=self.app.dispatch118
        self.dispatch(dict(op="access118",action="accept",confirmed=True))
        self.app.unlocked=True
        self.app.mode="local"
        self.key=secrets.token_hex(18)
        self.enterContext(patch.object(images,"check",return_value=(True,"ok")))
        pic=io.BytesIO()
        Image.new("RGB",(20,20),(10,100,150)).save(pic,"PNG")
        self.raw=pic.getvalue()
        self.make=self.enterContext(patch.object(images,"generate",return_value=self.raw))
        self.q="Нарисуй лунный пейзаж с маяком"
        self.i=0
        self.output=[]
        self.app.stream=lambda i,v:self.output.append(v)

    def send(self,subject=None,**kw):
        self.i+=1
        data=dict(op="chat",text=subject or self.q,sid="",online=True,i=self.i)
        return self.dispatch({**data,**kw})
    def setup_key(self,slot,layer="images"):
        data=self.dispatch(dict(op="resource125",action="check",slot=slot,key=self.key,layer=layer))
        self.assertTrue(data["ok"],data)
        return data
    def resume(self,result,order=None,action="retry",**kw):
        row=result["session"]
        data=dict(sid=row["id"],resourceResume=row["messages"][-1]["resourceRequest"]["id"],
                  resourceOrder=order or [],resourceAction=action)
        return self.send(row["messages"][-2]["text"],**{**data,**kw})
    def test_a_lazy_two_images_and_exactly_once(self):
        first=self.send()
        self.make.assert_not_called()
        self.assertEqual(first["session"]["messages"][-1]["resourceRequest"]["layer"],"images")
        providers=self.dispatch(dict(op="resource125",action="status",layer="images"))["providers"]
        self.assertEqual(set(providers),{"cf_image","hf_image","stability_image","horde_image","horde_anon_image","pollinations_image"})
        self.assertEqual(providers["pollinations_image"]["quotaType"],"other")
        self.assertFalse(providers["horde_anon_image"]["connected"])
        self.assertEqual(providers["horde_anon_image"]["quotaType"],"free")
        self.assertEqual(providers["stability_image"]["quotaType"],"starter")
        self.assertEqual(providers["cf_image"]["quotaType"],"regular")
        self.setup_key("hf_image");self.setup_key("cf_image")
        order=["cf_image","hf_image"]
        self.assertIn("error",self.resume(first,order,text="Нарисуй другое"))
        self.assertIn("error",self.resume(first,order,sid="another"))
        result=self.resume(first,order)
        rows=result["session"]["messages"]
        self.assertEqual(len(rows),2)
        self.assertIn("generated125",rows[-1])
        self.assertEqual(rows[0]["text"],self.q)
        self.assertEqual(self.make.call_args.args[0],"cf_image")
        self.assertEqual(self.make.call_args.args[2],"лунный пейзаж с маяком")
        self.assertEqual(svc.manage(self.home,dict(action="status"),True)["order"],order)
        self.assertIn("error",self.resume(first,order))
        self.make.assert_called_once()
        self.assertTrue(any(x.get("document119")=="image125" for x in self.output))
        self.assertNotIn(self.key,str(self.output)+str(result))
        self.assertFalse(any(self.key.encode() in p.read_bytes() for p in self.home.glob("*.dpapi")))
    def test_b_429_and_persistent_status(self):
        for slot in ("hf_image","cf_image"):self.setup_key(slot)
        self.make.side_effect=[images.TryNext("HTTP 429"),self.raw,self.raw]
        message=self.send()["session"]["messages"][-1]
        trace=message["resourceManifest"]
        self.assertEqual([x["status"] for x in trace["events"]],["rate_limited","active"])
        self.assertIn("Hugging Face",trace["summary"])
        self.assertIn("Cloudflare",trace["summary"])
        self.send()
        self.assertEqual([c.args[0] for c in self.make.call_args_list],["hf_image","cf_image","cf_image"])
        self.assertEqual(r.ResourceCascadeManager(self.home).status("images","hf_image"),"rate_limited")
    def test_c_exhausted_and_cloud_recovery(self):
        self.setup_key("hf_image")
        self.make.side_effect=images.TryNext("HTTP 402")
        self.assertEqual(self.send()["session"]["messages"][-1]["resourceRequest"]["reason"],"exhausted")
        with patch.object(svc,"_tavily_check",return_value=(True,"ok")):self.setup_key("tavily","search")
        m=r.ResourceCascadeManager(self.home)
        for layer,slot in [("search","tavily"),("llm","gemini")]:m.record(layer,slot,402)
        self.app.mode="cloud";self.app.valid={"gemini"}
        result=self.send("Сочини забавное четверостишие")
        request=result["session"]["messages"][-1]["resourceRequest"]
        self.assertEqual(request["layer"],"llm")
        self.assertFalse(request["allowSkip"])
        self.assertEqual(self.dispatch(dict(op="resource125",action="status",layer="search"))["providers"]["tavily"]["status"],"quota_exhausted")
        with patch.object(self.app,"verify",return_value="OK"):
            checked=self.setup_key("cohere","llm")
        self.assertNotIn(self.key,str(checked))
        with patch.object(self.app.s,"answer",return_value=("cohere","Готовый текст")):
            reply=self.resume(result,["cohere"])
        self.assertEqual(reply["session"]["messages"][-1]["text"],"Готовый текст")
    def test_cancellation_and_skip(self):
        start=self.send()
        with patch.object(self.app.local,"reply",return_value="Над морем мерцает маяк.") as model:
            msg=self.resume(start,action="skip")["session"]["messages"][-1]
        self.assertIn("маяк",msg["text"])
        self.assertNotIn("resourceRequest",msg)
        self.assertIn("лунный пейзаж",str(model.call_args))
        self.make.assert_not_called()
    def test_doc_and_image_do_not_repeat_export(self):
        q="Создай документ lighthouse.md о маяках. Нарисуй маяк ночью"
        self.assertEqual(flow.shape(q)[1],"маяк ночью")
        with patch.object(client.works117,"produce",return_value=("Текст документа",dict(file=dict(name="lighthouse.md")))) as export:
            start=self.send(q)
            self.setup_key("hf_image")
            result=self.resume(start,["hf_image"])["session"]["messages"][-1]
            export.assert_called_once()
        self.assertIn("generated125",result)
        self.assertEqual(result["file"]["name"],"lighthouse.md")
        self.assertNotIn("resourceRequest",result)
        self.assertEqual(self.make.call_args.args[2],"маяк ночью")
    def test_status_expiry_and_isolation(self):
        clock=[1000]
        m=r.ResourceCascadeManager(self.home,lambda:clock[0])
        m.record("search","tavily",429,retry_after=3)
        m.record("llm","groq",401)
        self.assertFalse(m.available("llm","groq_light"))
        self.assertTrue(m.available("images","hf_image"))
        self.assertFalse(m.available("search","tavily"))
        clock[0]+=4
        self.assertTrue(m.available("search","tavily"))
        m.record("images","hf_image",0,self.key)
        self.assertNotIn(self.key,str(m.report()))
if __name__=="__main__":unittest.main()
