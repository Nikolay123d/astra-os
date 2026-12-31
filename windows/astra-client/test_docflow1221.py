"""Document recovery invariants. Isolated client, synthetic provider and public-source fixture."""
from pathlib import Path
import tempfile,sys,unittest,hashlib,threading,json
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
STAGE="--stage" in sys.argv
BASE=ROOT/"out/win1222/release" if STAGE else ROOT
sys.path[:0]=[str(BASE),str(ROOT/"shared")]
import client,works117 as w,documents117 as d,editorial120 as ed
assert all(Path(x.__file__).parent==BASE for x in (client,w,d,ed))

REF=dict(title="Вітрова енергія",excerpt="Електрична енергія від вітру надходить до мережі. Вітрові станції потребують резерву потужності, оскільки виробництво змінюється.",url="https://example.org/study",verified=True,source_kind="page")
PARTS=["## Вступ\nСила вітру обертає лопаті турбіни. Рух передається генератору, у якому виробляється електрична енергія.",
       "## Розподіл\nПотужність станції залежить від погоди. Диспетчери мережі порівнюють прогноз із попитом, щоб вчасно залучити резервні потужності.",
       "## Планування\nІнженери враховують коливання вітру та обмеження електромережі. Це допомагає визначити місце для нового обладнання.\n\n### Висновки\nВітрові станції варто проєктувати з урахуванням доступу до мережі та обсягів резерву."]
