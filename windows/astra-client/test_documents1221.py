"""RC12 writing and routing. Models are synthetic, public network exercised only with --live."""
import hashlib, json, sys, tempfile, time, types, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
OUT=ROOT/"out/win1223"
STAGED="--stage" in sys.argv
LIVE="--live" in sys.argv
SRC=OUT/"release" if STAGED else ROOT
sys.path[:0]=[str(SRC),str(ROOT),str(ROOT/"shared"),str(OUT/"release"),str(ROOT.parent)]
import documents117 as docs, research113 as lookup, works117 as works, images117 as images
implementation=(SRC/"client.py").read_text("utf8")
preview="self.s=works117.ClientStore(" not in implementation
assert not preview,"Missing live document integration"
client=types.ModuleType("test_docs_client")
client.__file__=str(SRC/"client.py")
exec(compile(implementation,client.__file__,"exec"),client.__dict__)
for module in (docs,lookup,works,images):
    assert Path(module.__file__).resolve().parent==SRC
TITLE="Runtime Governance"
GOVERNANCE=("Рассмотри Runtime Governance для небольшой модели. Объясни по четырём пунктам, без общих фраз.\n"
            "1. Что проверять до вызова инструмента?\n2. Сравни token budget и лимит времени.\n"
            "3. Что записывать в аудит без паролей?\n4. Когда требуется ручное подтверждение?")
MULTI=("Выполни три задания и собери всё в один аккуратный документ для скачивания (Markdown или TXT): "
       "1. Напиши короткий текст про город. 2. Составь список дел. 3. Сравни два маршрута.")
NEGATION="Не делай подборку выдержек, не ищи ссылки, не создавай файл. Напиши статью по четырём пунктам в чате."
ARTICLE=("## Первая часть\nУтром город просыпается под тихий звон трамвая. "
         "Река течёт под старым мостом, а набережная постепенно оживает.\n"
         "## Вторая часть\nСверить карту, узнать расписание и купить билет.\n"
         "## Третья часть\nПуть по берегу короче, дорога через центр лучше подходит для прогулки.")
REF=dict(title="Управление инструментами",excerpt="Тестовый пример. Управление инструментами начинается с разрешений, границ и проверки допустимых действий для каждого отдельного запроса.",url="https://example.org/study",verified=True,source_kind="page")
WRITTEN=("## Модель и управление инструментами\nСначала агент сверяет действие с правами текущего пользователя. "
         "Например, просмотр каталога допустим, а изменение документа может потребовать отдельного решения. "
         "После вызова выполняется проверка результата и записывается только статус. Такой порядок отделяет намерение от реально выполненной операции.")
