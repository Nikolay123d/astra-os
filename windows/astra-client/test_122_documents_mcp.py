"""Document path regression. Model samples are synthetic. --live tests only public HTTP sources."""
import json
import re
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"out/win1222"
SRC=OUT/"release" if "--stage" in sys.argv else ROOT
sys.path[:0]=[str(SRC),str(ROOT/"shared"),str(OUT/"release"),str(ROOT.parent)]
import works117 as w
import documents117 as docs
assert Path(w.__file__).resolve().parent==SRC

LONG=("Подготовь аналитический отчёт в файл ai_agents_2026_report.md (или .txt). "
      "Тема: «Состояние ИИ-агентов и протокола MCP (Model Context Protocol) в 2026 году». "
      "1. Найди в интернете источники. 2. Напиши 700–900 слов. 3. Сравнение: Markdown-таблица локально, BYOK, облако. "
      "4. Безопасность: 4 главных риска и меры защиты. 5. Вывод и блок «Источники».")
SHORT=("Создай файл report_mcp_2026.md и дай его на скачивание. До 500 слов по теме «MCP и ИИ-агенты в 2026 году». "
       "1) Отличия агента. 2) Таблица: локальные / BYOK / облако. 3) 4 риска и меры защиты. "
       "4) Когда брать локальный контур. Добавь блок «Источники» (реальные ссылки).")
if "--requests" in sys.argv:
    example=json.loads((OUT/"requests119.json").read_text("utf-8-sig"))
    LONG,SHORT=example["long"],example["short"]

def synthetic(size):
    head=("## Введение\nТестовая модель сравнивает варианты работы агента с MCP. [1]\n"
          "1. Отличие A.\n2. Отличие B.\n3. Отличие C.\n"
          "## Сравнение\n|Режим|Задержка|Приватность|Стоимость|Стабильность|\n"
          "|---|---|---|---|---|\n|Локальный|а|б|в|г|\n|BYOK|д|е|ж|з|\n|Облако|и|к|л|м|\n"
          "## Безопасность\n1. Риск A. Защита.\n2. Риск B. Защита.\n3. Риск C. Защита.\n4. Риск D. Защита.\n"
          "## Вывод\n")
    return head+" ".join(["проверка"]*(size-docs._words(head)))+"."

