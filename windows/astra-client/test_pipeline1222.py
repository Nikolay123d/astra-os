"""RC12.2. Real client dispatch, document planning, review, persistence and export.
Synthetic four-provider outage and model replies. No profile, network or audio.
"""
from pathlib import Path
import hashlib
import json
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
STAGE="--stage" in sys.argv
BASE=ROOT/"out/win1223/release" if STAGE else ROOT
sys.path[:0]=[str(BASE),str(ROOT/"shared")]
import client
import documents117 as docs
import editorial120 as ed
import research113 as lookup
import works117 as works

if not all(Path(module.__file__).resolve().parent==BASE for module in (client,docs,ed,lookup,works)):
    raise ImportError("Unexpected client or document module directory")

TOPIC="Вітрова енергія"
HEADINGS=["Вступ","Розподіл","Планування"]
COMMAND="""Створи звіт wind.md українською мовою з джерелами та висновками. До 460 слів.
Якщо роботу перервано, покажи кнопку «Наступний розділ».
Тема: Вітрова енергія
- Раздел 1. Вступ
- Раздел 2. Розподіл
- Раздел 3. Планування"""
SIMPLE="Створи звіт wind.md про «Вітрову енергію» на 3 розділи та висновки з джерелами. До 460 слів."
PARTS=[
    "## Вступ\nСила вітру обертає лопаті турбіни. Рух передається генератору, у якому виробляється електрична енергія.",
    "## Розподіл\nПотужність станції залежить від погоди. Диспетчери мережі порівнюють прогноз із попитом, щоб вчасно залучити резервні потужності.",
    "## Планування\nІнженери враховують коливання вітру та обмеження електромережі. Це допомагає визначити місце для нового обладнання.\n\n### Висновки\nВітрові станції варто проєктувати з урахуванням доступу до мережі та обсягів резерву."
]

def outage():
    return [dict(level=i,provider=provider,http_status=code,reason=reason,count=0,latency_ms=i)
            for i,(provider,code,reason) in enumerate((
               ("bing",429,"http_error"),("duckduckgo",None,"timeout"),
               ("wikipedia",503,"http_error"),("local_cache",None,"cache_miss")),1)]