CASE_LOG=[]
class Routing(unittest.TestCase):
    def setUp(self):
        # Synthetic example.org documents, classified only inside the isolated test.
        classify=lookup._tier
        fixture=patch.object(lookup,"_tier",lambda url,kind,title:"tier_2_web" if url.startswith("https://example.org/") else classify(url,kind,title))
        fixture.start();self.addCleanup(fixture.stop)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.c=client.Client(self.home)
        self.addCleanup(self.c.asr.close)
        self.addCleanup(self.c.local.close)
        self.c.mode="cloud";self.c.unlocked=True
        self.c.order=lambda *unused:["groq"]
        self.arr=[]
        self.sid=""
        self.answer=WRITTEN
        def cloud(line,kind,progress,cancelled,accept):
            self.arr.append(("cloud",line))
            body=self.answer
            if body and '"номер":' in line and self.answer==WRITTEN:
                data=json.loads(line[len(works._DOCUMENT):])
                pos=data["номер"]
                if self._testMethodName in {"test_continue","test_chapter_context_and_notes","test_continuation_does_not_inherit_topic_on_new_chat"} and pos>1:return
                if pos>1:body=body.replace("Сначала агент",f"На этапе {pos} агент").replace("Модель и управление",f"Этап {pos} и управление")
                if pos==data["всего"]:body+="\n### Выводы\nКонтроль помогает проверить результат запроса."
            elif body and '"номер":' in line:body+="\n### Выводы\nПроверка результата помогает избежать ошибок."
            if body and "проверка результата" in body and '"материалы":[' in line:body+=" [1]"
            if body and accept(body):return "groq",body
        self.c.s.answer=cloud
        self.q=patch.object(lookup,"cascade1222",return_value=[REF]).start()
        self.q.side_effect=lambda *a,**kw:(lookup.source_records(self.q.return_value),[])
        self.legacy=patch.object(lookup,"materials",side_effect=AssertionError("unexpected legacy search")).start()
        self.a=patch.object(lookup,"_sources",return_value=[]).start()
        self.addCleanup(patch.stopall)
    def ask(self,text,online=True):
        self.arr.clear()
        r=self.c.chat(dict(i=1,text=text,sid=self.sid,online=online))
        self.assertIn("session",r)
        self.sid=r["session"]["id"]
        m=r["session"]["messages"][-1]
        CASE_LOG.append(dict(test=self._testMethodName,raw=text[:320],model=m["model"],tools=[x[0] for x in self.arr],
            document=m.get("file",{}).get("format"),word_count=m.get("file",{}).get("words"),remaining=m.get("remaining")))
        return m
    def read(self,m):
        f=m["file"]
        self.assertNotIn("path",f)
        p=docs.resolve_file(self.home,f["name"],f["sha256"])
        self.assertEqual(p.stat().st_size,f["size"])
        if f["format"]=="docx":
            with zipfile.ZipFile(p) as z:
                self.assertIsNone(z.testzip())
                return (z.read("word/document.xml")+z.read("word/_rels/document.xml.rels")).decode()
        return p.read_text("utf-8-sig")
    def test_long_request_after_thesis(self):
        d=self.ask("Напиши мини-диссертацию по теме Runtime Governance на 5 глав с источниками.")
        self.assertIn("Groq",d["model"])
        self.assertEqual(d["remaining"],0)
        self.assertEqual(d["document"],dict(done=5,planned=5))
        self.assertNotIn(REF["url"],self.read(d))
        self.assertEqual(d["sourceManifest"]["entries"][0]["url"],REF["url"])
        self.assertIn("проверка результата",self.read(d))
        self.assertNotIn(REF["excerpt"],d["text"])
        self.assertTrue(d["private"])
        self.assertTrue(self.arr[0][1].startswith(works._DOCUMENT))
        self.assertIn(REF["excerpt"],self.arr[0][1])
        self.assertNotIn(REF["url"],self.arr[0][1])
        self.q.reset_mock()
        for text in [NEGATION,GOVERNANCE]:
            m=self.ask(text)
            self.assertIn("Groq",m["model"])
            self.assertNotIn("file",m);self.assertNotIn("draft",m)
            self.assertTrue(self.arr[0][1].startswith(works._LONG))
            self.assertNotIn(d["file"]["name"],self.arr[0][1])
            self.q.assert_not_called();self.a.assert_not_called()
        self.sid=""
        self.assertIn("Groq",self.ask(GOVERNANCE)["model"])
    def test_multi(self):
        self.answer=ARTICLE
        m=self.ask(MULTI)
        self.assertEqual(m["file"]["format"],"md")
        self.assertEqual(m["file"]["sources"],0)
        self.assertGreater(m["file"]["words"],20)
        body=self.read(m)
        self.assertIn("## Третья часть",body)
        self.assertIn(MULTI,self.arr[0][1])
        self.assertNotIn("draft",m);self.q.assert_not_called()
    def test_ua_and_negative(self):
        for text in ("Не створюй файл і не шукай посилання. Напиши статтю про науку.",
                     "Напиши отчёт о системах, но без файла и без ссылок.",
                     "Не ищи фото и не делай подборку выдержек. Объясни словами.",
                     "Відповідай у чаті. Не додавай посилання. Поясни звіт.",
                     "Не ищи ссылки. В чём разница между Markdown и TXT?"):
            m=self.ask(text)
            self.assertIn("Groq",m["model"])
            self.assertNotIn("draft",m);self.assertNotIn("file",m)
            self.a.assert_not_called();self.q.assert_not_called()
    def test_local_and_export(self):
        self.c.mode="local"
        self.c.local.name="Synthetic-local"
        def local(prompt,cancel,**kwargs):
            self.arr.append(("local",prompt))
            pos=len(self.arr)
            return WRITTEN.replace("Сначала агент",f"На этапе {pos} агент") + ("\n### Выводы\nНужна проверка результата." if pos==3 else "")
        self.c.local.reply=local
        m=self.ask("Напиши статью о технологиях без поиска в формате TXT",False)
        self.assertEqual(m["file"]["format"],"txt")
        self.assertIn("локально",m["model"])
        self.assertIn("операции",self.read(m))
        self.assertEqual([x[0] for x in self.arr],["local"]*3)
        self.q.assert_not_called()
    def test_export_answer(self):
        self.ask(GOVERNANCE)
        m=self.ask("Сохрани последний ответ в Markdown",False)
        self.assertIn("операции", self.read(m))
        self.assertEqual(self.arr,[])
    def test_continue(self):
        m=self.ask("Напиши диссертацию про управление на 2 главы без поиска.")
        self.assertEqual(m["remaining"],1)
        self.answer=ARTICLE
        n=self.ask("Продолжи следующую главу")
        self.assertEqual(n["draft"],m["draft"])
        self.assertEqual(n["remaining"],0)
        body=self.read(n)
        self.assertIn("операции",body)
        self.assertIn("город",body)
        self.q.assert_not_called()
    def test_failed_or_copied(self):
        for bad in ("Вот ваш файл. Скоро будет готов.",REF["excerpt"]+" "+REF["excerpt"],WRITTEN+" https://example.org/fake"):
            self.answer=bad
            m=self.ask("Сделай диссертацию про управление с источниками")
            self.assertNotIn("file",m)
            self.assertEqual(m.get("document",{}).get("done"),0)
        self.q.return_value=[]
        m=self.ask("Напиши документ о Праге с источниками")
        self.assertNotIn("file",m)
        self.assertNotIn("draft",m)
        # Recoverable runs have encrypted checkpoints even before chapter one.
        for item in (self.home/"Documents117").glob("*"):
            self.assertEqual(item.suffix,".dpapi")
            self.assertEqual(docs._load(self.home,item.stem)["parts"],[])
    def test_permission(self):
        m=self.ask("Сделай доклад о Праге с источниками",False)
        self.assertIn("разреши интернет",m["text"].lower())
        self.assertNotIn("file",m);self.q.assert_not_called()
    def test_default_search_and_offer(self):
        self.q.return_value=[]
        m=self.ask("Напиши статью о робототехнике в формате TXT")
        self.assertFalse(m.get("draftOffer"));self.assertTrue(self.arr)
        self.assertEqual(m["sourceManifest"]["mode"],"search_unavailable_llm_fallback")
        self.assertFalse(m["sourceManifest"]["search_used"])
        self.assertTrue(m["no_external_sources"])
        self.assertIn("робототехнике",self.arr[0][1])
        self.assertIn("без внешней проверки",m["text"])
        self.assertIn("операции",self.read(m))
        self.q.assert_called_once(); self.q.reset_mock()
        self.sid=""
        m=self.ask("Напиши статью о робототехнике в формате TXT",False)
        self.assertTrue(m["draftOffer"]); self.assertNotIn("file",m); self.assertFalse(self.arr)
        m=self.ask("Да, сделай черновик без источников",False)
        self.assertNotIn("без подтверждения источниками",self.read(m))
        self.assertIn("робототехнике",self.arr[0][1])
        self.assertIn("без подтверждения источниками",m["text"])
        self.q.assert_not_called()
        self.assertNotIn("file",self.ask("Да, сделай черновик без источников"))
    def test_chapter_context_and_notes(self):
        m=self.ask("Напиши доклад об управлении инструментами на 2 главы")
        self.assertTrue(m["sources"][0]["note"])
        self.assertNotIn(m["sources"][0]["note"],self.read(m))
        self.answer=WRITTEN.replace("Модель и управление","Продолжение и управление").replace("после вызова","затем")
        n=self.ask("Следующая глава")
        self.assertEqual(n["draft"],m["draft"])
        self.assertIn("выполняется проверка результата",self.arr[0][1])
        self.assertIn(REF["title"],self.arr[0][1])
        self.assertNotIn(n["sources"][0]["note"],self.read(n))
    def test_fake_doi(self):
        self.answer=WRITTEN+" doi:10.1234/does-not-exist"
        self.assertNotIn("file",self.ask("Сделай доклад про управление с источниками."))
    def test_description_not_output(self):
        for text in ("Напиши про структуру документа", "Напиши четыре пункта о том, как работать с документами",
                     "Подготовь код для создания файла DOCX", "Напиши, как составить документ",
                     "Что делать, если файл не скачивается?", "Как написать реферат?"):
            self.assertIsNone(docs.parse_request(text),text)
    def test_document_search_optout(self):
        m=self.ask("Напиши статью о технологиях, не добавляй ссылки")
        self.assertEqual(m["file"]["sources"],0)
        self.assertIn("операции",self.read(m))
        self.q.assert_not_called()
    def test_continuation_does_not_inherit_topic_on_new_chat(self):
        item=self.ask("Сделай отчёт о практике на 3 главы")
        self.assertEqual(item["remaining"],2)
        self.sid=""
        m=self.ask("Продолжи следующую главу")
        self.assertNotIn("file",m);self.assertNotIn("draft",m)
    def test_markdown_links(self):
        m=self.ask("Напиши доклад про управление с источниками в Markdown")
        self.assertNotIn(REF["url"],self.read(m))
        self.assertEqual(m["sources"][0]["url"],REF["url"])
        meta=docs.save_document(self.home,"Тест","![external](file:///tmp/x.txt)\n<script>x</script>",fmt="md")
        data=docs.resolve_file(self.home,meta["name"],meta["sha256"]).read_text("utf8")
        self.assertNotIn("![",data);self.assertNotIn("<script>",data)
    def test_credential(self):
        spies=[]
        self.c.s.metric=lambda **kw:spies.append(kw)
        for text in ("мой пароль 18768","API_KEY=notreal","C:\\Demo\\not-a-file","admin@example.org","пін-код: 3456"):
            r=self.c.chat(dict(i=42,text=text,online=True))
            self.assertTrue(r.get("privacyRule"))
            self.assertNotIn(text,str(spies))
        self.assertEqual(len(spies),5)
        self.assertFalse(self.arr)
        self.assertIn("Groq",self.ask("Runtime Governance. Объясни термин API key и безопасное хранение паролей.")["model"])
    def test_real_transport_boundary(self):
        with patch.object(works.api.Store,"invoke",return_value=(WRITTEN,"")) as call:
            self.c.s.invoke("groq","unused",works._DOCUMENT+"test",timeout=6)
            self.assertEqual(call.call_args.kwargs["instruction"],works._FILE_RULES)
            self.assertEqual(call.call_args.args[2],"test")
            self.c.s.invoke("groq","unused","обычный вопрос")
            self.assertNotIn("instruction",call.call_args.kwargs)

