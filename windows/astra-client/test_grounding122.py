"""RC12 evidence is created before the model call; no provider credentials required."""
import json,re,sys,threading,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
C=Path(__file__).resolve().parent
S=C/'out/win122/release' if "--stage" in sys.argv else C
sys.path[:0]=[str(S),str(C/"shared"),str(C.parent)]
import works117 as w
import editorial120 as e
assert Path(w.__file__).parent==S
REF=dict(verified=True,source_kind="page",title="Цветение",url="https://example.org/flower",
         excerpt="Время цветения растения меняется в зависимости от влажности воздуха и температуры почвы.")
TEXT="## Резюме\nВремя цветения зависит от влажности и температуры почвы [1].\n\n## Моя оценка\nЭтот вывод стоит учитывать, когда планируешь наблюдения за растениями."
class Tests(unittest.TestCase):
 def setUp(self):
    # Synthetic example.org documents, classified only inside the isolated test.
    classify=w.lookup._tier
    fixture=patch.object(w.lookup,"_tier",lambda url,kind,title:"tier_2_web" if url.startswith("https://example.org/") else classify(url,kind,title))
    fixture.start();self.addCleanup(fixture.stop)
    home=tempfile.TemporaryDirectory()
    self.addCleanup(home.cleanup)
    self.order=[]
    def invoke(line,*a,accept,**kw):
        self.payload=json.loads(line[len(w._DOCUMENT):])
        self.order.append("model")
        return ("groq",TEXT) if accept(TEXT) else None
    self.c=SimpleNamespace(home=Path(home.name),s=SimpleNamespace(answer=invoke),order=lambda:["groq"],cancel=threading.Event(),stream=None)
 def test_fetch_before_model(self):
    def lookup(*args):
        self.order.append("fetch")
        return [REF]
    with patch.object(w,"_materials",lookup):
        a,b=w.produce(self.c,dict(i=1,text="Создай файл flowers.md на тему «Время цветения растений» с источниками. Кратко, до 150 слов.",online=True),[],"cloud")
    self.assertEqual(self.order,["fetch","model"])
    self.assertNotIn(REF["url"],str(self.payload))
    self.assertEqual(self.payload["материалы"][0]["id"],"S1")
    self.assertIn(REF["excerpt"],str(self.payload))
    self.assertFalse(self.payload["no_sources"])
    m=b["sourceManifest"]
    self.assertEqual(m["version"],3)
    self.assertFalse(m["no_sources"])
    self.assertEqual(m["entries"][0]["url"],REF["url"])
    self.assertTrue(m["entries"][0]["fetched_at"])
    self.assertEqual(m["sections"],[dict(section="Резюме",source="S1",tier="tier_2_web")])
    self.assertEqual(b["toolStatus"]["export"],"saved")
    f=b["file"]
    raw=w.docs.resolve_file(self.c.home,f["name"],f["sha256"]).read_text("utf-8-sig")
    self.assertIn("влажности",raw)
    self.assertNotRegex(raw,r"Проверено|https?://|Источники|\[1\]|ИИ может|Файл готов")
    self.assertIn("ИИ может ошибаться",a)
 def test_no_evidence(self):
    with patch.object(w,"_materials",return_value=[]):
        _,m=w.produce(self.c,dict(i=1,text="Создай файл flowers.md на тему цветения с источниками",online=True),[],"cloud")
    self.assertEqual(self.order,[])
    self.assertTrue(m["sourceManifest"]["no_sources"])
    self.assertNotIn("file",m)
 def test_contract(self):
    for text in [TEXT.replace("[1]","[3]"),TEXT.replace("[1]",""),TEXT+"\n\nThe report contains detailed information regarding plants.",TEXT+"\nНовая тема и",TEXT+"\n|A|B|\n|---|---|\n|a|b|c|"]:
        self.assertTrue(e.integrity(text,[REF],"ru"))
    self.assertFalse(e.integrity(TEXT+"\n|A|B|\n|---|---|\n|a|b|",[REF],"ru"))
    self.assertTrue(e.integrity(TEXT,[REF],"ru",dict(task="риски и ограничения")))
 def test_no_citation_invention(self):
    self.assertEqual(e.bindings("Факт [5].\n## Вводная\nДалее.",[dict(id="S1",tier="tier_1_official")]),[])
    self.assertEqual(e.clean_body("Тезис [S1][2]."),"Тезис [1][2].")
if __name__=="__main__":unittest.main(argv=[sys.argv[0]],verbosity=2)
