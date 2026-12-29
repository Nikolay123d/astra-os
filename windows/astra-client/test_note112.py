"""Run the Windows memory RPC with real DPAPI and a temporary, keyless profile."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
BASE=Path(__file__).resolve().parent
sys.path[:0]=[str(BASE), str(BASE/"out/win111/release")]
import client
import preferences
import memory_store as store


class Notes(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home=Path(folder.name)
        self.attach()
    def attach(self):
        self.app=client.Client(self.home)
        self.app.handle(dict(op="commands"))
        self.app.s.answer=Mock(side_effect=AssertionError("Unexpected cloud request"))
        self.app.local.reply=Mock(side_effect=AssertionError("Unexpected LLM request"))
        self.addCleanup(self.app.local.close)
    def memory(self,**params):
        return self.app.handle(dict(op="memory",**params))
    def test_create_update_reopen_remove(self):
        first="Люблю говорить о садах"
        second="Отвечай с примерами про сирень"
        items=self.memory(note=dict(id="",kind="Общение",text=first,private=False))["items"]
        self.assertEqual(len(items),1)
        key=items[0]["id"]
        self.assertTrue(items[0]["private"])
        self.assertEqual(items[0]["source"],store.MANUAL)
        self.assertEqual(self.app.memory.search("садах")[0]["text"],first)
        self.assertIn(first,preferences.instructions(self.app.settings,True,self.app.memory))
        self.assertNotIn(first,preferences.instructions(self.app.settings,False,self.app.memory))
        self.attach()
        note=self.memory(note=dict(id=key,kind="Общение",text=second,private=False))["items"]
        self.assertEqual([(r["id"],r["text"],r["private"]) for r in note],[(key,second,True)])
        self.attach()
        self.assertEqual(self.memory()["items"][0]["text"],second)
        self.assertNotIn(first,str(self.app.memory.list()))
        self.assertNotIn(second,preferences.instructions(self.app.settings,False,self.app.memory))
        self.assertIn(second,preferences.instructions(self.app.settings,True,self.app.memory))
        for filename in ["profile.dpapi","memory.sqlite3"]:
            raw=(self.home/filename).read_bytes()
            for word in (first,second):
                self.assertNotIn(word.encode(),raw)
        self.assertEqual(self.memory(remove=key)["items"],[])
        self.attach()
        self.assertEqual(self.app.memory.list(),[])
    def test_reject_invalid_edits(self):
        for item in [None,False,{},{"text":"  "},{"text":"Новый","id":"a"*16},
                     {"text":"коротко","kind":"x"*41},{"text":"пароль abc"},{"text":"a@b.example"},
                     {"text":"А"*601},{"kind":"Пароль","text":"Не запоминай"}]:
            self.assertIn("error",self.memory(note=item))
        self.assertEqual(self.memory()["items"],[])
        self.assertEqual(self.app.memory.list(),[])
    def test_private_replacement_and_disabled_recall(self):
        self.app.settings["preferences"]=preferences.observe({},"Я люблю поезда",False)
        key=self.app.settings["preferences"][0]["id"]
        self.app.memory.observe("Я люблю поезда","",False,items=self.app.settings["preferences"])
        text="Я люблю пешие прогулки"
        self.memory(note=dict(id=key,text=text,kind="Общение"))
        item=preferences.observe(self.app.settings,text,False)[0]
        self.assertTrue(item["private"])
        self.assertEqual(item["id"],key)
        self.assertNotIn(text,preferences.instructions(self.app.settings,False))
        self.memory(enabled=False)
        self.assertEqual(self.app.memory.search("прогулки"),[])
        self.assertNotIn(text,preferences.instructions(self.app.settings,True,self.app.memory))
        self.memory(clear=True)
        self.assertEqual(self.app.memory.list(),[])


if __name__=="__main__":
    unittest.main(verbosity=2)
