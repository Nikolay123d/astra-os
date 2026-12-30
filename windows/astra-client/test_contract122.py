"""Document contract tests. No personal profile or external requests."""
from pathlib import Path
import tempfile,threading,sys,json,unittest
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
S=ROOT/'out/win122/release' if "--stage" in sys.argv else ROOT
sys.path[:0]=[str(S),str(ROOT/"shared"),str(ROOT.parent)]
import works117 as w
from works117 import docs,ed
assert Path(w.__file__).parent==S

class Contract(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.calls=[]
        self.states=[]
        def ask(line,*_,accept,**kw):
            self.calls.append(json.loads(line[len(w._DOCUMENT):]))
            value=self.responses.pop(0) if self.responses else ""
            if value and accept(value):return ("groq",value)
        self.c=SimpleNamespace(home=Path(tmp.name),s=SimpleNamespace(answer=ask),order=lambda:["groq"],cancel=threading.Event(),stream=lambda i,data:self.states.append(data))

    def send(self,text):
        return w.produce(self.c,dict(i=1,text=text,online=True),[],"cloud")
    def test_exact(self):
        self.responses=["## Вступ\nМіст з'єднує береги річки та важливі міські райони.\n## Історія\nКам'яний міст будували поступово, він змінювався з часом.\n## Висновок\nПрогулянка дає змогу побачити ці деталі."]
        with patch.object(w,"_materials",side_effect=AssertionError):
            a,x=self.send("Створи файл міст_Прага.md на тему «Міст у Празі» без пошуку. 3 розділи. До 80 слів.")
        self.assertEqual(x["document"],dict(done=3,planned=3))
        self.assertEqual(x["documentLanguage"],"uk")
        self.assertEqual(x["toolStatus"]["export"],"saved")
        self.assertTrue(all(s["documentLanguage"]=="uk" for s in self.states))
        f=x["file"]
        self.assertEqual(f["suggested"],"міст_Прага.md")
        raw=docs.resolve_file(self.c.home,f["name"],f["sha256"]).read_text("utf8")
        self.assertEqual(raw.count("\n## "),3)
        self.assertNotIn("джерелами",raw)
        self.assertIn("ШІ може",a)
    def test_repair(self):
        self.responses=["## Вступ\nПід час подорожі легко побачити гори та почути шум води.",
                        "## Вступ\nУ горах свіже повітря та мальовничі краєвиди.\n## Висновки\nСплануйте подорож заздалегідь."]
        a,x=self.send("Напиши документ hike.txt про гори без пошуку. 2 розділи. До 100 слів.")
        self.assertEqual(x["document"],dict(done=2,planned=2))
        self.assertEqual(len(self.calls),2)
        self.assertIn("исправление",self.calls[-1])
    def test_language(self):
        self.assertEqual(docs.parse_request("Підготуй звіт про Київ англійською мовою")["language"],"en")
        self.assertEqual(docs.parse_request("Создай файл про Киев на украинском")["language"],"uk")
        self.assertEqual(docs.parse_request("Write report Prague.md about Prague up to 100 words")["word_max"],100)
        self.assertTrue(ed.integrity("We saw a wooden bridge. Міст висить над водою.",[],"en"))
    def test_comparison(self):
        plan=dict(task="Model Context Protocol и BYOK")
        self.assertTrue(ed.missing("| Облако | Высокая | Наиболее стабильна |",plan))
        self.assertFalse(ed.missing("| Облако | Зависит от сети | Зависит от сервиса |",plan))
    def test_inline_bibliography(self):
        article="## Начало\nОпределение [1].\n## Источники и проверка\nhttps://example.org\n## Выводы\nИтог работы."
        clean=w._article_text(article)
        self.assertIn("Итог работы.",clean)
        self.assertNotIn("example.org",clean)
        self.assertIn("[1]",clean)
    def test_light(self):
        ref=dict(id="S1",title="Paper",текст="Evidence.")
        payload=dict(язык="русский",задание="Full prompt",материалы=[ref],редактор="unused",план={"First":["Notes"]})
        store=object.__new__(w.ClientStore)
        with patch.object(w.api.Store,"invoke",return_value=("x","")) as send:
            store.invoke(w.api.LIGHT,"unused",w._DOCUMENT+json.dumps(payload,ensure_ascii=False))
            short=json.loads(send.call_args.args[2])
        self.assertEqual(short["материалы"],[ref])
        self.assertEqual(short["задание"],"Full prompt")
        self.assertEqual(short["план"],["First"])
        self.assertNotIn("редактор",short)
        self.assertIn("только на русском",send.call_args.kwargs["instruction"])
        self.assertIn("только на русском",short["язык_всего_текста"])
    def test_num(self):
        refs=[{"excerpt":"Цена 20 USD."},{"excerpt":"Цена неизвестна."}]
        self.assertTrue(ed.integrity("Цена 20 USD [2].",refs,"ru"))
        self.assertFalse(ed.integrity("Цена 20 USD [1].",refs,"ru"))
        self.assertTrue(ed.integrity("| Цена | [нет данных] |",[],"ru"))
        self.assertTrue(ed.integrity("| А | Б |\n|---|---|\n| А | Б | В |",[],"ru"))
        self.assertTrue(ed.integrity("| Режим | Цена |\n|---|---|\n| Локально | Низкая |\nЛокально цена высокая.",[],"ru"))
    def test_contract(self):
        self.assertTrue(ed.coverage("## Текст\nГоры.",dict(task='Разделы «Горы», «Вода»')))
        self.assertTrue(ed.coverage("## Текст\nПрогулка.",dict(task="3 отличия")))
        self.assertTrue(ed.coverage("## Название\n",dict(task="")))
        self.assertEqual(w._outline_issue("Работа [1].",dict(low=1,high=1,table=False,task="")),"")
        self.assertTrue(w._outline_issue("Работа [1].",dict(low=2,high=3,table=False,task="")))
    def test_photos_unavailable(self):
        with patch.object(w.images,'search',return_value=[]) as search:
            a,x=self.send("пришли в чат фотографию праги карлово моста")
        self.assertEqual(x["toolStatus"]["search"],"unavailable")
        self.assertNotIn("sourceManifest",x)
        self.assertEqual(search.call_args.args[-1],1)
        self.assertFalse(self.calls)
    def test_photo_fallback(self):
        self.responses=["Clouded leopard"]
        with patch.object(w.images,"search",side_effect=[[],[dict(id="a",url="https://example.org/a")]]) as search:
            def translate(q,*args,**kw):
                self.assertEqual(q,w._PHOTO+"дымчатого леопарда")
                return "groq","Clouded leopard"
            self.c.s.answer=translate
            _,meta=self.send("Найди фотографию дымчатого леопарда")
            self.assertEqual(search.call_args.args[1],"Clouded leopard")
            self.assertEqual(meta["toolStatus"]["search"],"verified")
            self.c.s.answer=lambda *a,**kw:("groq","https://example.org/")
            self.assertEqual(w._photo_terms(self.c,"cloud","дождевого леса"),"")
            self.assertEqual(w._photo_terms(self.c,"local","дождевого леса"),"")
        with patch.object(w.images,"search") as tool:
            _,meta=w.produce(self.c,dict(i=22,text="Покажи фото тигра",online=False),[],"cloud")
            tool.assert_not_called()
            self.assertEqual(meta["toolStatus"]["search"],"disabled")
    def test_follow(self):
        turns=[dict(role="assistant",photoSearch=True,photoTopic="Aurora",pictures=[dict(id="k",url="u")])]
        self.assertEqual(w._follow_photos("ещё пять фото",turns),("Aurora",5,{"k","u"}))
        self.assertIsNone(w._follow_photos("теперь закрой окно",turns))
        self.assertIsNone(w._follow_photos("ещё пять фото",turns+[dict(role="assistant")]))
    def test_legacy_replay(self):
        r=dict(url="https://www.python.org/",title="Python",excerpt="Getting Started with Python.",source_kind="page",verified=True)
        m=ed.Manifest(self.c)
        x=dict(sources=m.record([r],fresh=False))
        m.finish(x)
        entry=x["sourceManifest"]["entries"][0]
        self.assertEqual(entry["status"],"unverified")
        self.assertTrue(entry["cache_hit"])
        self.assertFalse(entry["fetched_at"])
        self.assertEqual(x["sources"][0]["status"],entry["status"])
        self.assertNotEqual(ed.Manifest(self.c).id,m.id)
if __name__=="__main__":unittest.main(argv=[sys.argv[0]],verbosity=2)