class Pipeline(unittest.TestCase):
    def setUp(self):
        self.home=Path(self.enterContext(tempfile.TemporaryDirectory()))
        for obj,key in [(socket,"getaddrinfo"),(socket.socket,"connect"),(socket.socket,"connect_ex")]:
            self.enterContext(patch.object(obj,key,side_effect=AssertionError("Network disabled")))
        self.client=client.Client(self.home)
        self.addCleanup(self.client.local.close)
        self.addCleanup(self.client.asr.close)
        ui=self.client.dispatch118(dict(op="access118",action="accept",confirmed=True))
        self.assertTrue(ui["access118"]["accepted"])
        self.client.mode="cloud"
        self.client.unlocked=True
        self.client.order=lambda *unused:["groq"]
        self.progress=[]
        self.client.stream=lambda key,data:self.progress.append(dict(data))
        self.calls=[]
        self.crash=0
        self.client.s.answer=self.answer
        self.lookup=self.enterContext(patch.object(lookup,"cascade1222",side_effect=lambda *a,**kw:([],outage())))
        self.produce=self.enterContext(patch.object(works,"produce",wraps=works.produce))
        self.sid=""

    def answer(self,line,kind,progress,cancelled,accept):
        self.assertTrue(line.startswith(works._DOCUMENT))
        task=json.loads(line[len(works._DOCUMENT):])
        self.assertFalse(task.get("материалы"))
        number=task["номер"]
        self.calls.append(number)
        if self.crash==number:
            raise TimeoutError("Synthetic provider timeout")
        body=PARTS[number-1]
        if accept(body):
            return "groq",body

    def send(self,text,**metadata):
        before=self.produce.call_count
        result=self.client.dispatch118(dict(op="chat",online=True,sid=self.sid,i=before+1,text=text,**metadata))
        self.assertEqual(self.produce.call_count,before+1)
        self.assertIn("session",result,result.get("error"))
        row=result["session"]
        self.sid=row["id"]
        self.assertEqual(row["messages"][-2]["role"],"user")
        m=row["messages"][-1]
        self.assertEqual(m["role"],"assistant")
        return m

    def check_outage(self,msg):
        manifest=msg["sourceManifest"]
        self.assertEqual(manifest["mode"],"search_unavailable_llm_fallback")
        self.assertIs(manifest["search_used"],False)
        self.assertTrue(manifest["reason"])
        self.assertEqual(manifest["providers"],outage())
        self.assertFalse(manifest["entries"])
        self.assertFalse(msg.get("sources"))
        self.assertEqual(msg["verification"],"unverified")
        self.assertEqual(msg["toolStatus"]["search"],"unavailable")
        self.assertFalse(msg.get("draftOffer"))
        self.assertEqual(self.lookup.call_count,1)

    def verify_file(self,m,n):
        self.assertEqual(m["document"],dict(done=n,planned=3))
        self.assertEqual(m["toolStatus"]["export"],"saved" if n==3 else "partial")
        meta=m["file"]
        self.assertEqual(meta["suggested"],"wind.md")
        path=docs.resolve_file(self.home,meta["name"],meta["sha256"])
        self.assertTrue(path.resolve().is_relative_to(self.home.resolve()))
        data=path.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),meta["sha256"].lower())
        self.assertEqual(len(data),meta["size"])
        text=data.decode("utf-8-sig")
        headings=[line for line in text.splitlines() if line.startswith("## ")]
        self.assertEqual(headings,["## Розділ %d. %s"%(i,h) for i,h in enumerate(HEADINGS[:n],1)])
        self.assertEqual(text.count("генератору"),1)
        self.assertNotRegex(text,r"https?://|\[\d+\]")
        if n==3:
            self.assertIn("Висновки",text)
            self.assertFalse(m.get("noSpeech"))
            self.assertFalse(m.get("resumable"))
        return data

    def test_parser(self):
        parsed=docs.parse_request(COMMAND)
        self.assertEqual(parsed["action"],"create")
        self.assertEqual(parsed["topic"],TOPIC)
        self.assertEqual(parsed["chapters"],3)
        self.assertEqual(parsed["chapter_inputs"],HEADINGS)
        self.assertEqual(parsed["format"],"md")
        self.assertEqual(parsed["language"],"uk")

    def test_automatic_document(self):
        m=self.send(COMMAND)
        self.check_outage(m)
        self.assertEqual(self.calls,[1,2,3])
        self.assertEqual(len(self.client.settings["sessions"][0]["messages"]),2)
        query=self.lookup.call_args.args[0]
        self.assertIn(TOPIC,query)
        self.assertNotRegex(query,r"Наступний розділ|wind\.md|Раздел")
        self.verify_file(m,3)
        events=[x.get("document119") for x in self.progress]
        self.assertIn("review",events)
        self.assertLess(events.index("review"),events.index("save"))

    def test_resume(self):
        self.crash=2
        m=self.send(SIMPLE)
        self.check_outage(m)
        self.verify_file(m,1)
        self.assertTrue(m["resumable"])
        self.crash=0
        again=self.send("Наступний розділ",doc_id=m["draft"],manifest_id=m["sourceManifest"]["id"])
        self.assertEqual(again["draft"],m["draft"])
        self.assertEqual(again["sourceManifest"]["id"],m["sourceManifest"]["id"])
        self.assertIs(again["sourceManifest"]["search_used"],False)
        self.assertEqual(self.calls,[1,2,2,3])
        self.assertEqual(self.lookup.call_count,1)
        self.verify_file(again,3)

    def test_no_model_reply(self):
        self.crash=1
        m=self.send(SIMPLE)
        self.check_outage(m)
        self.assertEqual(m["document"]["done"],0)
        self.assertNotIn("file",m)
        self.assertIs(m.get("noSpeech"),True)

    def test_export_failure(self):
        with patch.object(docs,"export_draft",side_effect=PermissionError("Synthetic write failure")):
            m=self.send(SIMPLE)
        self.assertEqual(self.calls,[1,2,3])
        self.assertNotIn("file",m)
        self.assertEqual(m["toolStatus"]["export"],"unavailable")
        self.assertIs(m.get("noSpeech"),True)

if __name__=="__main__":
    print("RC12.2", "stage" if STAGE else "source", "synthetic model and search, isolated files",flush=True)
    unittest.main(argv=[sys.argv[0]],verbosity=2)