COMMAND="Створи звіт wind.md про «Вітрову енергію» на 3 розділи та висновки з джерелами. До 460 слів."
class Flow(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.home=Path(self.tmp.name)
    self.a=client.Client(self.home)
    self.addCleanup(self.a.local.close);self.addCleanup(self.a.asr.close)
    assert self.a.dispatch118(dict(op="access118",action="accept",confirmed=True))["access118"]["accepted"]
    self.a.mode="cloud";self.a.unlocked=True;self.a.order=lambda *unused:["groq"]
    self.sid="";self.calls=[];self.crash=0;self.sources=[REF];self.progress=[]
    self.a.stream=lambda i,item:self.progress.append(item)
    self.a.s.answer=self.answer
    self.get=patch.object(w.lookup,"cascade1222",side_effect=lambda *a,**kw:([dict(r) for r in self.sources],[])).start()
    tier=w.lookup._tier
    patch.object(w.lookup,"_tier",lambda url,kind,title:"tier_2_web" if url.startswith("https://example.org/") else tier(url,kind,title)).start()
    self.addCleanup(patch.stopall)
 def answer(self,line,kind,progress,cancelled,accept):
    self.assertTrue(line.startswith(w._DOCUMENT))
    data=json.loads(line[len(w._DOCUMENT):]);pos=data["номер"]
    self.calls.append(pos)
    if pos==self.crash:raise TimeoutError()
    v=PARTS[pos-1]+(" [1]" if data.get("матеріали") or data.get("материалы") else "")
    if accept(v):return "groq",v
 def send(self,q,online=True,**extra):
    result=self.a.dispatch118(dict(i=1,op="chat",sid=self.sid,online=online,text=q,**extra))
    self.assertIn("session",result,result.get("error"))
    self.sid=result["session"]["id"]
    return result["session"]["messages"][-1]
 def completed(self,m):
    self.assertEqual(m["document"],dict(done=3,planned=3),m["text"])
    self.assertEqual(m["toolStatus"]["export"],"saved")
    self.assertTrue(m["explanation"])
    self.assertEqual(m["remaining"],0)
    self.assertEqual(m["documentLanguage"],"uk")
    self.assertEqual(m["file"]["suggested"],"wind.md")
    f=m["file"]
    text=d.resolve_file(self.home,f["name"],f["sha256"]).read_text("utf8")
    self.assertEqual(text.count("\n## "),3)
    self.assertIn("Висновки",text)
    self.assertIn("генератору",text)
    self.assertNotIn("[1]",text);self.assertNotIn("https:",text)
    self.assertNotIn("джерелами",text);self.assertNotIn("чернетк",text.casefold())
    self.assertEqual(m["manifest_id"],m["sourceManifest"]["id"])
    self.assertEqual(m["doc_id"],m["draft"])
 def test_final_punctuation(self):
    self.assertEqual(ed.reader_body("Результат. [1]. Наступне речення..."),"Результат. Наступне речення...")
 def test_trailing_sources(self):
    for suffix in ("Использованные материалы: [1], [2], [3].","Використані джерела: [1], [2].","Sources: [1]."):
        body=ed.clean_body("Текст. [1], [2]\nВисновок. "+suffix)
        self.assertEqual(ed.reader_body(body),"Текст.\nВисновок.")
        self.assertNotIn("[3]",body)
 def test_quotas(self):
    def limited(*args,**kwargs):
        self.a.s.document_codes.update(("429","404"))
    self.a.s.answer=limited
    m=self.send(COMMAND)
    self.assertIn("HTTP 429",m["text"])
    self.assertEqual(m["document"]["done"],0)
    self.assertNotIn("file",m)
    self.assertTrue(m["resumable"])
 def test_repair_in_same_turn(self):
    positions=[]
    def damaged(line,*args,accept,**kw):
        n=json.loads(line[len(w._DOCUMENT):])["номер"]
        positions.append(n)
        if positions==[1,2]:
            self.assertFalse(accept("Файл готов."))
            return None
        return self.answer(line,*args,accept=accept,**kw)
    self.a.s.answer=damaged
    self.completed(self.send(COMMAND))
    self.assertEqual(positions,[1,2,2,3])
    self.assertEqual(self.get.call_count,1)
 def test_single(self):
    m=self.send(COMMAND)
    self.completed(m)
    self.assertEqual(self.calls,[1,2,3])
    self.assertEqual(self.get.call_count,1)
    self.assertEqual(len(self.a.settings["sessions"][0]["messages"]),2)
    self.assertIs(m["sourceManifest"]["cache_hit"],False)
    self.assertEqual(m["sourceManifest"]["cache_hits"],0)
    self.assertEqual(len(m["sources"]),1)
    self.assertEqual(len(m["sourceManifest"]["sections"]),3)
    self.assertEqual(m["sources"][0]["url"],REF["url"])
    self.assertNotEqual(self.send(COMMAND)["manifest_id"],m["manifest_id"])
    self.assertEqual(self.get.call_count,2)
 def test_interruption(self):
    self.crash=2
    m=self.send(COMMAND)
    self.assertEqual(m["document"],dict(done=1,planned=3))
    self.assertEqual(m["toolStatus"]["export"],"partial")
    self.assertTrue(m["resumable"])
    self.crash=0
    before=m["sourceManifest"]
    n=self.send("Наступний розділ",doc_id=m["draft"],manifest_id=before["id"])
    self.completed(n)
    self.assertEqual(n["doc_id"],m["doc_id"])
    self.assertEqual(n["manifest_id"],m["manifest_id"])
    self.assertIs(n["sourceManifest"]["cache_hit"],True)
    self.assertEqual(n["sourceManifest"]["cache_hits"],1)
    self.assertEqual(n["sourceManifest"]["checkedAt"],before["checkedAt"])
    self.assertEqual(self.get.call_count,1);self.assertEqual(self.calls,[1,2,2,3])
    self.assertNotIn("file",self.send("Наступний розділ"));self.assertEqual(len(self.calls),4)
 def test_draft_offer(self):
    # Missing consent still requires an explicit draft action. An authorized
    # but exhausted search is now covered by test_pipeline1222.
    self.sources=[]
    m=self.send(COMMAND,online=False)
    self.assertTrue(m["draftOffer"])
    self.assertTrue(m["noSpeech"])
    self.assertFalse(self.calls)
    n=self.send("Створити чернетку без джерел",online=False,manifest_id=m["sourceManifest"]["id"])
    self.completed(n)
    self.assertEqual(n["verification"],"unverified")
    self.assertTrue(n["no_external_sources"])
    self.assertEqual(n["manifest_id"],m["sourceManifest"]["id"])
    self.get.assert_not_called();self.assertFalse(n["sources"])
 def test_stale(self):
    self.crash=2
    a=self.send(COMMAND)
    b=self.send("Наступний розділ",doc_id=a["draft"],manifest_id="0"*16)
    self.assertNotIn("file",b);self.assertEqual(self.calls,[1,2])
    self.sid=""
    self.assertNotIn("file",self.send("Наступний розділ",doc_id=a["draft"],manifest_id=a["manifest_id"]))
 def test_retry_export(self):
    with patch.object(d,"export_draft",side_effect=PermissionError()):
        m=self.send(COMMAND)
    self.assertNotIn("file",m)
    self.assertTrue(m["resumable"])
    self.assertEqual(m["toolStatus"]["export"],"unavailable")
    self.assertNotIn("Файл готов",m["text"])
    n=self.send("Повторити експорт",doc_id=m["draft"],manifest_id=m["manifest_id"])
    self.completed(n)
    self.assertEqual(self.calls,[1,2,3])
 def test_offline(self):
    self.crash=2
    m=self.send(COMMAND.replace("з джерелами","без джерел"))
    self.assertEqual(m["document"]["done"],1)
    self.crash=0
    n=self.send("Створити чернетку без джерел")
    self.completed(n)
    self.assertEqual(self.get.call_count,0)
 def test_mismatch_mode(self):
    self.crash=2
    m=self.send(COMMAND)
    self.a.mode="local"
    self.assertNotIn("file",self.send("Наступний розділ"))
    self.assertEqual(self.calls,[1,2])
if __name__=="__main__":
 unittest.main(argv=[sys.argv[0]],verbosity=2)
