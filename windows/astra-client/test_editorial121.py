"""Offline checks for request isolation, document routing, fallback and anti-fabrication."""
import json,sys,tempfile,threading,unittest
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
SRC=ROOT/"out/win121/release" if "--stage" in sys.argv else ROOT
sys.path[:0]=[str(SRC),str(ROOT/"shared"),str(ROOT/"out/win120/release"),str(ROOT.parent)]
import works117 as w
import editorial120 as e
import documents117 as d
assert Path(w.__file__).resolve().parent==SRC
ASK=('Сделай текстовый файл sources_check_2026.txt и выдай его на скачивание.\nВнутри:\n'
     '1) Краткая справка (до 250 слов): что такое MCP и чем он отличается от обычного вызова функций.\n'
     '2) Блок "Источники": только те ссылки, которые реально открыл/проверил в этом прогоне.\n'
     '3) Если ссылка не проверена или экспорт файла не сработал — не выдумывай URL.')
ARTICLE=("## Суть\nModel Context Protocol (MCP) задаёт правила взаимодействия клиента с сервером. "
         "Простой вызов функции работает с известной программе сигнатурой. [1]")
REF=dict(title="MCP · Specification",url="https://example.org/spec",verified=True,source_kind="page",
         excerpt="Model Context Protocol (MCP) is a protocol for applications.")
