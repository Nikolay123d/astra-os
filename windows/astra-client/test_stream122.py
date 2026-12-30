"""Use the real RC12 chat, Groq SSE reader and race arbiter against isolated transports."""
from pathlib import Path
import io
import json
import sys
import tempfile
import threading
import unittest
import base64
import wave
from unittest.mock import patch
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parent
SRC=ROOT/"out/win122/release" if "--stage" in sys.argv else ROOT
sys.path[:0]=[str(SRC),str(ROOT),str(ROOT/"shared"),str(ROOT/"out/win122/release"),str(ROOT.parent)]
import client
import expert_api as api
import voice

def event(content=None,finish=None,**extra):
    row={"choices":[{"index":0,"delta":dict(content=content,**extra),"finish_reason":finish}]}
    return b"data: "+json.dumps(row).encode()+b"\n\n"

END=event(finish="stop")+b"data: [DONE]\n"
FIRST="Первое предложение уже готово."
LAST=" Ответ продолжается."
class Response(io.BytesIO):
    status=200
    headers={"Content-Type":"text/event-stream; charset=utf-8"}

class StreamTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        c=self.c=client.Client(Path(self.tmp.name))
        self.addCleanup(c.local.close)
        self.addCleanup(c.asr.close)
        self.frames=[]
        self.packets=[]
        self.payload=event(reasoning="internal")+event(FIRST)+event(LAST)+END
        c.mode="cloud";c.unlocked=True
        c.stream=lambda i,data:self.frames.append(data)
        c.order=lambda *args:["groq"]
        c.s.client_order=lambda:["groq"]
        c.s.order=lambda *args:["groq"]
        c.s.available=lambda name:True
        c.s.load=lambda:{"groq":api.PROVIDERS["groq"][3]+"0"*24}
        c.s.ledger.record=lambda *args:None
        c.s.failed=lambda *args:None
        def fake_open(req,timeout):
            self.packets.append(json.loads(req.data))
            return Response(self.payload)
        self.stub=patch.object(api,"build_opener",return_value=SimpleNamespace(open=fake_open))
        self.stub.start()
        self.addCleanup(self.stub.stop)

    def ask(self):
        return self.c.chat(dict(i=4,text="Объясни явление дифракции простыми словами",online=False))

    def test_cloud_stream(self):
        result=self.ask()
        self.assertIn("session",result)
        self.assertTrue(self.packets[0]["stream"])
        self.assertEqual(self.frames[0]["delta"],FIRST)
        self.assertEqual("".join(d["delta"] for d in self.frames),FIRST+LAST)
        self.assertEqual(result["session"]["messages"][-1]["text"],FIRST+LAST)
        self.assertNotIn("internal",json.dumps([result,self.frames]))

    def test_local_no_cloud(self):
        self.c.mode="local"
        def local(*args):
            self.c.local.on_delta(FIRST)
            self.assertEqual(self.frames[0]["delta"],FIRST)
            self.c.local.on_delta(LAST)
            return FIRST+LAST
        self.c.local.reply=local
        result=self.ask()
        self.assertIn("session",result)
        self.assertFalse(self.packets)
        self.assertIsNone(self.c.local.on_delta)

    def test_existing_voice_samples(self):
        # The staged fixed phrases play without loading torch. Never synthesize
        # model output in these tests or cache anything in a real profile.
        assets=(ROOT/"out/win122/release" if SRC==ROOT else SRC)/"speech"
        with patch.object(voice,"MODEL",assets/"v5_5_ru.pt"),patch.object(
            voice,"PROMPT_FILE",assets/"kseniya-prompts.zip"),patch.object(
            voice.subprocess,"Popen",side_effect=AssertionError("unexpected worker")):
            for line in voice.PROMPTS+voice.GUIDE:
                clip=voice.audio(line,"kseniya")
                self.assertTrue(clip.get("cached"),line)
                with wave.open(io.BytesIO(base64.b64decode(clip["wav"])),"rb") as wav:
                    self.assertGreater(wav.getnframes(),0)
                    self.assertEqual(wav.getnchannels(),1)

    def test_hidden_local(self):
        self.c.mode="local"
        chunks=["<th","ink>internal. ","never speak.</thi","nk>",FIRST,LAST]
        def local(*args):
            for piece in chunks:self.c.local.on_delta(piece)
            return "".join(chunks)
        self.c.local.reply=local
        result=self.ask()
        self.assertEqual("".join(d["delta"] for d in self.frames),FIRST+LAST)
        self.assertEqual(result["session"]["messages"][-1]["text"],FIRST+LAST)

    def test_hybrid_public_only(self):
        self.c.mode="hybrid"
        def fail(*args):
            self.c.local.on_delta("local-private")
            raise RuntimeError()
        self.c.local.reply=fail
        result=self.ask()
        self.assertIn("session",result)
        self.assertNotIn("local-private",json.dumps(self.packets))
        self.assertTrue(self.frames[1]["restart"])
        self.assertEqual(self.frames[2]["delta"],FIRST)

    def test_cancel(self):
        def cancel(i,data):
            self.frames.append(data)
            self.c.cancel.set()
        self.c.stream=cancel
        result=self.ask()
        self.assertIn("error",result)
        self.assertEqual(len(self.frames),1)
        self.assertFalse(self.c.settings["sessions"])

    def test_malformed_stream(self):
        for bad in [event("unsafe",tool_calls=[{}]),event("unsafe",finish="length"),
                    event("<think>internal"),event("password=synthetic.")+END,event(FIRST),event(FIRST)+b"data: [DONE]\n",
                    b"data: {bad}\n",b"data: "+b"z"*97000+b"\n"]:
            with self.assertRaises(ValueError):api._groq_chat(Response(bad),lambda t:None,None)

    def test_early_callback(self):
        announced=threading.Event()
        class Guard(Response):
            def readline(obj,*args):
                if obj.tell()>=len(event(FIRST)):
                    self.assertTrue(announced.is_set())
                return super().readline(*args)
        api._groq_chat(Guard(event(FIRST)+END),lambda t:announced.set(),None)
        self.assertTrue(announced.is_set())

    def test_non_streaming_probe(self):
        self.payload=json.dumps({"choices":[{"message":{"content":"готово"}}]}).encode()
        answer,error=api.call("groq",self.c.s.load()["groq"],"test",probe=True,on_delta=self.fail)
        self.assertFalse(error)
        self.assertEqual(answer,"готово")
        self.assertFalse(self.packets[0]["stream"])

    def test_fallback_does_not_mix(self):
        self.c.s.client_order=lambda:["groq","groq_light"]
        self.c.s.load=lambda:{"groq":"no-real-key"}
        def respond(name,key,line,timeout,results,*args):
            if name=="groq":
                results.put((name,FIRST,None))
                results.put((name,"","interrupted"))
            else:
                # This partial should reach the user only after a restart.
                results.put((name,LAST,None))
                results.put((name,LAST,""))
        self.c.s._request=respond
        result=self.ask()
        self.assertIn("session",result)
        self.assertEqual([d["delta"] for d in self.frames],[FIRST,"",LAST])
        self.assertTrue(self.frames[1]["restart"])
        self.assertEqual(result["session"]["messages"][-1]["text"],LAST)

    def test_parallel_reply_keeps_leader(self):
        self.c.s.client_order=lambda:["groq","groq_light"]
        self.c.s.load=lambda:{"groq":"no-real-key"}
        shadow=threading.Event()
        def respond(name,key,line,timeout,results,*args):
            if name=="groq":
                results.put((name,FIRST,None))
                shadow.wait(2)
                results.put((name,LAST,None))
                results.put((name,FIRST+LAST,""))
            else:
                results.put((name,"alternate",None))
                results.put((name,"alternate",""))
                shadow.set()
        self.c.s._request=respond
        with patch.object(api,"TIMING",{True:(.01,4),False:(.01,4)}):
            result=self.ask()
        self.assertTrue(shadow.is_set())
        self.assertEqual([d["delta"] for d in self.frames],[FIRST,LAST])
        self.assertEqual(result["session"]["messages"][-1]["text"],FIRST+LAST)

if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]],verbosity=2)