class Documents(unittest.TestCase):
    def setUp(self):
        # Synthetic example.org documents, classified only inside the isolated test.
        classify=w.lookup._tier
        fixture=patch.object(w.lookup,"_tier",lambda url,kind,title:"tier_2_web" if url.startswith("https://example.org/") else classify(url,kind,title))
        fixture.start();self.addCleanup(fixture.stop)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data=[];self.phases=[]
        self.responses=[]
        def generate(line,kind,progress,cancelled,accept):
            self.assertTrue(line.startswith(w._DOCUMENT+'{"target_words":'))
            self.data.append(json.loads(line.removeprefix(w._DOCUMENT)))
            if not self.responses:return None
            body=self.responses.pop(0)
            return ("groq",body) if accept(body) else None
        self.c=SimpleNamespace(home=Path(tmp.name),stream=lambda i,d:self.phases.append(d),order=lambda:["groq"],
                               cancel=threading.Event(),s=SimpleNamespace(answer=generate))
        stub=patch.object(w.lookup,"cascade1222",return_value=([dict(title="Тестовый обзор MCP",
                   url="https://example.org/ref",excerpt="Тестовый источник по MCP и архитектуре для проверки тестового клиента.",
                   verified=True,source_kind="page")],[]))
        self.refs=stub.start()
        self.addCleanup(stub.stop)

    def ask(self,text,online=True,mode="cloud"):
        return w.produce(self.c,dict(i=1,text=text,online=online),[],mode)

    def verify_file(self,meta):
        f=meta["file"]
        path=docs.resolve_file(self.c.home,f["name"],f["sha256"])
        self.assertNotIn("path",f)
        return path.read_text("utf-8")

    def test_exact_paste(self):
        self.responses=[synthetic(745)]
        answer,m=self.ask(LONG+LONG)
        self.assertEqual(self.data[0]["задание"],LONG.strip())
        self.assertEqual(self.data[0]["target_words"],900)
        self.assertNotIn("draft",m)
        self.assertFalse(m["partialDocument"])
        self.assertEqual(m["file"]["suggested"],"ai_agents_2026_report.md")
        self.assertEqual(m["file"]["words"],744) # Inline source IDs live only in chat.
        self.assertRegex(self.verify_file(m),r"(?m)^\|Режим\|[^\n]+\n\|---\|[^\n]+\n\|Локальный\|[^\n]+\n\|BYOK\|[^\n]+\n\|Облако\|")
        self.assertEqual([x.get("document119") for x in self.phases],["sources","outline","model","review","save"])
        self.assertIn("Сравнение",self.data[0]["план"])
        self.assertTrue(answer.endswith("ИИ может ошибаться. Перед использованием проверьте документ и сверьте важные сведения с источниками."))
        self.assertIn("ИИ может ошибаться.",m["speech"])
        body=self.verify_file(m)
        for sample in (body,answer):
            for expected in ["## Вывод","|---|"]:
                self.assertIn(expected,sample)
            self.assertNotIn("https://example.org/ref",sample)
        self.assertEqual(m["sources"][0]["url"],"https://example.org/ref")
        self.assertIn("Материалы к разделу",m["sources"][0]["note"])
        self.assertNotIn("задание",self.refs.call_args.args[0])

    def test_short(self):
        self.responses=[synthetic(290)]
        answer,m=self.ask(SHORT)
        self.assertFalse(m["partialDocument"])
        self.assertNotIn("draft",m)
        self.assertEqual(m["file"]["suggested"],"report_mcp_2026.md")
        self.assertLessEqual(docs._words(self.verify_file(m)),500)
        self.assertEqual(m["file"]["sources"],1)
        self.assertIs(self.refs.call_args.args[-1],self.c.cancel)
        self.assertEqual(self.refs.call_args.kwargs["home"],self.c.home)
        self.assertTrue(m["sourceManifest"]["search_used"])

    def test_one_retry(self):
        self.responses=[synthetic(635),"Дополнение "+"пример "*114+"[1]."]
        _,m=self.ask(LONG)
        self.assertFalse(m["partialDocument"])
        self.assertEqual(m["file"]["words"],749) # Two references removed from the reading copy.
        self.assertEqual(len(self.data),2)
        self.assertLess(self.data[1]["target_words"],200)
        body=self.verify_file(m)
        self.assertLess(body.index("Дополнение"),body.index("## Вывод"))

    def test_quota_partial(self):
        self.responses=[synthetic(420)]
        answer,m=self.ask(LONG)
        self.assertTrue(m["partialDocument"])
        self.assertIn("ИИ может ошибаться.",answer.split("\n")[-1])
        self.assertTrue(m["speech"].endswith(answer.split("\n")[-1]))
        self.assertNotIn("Неполный документ",self.verify_file(m))
        self.assertIn("Неполный документ",answer)
        self.assertEqual(len(self.data),2)

    def test_no_model_or_search(self):
        for text in (LONG,SHORT):
            for args in [(False,"cloud"),(True,"commands")]:
                answer,m=self.ask(text,*args)
                self.assertNotIn("file",m)
        self.assertEqual(self.data,[])
        self.refs.reset_mock()
        self.assertIsNone(self.ask(SHORT+"\nНе создавай файл, ответь в чате."))
        self.responses=[synthetic(290).replace("[1]","")]
        _,m=self.ask(SHORT+"\nНе ищи ссылки. Без интернета.")
        self.refs.assert_not_called()
        self.assertEqual(m["file"]["sources"],0)

    def test_filename(self):
        for bad in ["../bad.md","CON.md","LPT1.txt","x.md.exe","C:/tmp/r.md","x:secret.md"]:
            self.assertEqual(docs.requested_name(bad),"")
        self.assertEqual(docs.requested_name("Збережи у файл облік_змін.md."),"облік_змін.md")

    def test_api_budget(self):
        store=object.__new__(w.ClientStore)
        with patch.object(w.api.Store,"invoke",return_value=("x","")) as send:
            for n,tokens in ((900,6144),(500,4096)):
                store.invoke("groq","unused",w._DOCUMENT+json.dumps({"target_words":n}))
                self.assertEqual(send.call_args.kwargs["max_output_tokens"],tokens)

    def test_solar(self):
        t="Создай файл solar_energy.md и дай его на скачивание. Напиши обзор о солнечной энергии на 180–320 слов с проверенными источниками и выводом."
        self.refs.return_value[0][0].update(title="Солнечная энергия",excerpt="Солнечная энергия и её преобразование для нагрева воды.")
        self.responses=["Солнечная энергия [1]. "+"Проверка "*221+"выводы."]
        _,m=self.ask(t)
        self.assertEqual(self.refs.call_args.args[0],"солнечной энергии")
        self.assertEqual(m["file"]["suggested"],"solar_energy.md")
        self.assertEqual(self.data[0]["задание"],t)
        self.assertEqual(self.data[0]["target_words"],320)
        self.assertFalse(m["partialDocument"])

    def test_size_by_intent(self):
        for text,expected in [
                ("Создай документ про звёзды",145),
                ("Напиши статью про хоккей",320),
                ("Сделай подробный анализ с источниками о росте цен в формате TXT",875),
                ("Підготуй звіт про Київ, порівняй ризики і вартість",875),
                ("Сделай подробный отчёт кратко",85),
                ("Сделай краткий отчёт на 200–260 слов",230),
                ("Напиши статью ровно на 130 слов",130)]:
            spec=docs.parse_request(text)
            self.assertTrue(spec,text)
            self.assertEqual(w._size_plan(text,spec)["aim"],expected,text)

    def test_solar_article_chapters(self):
        # RC12.2 routes explicit articles through the chapter writer. Keep the
        # original brief as well as the single-response overview above.
        t="Создай файл solar_energy.md и дай его на скачивание. Напиши статью о солнечной энергии на 180–320 слов с проверенными источниками и выводом."
        self.refs.return_value[0][0].update(title="Солнечная энергия",excerpt="Солнечная энергия и её преобразование для нагрева воды.")
        self.responses=["## "+h+"\nСолнечная энергия даёт возможность нагревать воду [1]. "+(h+" ")*32+
                        "Результат."+("\n### Выводы\nВыбор системы зависит от потребностей здания." if i==2 else "")
                        for i,h in enumerate(["Энергия Солнца","Обогрев воды","Сезонные изменения"])]
        _,m=self.ask(t)
        self.assertEqual(self.refs.call_count,1)
        self.assertEqual(self.refs.call_args.args[0],"солнечной энергии")
        self.assertEqual(m["file"]["suggested"],"solar_energy.md")
        self.assertEqual([task["номер"] for task in self.data],[1,2,3])
        self.assertEqual(m["document"],dict(done=3,planned=3))
        self.assertTrue(180<=m["file"]["words"]<=320)
        self.assertIn("Выводы",self.verify_file(m))
        self.assertFalse(m["partialDocument"])

    def test_complex_generic_article_partial(self):
        self.responses=["## Обзор\nПриложение на основе протокола MCP выбирает доступные инструменты для решения конкретной задачи и сверяет параметры каждого действия [1]. "+"Проверка "*198+"Результат."]
        _,m=self.ask("Напиши подробную статью о технологиях MCP с источниками в Markdown.")
        self.assertEqual([task["номер"] for task in self.data],[1,2])
        self.assertEqual(m["document"],dict(done=1,planned=3))
        self.assertTrue(m["partialDocument"])
        self.assertTrue(m["resumable"])
        self.assertNotIn("минимум 700",self.verify_file(m))

    def test_interrupted_article_before_first_section(self):
        self.responses=["Запись первой части"]
        response,m=self.ask("Напиши статью про «Науку» с источниками. "+"Контекст. "*2000)
        self.assertTrue(m["noSpeech"])
        self.assertTrue(m["resumable"])
        self.assertEqual(m["document"],dict(done=0,planned=3))
        self.assertNotIn("file",m)
        self.assertNotIn("save",[p.get("document119") for p in self.phases])

    def test_complex_generic_partial(self):
        self.responses=[synthetic(625)]
        _,m=self.ask("Напиши подробный обзор о технологиях MCP с источниками в Markdown.")
        self.assertEqual(self.data[0]["target_words"],1050)
        self.assertTrue(m["partialDocument"])
        self.assertNotIn("минимум 700",self.verify_file(m))
        self.assertIn("минимум 700",_)

    def test_no_unverified(self):
        original=self.refs.return_value[0][0]
        for flags in (dict(verified=False),dict(verified=None),dict(source_kind="snippet"),
                      dict(title="Поисковый фрагмент · MCP")):
            ref=dict(original,**flags)
            if ref.get("verified") is None:ref.pop("verified",None)
            self.refs.return_value=([ref],[])
            _,m=self.ask("Напиши статью о технологиях с источниками.")
            self.assertNotIn("file",m)
            self.assertFalse(m.get("draftOffer"))
            self.assertFalse(m["sourceManifest"]["search_used"])
            self.assertEqual(m["sourceManifest"]["mode"],"search_unavailable_llm_fallback")
            self.assertTrue(m["noSpeech"])
            self.assertFalse(m["sourceManifest"]["entries"])
            _,m=w.produce(self.c,dict(i=2,text="Сохрани ответ в TXT"),[
                dict(role="assistant",text="Текст для выгрузки",sources=[ref])],"cloud")
            self.assertNotIn(ref["url"],self.verify_file(m))
        self.assertTrue(self.data)
        for task in self.data:
            self.assertFalse(task.get("материалы"))
            self.assertNotIn(original["url"],json.dumps(task,ensure_ascii=False))

    def test_draft_keeps_instructions(self):
        self.refs.return_value=([],[])
        _,offer=self.ask(SHORT,online=False)
        self.assertTrue(offer["draftOffer"])
        self.assertFalse(self.data)
        turns=[dict(role="user",text=SHORT),dict(role="assistant",**offer)]
        self.responses=[synthetic(310).replace("[1]","")]
        _,m=w.produce(self.c,dict(i=2,text="Да, сделай черновик без источников",online=False,manifest_id=offer["sourceManifest"]["id"]),turns,"cloud")
        self.assertEqual(self.data[0]["задание"],SHORT)
        self.assertEqual(m["file"]["sources"],0)
        self.refs.assert_not_called()

    def test_all_segments(self):
        for local,threshold in ((True,1800),(False,12000)):
            self.data.clear()
            text=" ".join("Сведения"+str(i) for i in range(3100))[:32000]
            self.assertEqual(w._brief(self.c,text[:threshold],local,lambda *a,**kw:None),text[:threshold])
            self.assertEqual(self.data,[])
            self.responses=["Запись "+str(i) for i in range(1,25)]
            def local_call(prompt,cancel,**kw):
                self.data.append(json.loads(prompt[-1]["content"]))
                return self.responses.pop(0)
            self.c.local=SimpleNamespace(reply=local_call)
            progress=[]
            notes=w._brief(self.c,text,local,lambda name,**kw:progress.append((name,kw)))
            self.assertEqual("".join(part["фрагмент"] for part in self.data),text)
            self.assertEqual(len(notes.splitlines()),len(self.data))
            self.assertEqual(progress[0],("compress",{"part":1,"parts":len(self.data)}))
            self.assertEqual(progress[-1][0],"model")
            self.assertIn("Запись 1",self.data[-1]["предыдущая_запись"])

    def test_incomplete(self):
        t="Напиши обзор про «Науку» с источниками в Markdown. "+"Контекст. "*2000
        self.responses=["Запись первой части"]
        response,m=self.ask(t)
        self.assertIn("часть 2",response)
        self.assertNotIn("file",m)
        self.assertNotIn("save",[p.get("document119") for p in self.phases])
        self.c.cancel.set()
        with self.assertRaises(w._Incomplete):
            w._brief(self.c,t,False,lambda *a,**kw:None)

    def test_image_infinitive(self):
        for text in ("Найти фотографии Праги", "Можешь подобрать фото Праги?", "Знайти фото Праги"):
            self.assertEqual(w.images.subject(text),"Prague",text)
        for text in ("Как найти фото Праги?", "Не надо искать фотографии Брно", "Не шукай фото Праги"):
            self.assertIsNone(w.images.subject(text))

if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Documents))
    if not result.wasSuccessful():raise SystemExit(1)
    if "--live" in sys.argv:
        # Never pass the request text to a search engine. This mode fetches
        # exactly the public documentation URLs from the static allowlist.
        rows=[r for _,r in sorted(w.lookup._bounded([(w._official,(n,)) for n in range(len(w._TECH))],
                                                    threading.Event(),10)) if r]
        for row in rows:
            print(row["title"],row["url"],len(row["excerpt"]))
            assert row["verified"] and w.lookup.citations([row]) and w.lookup._safe_content(row["excerpt"])
        assert len(rows)>=3
        assert any("/specification/2026-" in row["url"] for row in rows)