class Editorial(unittest.TestCase):
    def setUp(self):
        # Synthetic example.org documents, classified only inside the isolated test.
        classify=w.lookup._tier
        fixture=patch.object(w.lookup,"_tier",lambda url,kind,title:"tier_2_web" if url.startswith("https://example.org/") else classify(url,kind,title))
        fixture.start();self.addCleanup(fixture.stop)
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.calls=[];self.answers=[ARTICLE];self.metrics=[]
        def answer(line,kind,progress,cancelled,accept):
            self.calls.append(json.loads(line.removeprefix(w._DOCUMENT)))
            if not self.answers:return
            ans=self.answers.pop(0)
            if accept(ans):return "groq",ans
        self.client=SimpleNamespace(home=Path(temp.name),cancel=threading.Event(),s=SimpleNamespace(answer=answer,metric=lambda **v:self.metrics.append(v)),order=lambda:["groq"],stream=None)
        mo=patch.object(w,"_materials",return_value=[REF])
        self.fetch=mo.start()
        self.addCleanup(mo.stop)
    def ask(self,text=ASK,online=True,turns=()):
        return w.produce(self.client,dict(text=text,online=online,i=8),turns,"cloud")
    def test_title_and_artifact(self):
        self.assertEqual(d.parse_request(ASK)["topic"],"MCP")
        line,m=self.ask()
        self.assertEqual(m["toolStatus"],dict(search="verified",export="saved"))
        self.assertEqual(m["file"]["suggested"],"sources_check_2026.txt")
        self.assertIn("Model Context Protocol",self.fetch.call_args.args[0])
        self.assertIn("функции",line)
        self.assertEqual(self.calls[0]["инструменты"]["search"],"verified")
        f=m["file"]
        self.assertNotIn("Проверено",d.resolve_file(self.client.home,f["name"],f["sha256"]).read_text("utf-8-sig"))
        self.assertEqual(m["sourceManifest"]["entries"][0]["status"],"verified")
    def test_freshness(self):
        self.answers*=2
        self.fetch.return_value=[REF,dict(REF,url=REF["url"]+"#tools")]
        r=[self.ask()[1] for _ in range(2)]
        self.assertEqual(self.fetch.call_count,2)
        self.assertNotEqual(r[0]["sourceManifest"]["id"],r[1]["sourceManifest"]["id"])
        for m in r:
            self.assertEqual(len(m["sources"]),1)
            self.assertEqual(m["sourceManifest"]["cache_hit"],1)
            self.assertEqual(m["sourceManifest"]["cache_miss"],1)
        self.assertNotIn("example.org",json.dumps(self.metrics))
        self.fetch.side_effect=TimeoutError()
        line,m=self.ask()
        self.assertTrue(m["draftOffer"])
        self.assertNotIn("file",m)
        self.assertEqual(m["toolStatus"]["search"],"unavailable")
        self.assertNotIn("example.org",line)
    def test_authority(self):
        for text,online in ((ASK,False),(ASK+"\nМой пароль: abc123456",True)):
            line,m=self.ask(text,online)
            self.assertNotIn("file",m)
        self.assertFalse(self.calls)
        self.fetch.assert_not_called()
    def test_export_fails(self):
        with patch.object(d,"save_document",side_effect=PermissionError()):
            line,m=self.ask()
        self.assertIn("Экспорт недоступен",line)
        self.assertIn("Model Context Protocol",line)
        self.assertNotIn("file",m)
        self.assertNotIn("Файл готов",line)
        self.assertEqual(m["toolStatus"]["export"],"unavailable")
    def test_reexport(self):
        line,m=self.ask("Сохрани ответ в TXT",False,[dict(role="assistant",sources=[REF],text=ARTICLE)])
        self.assertEqual(m["sources"][0]["status"],"unverified")
        self.assertFalse(m["sourceManifest"]["checkedAt"])
        self.assertFalse(self.fetch.called)
    def test_multitask(self):
        t=("Выполни три задания и собери всё в один аккуратный документ для скачивания (Markdown или TXT):\n"
           "1. Напиши рассказ про космос. 2. Придумай идеи для видео. 3. Объясни, чем локальная модель отличается от облачной.\n"
           "Сохрани результат в файл и дай ссылку/кнопку на скачивание.")
        self.assertEqual(d.parse_request(t)["action"],"create")
        self.answers=["## Рассказ\n"+"В открытом космосе сияла далёкая планета. "*5+"\n## Идеи для видео\nПутешествие к звёздам и взгляд с орбиты.\n## Локальная модель\nОна работает на этом компьютере."]
        line,m=self.ask(t,turns=[dict(role="assistant",text="предыдущий ответ")])
        self.assertIn("В открытом космосе",line)
        self.assertNotIn("предыдущий ответ",line)
        self.assertIn("file",m)
        self.fetch.assert_not_called()
    def test_no_template(self):
        self.assertEqual(e.invalid(ARTICLE,"Подготовь записку об истории Праги"),"off_topic")
        self.assertTrue(e.missing("## Свет",{"task":"Обязателен раздел «Энергия»"}))
        self.assertTrue(e.missing("Описание MCP без сравнения",{"criteria":e.criteria(ASK)}))
    def test_ambiguity(self):
        line,m=self.ask("Сделай документ о MCP")
        self.assertIn("Уточни",line)
        self.assertFalse(self.calls)
    def test_bad_reply(self):
        for bad in ["MCP (Message‑Calling Protocol)","Проверил URL","Сохранил файл","https://example.org/api","DOI:10.9999/test","Я создал файл"]:
            self.assertTrue(e.invalid(ARTICLE+" "+bad,ASK),bad)
    def test_correction(self):
        self.answers.insert(0,"MCP означает Message-Calling Protocol, метод вызова функции для соединения приложений в локальной сети.")
        line,m=self.ask()
        self.assertEqual(len(self.calls),2)
        self.assertNotIn("Message-Calling",line)
        self.assertIn("file",m)
    def test_no_duplicate(self):
        self.answers=[ARTICLE+"\n## Источники и проверка\n[unverified] чужой список"]
        line,m=self.ask()
        self.assertEqual(line.count("## Источники"),0)
        self.assertEqual(len(m["sourceManifest"]["entries"]),1)
        self.assertNotIn("unverified",line)
        self.assertEqual(m["sources"][0]["status"],"verified")
    def test_chat(self):
        self.answers=[ARTICLE.replace(" [1]","")]
        line,m=self.ask("Ответь кратко в чате, без поиска. Что такое MCP и чем он отличается от вызова функций?",False)
        self.assertNotIn("file",m)
        self.assertEqual(m["toolStatus"],dict(search="disabled",export="unused"))
        self.assertIn("Model Context Protocol",line)
        self.fetch.assert_not_called()
if __name__=="__main__":unittest.main(argv=[sys.argv[0]],verbosity=2)
