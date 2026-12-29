"""Execute with out/core/runtime/python.exe -B -X utf8 test_client.py"""
import client as c
from pathlib import Path
import tempfile,unittest,os,json
from unittest.mock import patch

def key(p):
    return {"groq":"gsk_","gemini":"AIza","openrouter":"sk-or-","nvidia":"nvapi-"}.get(p,"")+"unused_fixture_only_12345678"
class ClientTest(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.cl=c.Client(self.root)
        self.cl.verify=lambda p,k:"OK"
    def test_gate(self):
        self.assertIn("error",self.cl.handle(dict(op="chat",text="test")))
        self.assertIn("error",self.cl.enter(list(c.REGISTRY)))
        self.cl.verify=lambda p,k:"429"
        self.assertEqual(self.cl.test("groq",key("groq"),"")["status"],"429")
        self.assertFalse(self.cl.valid)
        self.assertIn("error",self.cl.enter(list(c.REGISTRY)))
        self.assertFalse(self.cl.s.path.exists())
    def test_multikey(self):
        for size,p in enumerate(c.REGISTRY,1):
            self.cl.test(p,key(p),"1"*32)
            order=[p]+[x for x in c.REGISTRY if x!=p]
            record=self.cl.enter(order)
            self.assertTrue(record["entered"])
            self.assertEqual(record["order"][0],p)
            reloaded=c.Client(self.root)
            self.assertFalse(reloaded.unlocked)
            self.assertEqual(len(reloaded.s.load()),size)
            self.assertNotIn(key(p).encode(),b"".join(x.read_bytes() for x in self.root.iterdir()))
        for p in c.REGISTRY:self.cl.handle(dict(op="remove",provider=p))
        self.assertFalse(self.cl.unlocked)
    def test_conversation(self):
        for p in ("gemini","groq"):self.cl.test(p,key(p),"")
        self.cl.enter(["gemini"]+[x for x in c.REGISTRY if x!="gemini"])
        with patch.object(c.api,"call",side_effect=[("","HTTP 429"),("Первая реплика",""),("Вторая реплика","")]) as send:
            row=self.cl.handle(dict(op="chat",text="Расскажи о море",i=1))["session"]
            self.assertEqual(row["messages"][-1]["text"],"Первая реплика")
            row=self.cl.handle(dict(op="chat",text="Продолжай",i=2,sid=row["id"]))["session"]
            self.assertEqual([x.args[0] for x in send.call_args_list],["gemini","groq","groq"])
            self.assertIn("Первая реплика",send.call_args.args[2])
        self.assertEqual(c.Client(self.root).settings["sessions"][0],row)
        self.assertNotIn("Первая реплика".encode(),self.cl.path.read_bytes())
        self.assertNotIn("Первая реплика",self.cl.s.ledger.path.read_text())
if __name__=="__main__":unittest.main()