class Live(unittest.TestCase):
    def test_public_sources(self):
        import threading
        refs=lookup.materials("Квантовая запутанность",threading.Event(),online=True,limit=3)
        self.assertTrue(refs)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            data=docs.save_document(p,"Аудит ссылок","Файл для проверки сохранения ссылок на найденные источники.",lookup.citations(refs))
            with zipfile.ZipFile(docs.resolve_file(p,data["name"],data["sha256"])) as z:
                self.assertEqual(z.read("word/_rels/document.xml.rels").count(b"TargetMode="),data["sources"])
            self.assertGreater(data["sources"],0)
            CASE_LOG.append(dict(test="network-docx",sources=data["sources"],domains=[lookup.urlsplit(r["url"]).hostname for r in refs]))

if __name__=="__main__":
    start=time.monotonic()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Routing)
    if LIVE:suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Live))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    OUT.mkdir(exist_ok=True,parents=True)
    name="documents1221"+("-stage" if STAGED else "")+("-live" if LIVE else "")+".json"
    record=dict(total=result.testsRun,success=result.wasSuccessful(),preview=preview,stage=STAGED,live=LIVE,
                seconds=round(time.monotonic()-start,3),cases=CASE_LOG,synthetic_models=True,files={
                    module.__name__:hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest() for module in (docs,lookup,works,images)})
    (OUT/name).write_text(json.dumps(record,ensure_ascii=False,indent=2),"utf8")
    raise SystemExit(0 if result.wasSuccessful() else 1)
