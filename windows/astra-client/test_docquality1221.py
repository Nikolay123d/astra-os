"""Offline editorial checks. Does not read the user's documents, profile or keys."""
from pathlib import Path
import sys, tempfile, unittest
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parent
S=ROOT/"out/win1221/release" if "--stage" in sys.argv else ROOT
sys.path[:0]=[str(S),str(ROOT/"shared"),str(ROOT.parent)]
import documents117 as docs
import editorial120 as ed

assert Path(ed.__file__).parent==S==Path(docs.__file__).parent
REF={"title":"Энергия · Википедия","excerpt":"Вода в реке поднимается выше весной во время очень сильного снеготаяния.",
     "id":"S1","tier":"tier_1_wiki","url":"https://example.org/ref","fetched_at":None,"verified":True,"cache_hit":False}


class Quality(unittest.TestCase):
    def test_per_chapter_vs_assembled(self):
        a="## Весна\nРека выходит из берегов весной [1]."
        b="## Лето\nВ июле воды меньше [1]."
        plan={"task":"Разделы «Весна» и «Лето»","sections":2}
        self.assertFalse(ed.integrity(a,[REF],"ru"))
        self.assertTrue(ed.final_issue(a,[REF],"ru",plan))
        self.assertTrue(ed.final_issue(b+"\n"+a,[REF],"ru",plan))
        joined=ed.reader_body(a+"\n"+b)
        self.assertFalse(ed.final_issue(joined,[REF],"ru",plan,cited=False))
        self.assertTrue(ed.final_issue(joined,[REF],"ru",plan))
        self.assertTrue(ed.final_issue(joined+"\n"+b,[],"ru",{}))

    def test_limits(self):
        for request,low,high in [
                ("Write a report about rivers between 350 and 500 words",350,500),
                ("Підготуй звіт про Київ рівно 150 слів",150,150),
                ("Создай документ про реки от 900 до 1 200 слов",900,1200)]:
            spec=docs.parse_request(request)
            self.assertEqual((spec["word_min"],spec["word_max"]),(low,high))
        for low,high,ok in [(3,3,True),(4,6,False),(1,2,False)]:
            self.assertEqual(not ed.final_issue("Вода прибывает весной [1].",[REF],"ru",dict(low=low,high=high)),ok)

    def test_leaks(self):
        for value in ["## Энергия · Википедия\nВесеннее половодье.",REF["excerpt"],"excerpt: Весеннее половодье.", "tier_1_wiki · данные."]:
            self.assertTrue(ed.final_issue(value,[REF],"ru",{},cited=False))
        self.assertFalse(ed.final_issue("Весной воды в реке заметно больше.",[REF],"ru",{},cited=False))

    def test_breaks_and_tables(self):
        for value in ["## Начало\nПри паводке\n## Конец\nСнег растаял.", "## План\n---", "Ответ (пример.", "Текст. Продолжение следует.",
                      "|Река|Мост|\n|---|---|\n|Ока|Есть", "|А|Б|\n|---|---|\n|Я||", "Текст и"]:
            self.assertTrue(ed.final_issue(value,[],"ru",{}), value)
        self.assertTrue(ed.final_issue("Без данных.",[],"ru",dict(table=True)))
        self.assertFalse(ed.final_issue("|Река|Мост|\n|---|---|\n|Ока|Есть|",[],"ru",dict(table=True)))

    def test_language_and_contradictions(self):
        self.assertTrue(ed.integrity("Ліси захищають річки від ерозії.",[],"ru"))
        self.assertTrue(ed.integrity("Quantum particles follow complex patterns under ordinary experimental conditions.",[],"uk"))
        self.assertTrue(ed.contradictions("Сервис поддерживает экспорт. Сервис не поддерживает экспорт."))
        self.assertTrue(ed.contradictions("Client requires registration. Client does not require registration."))
        self.assertFalse(ed.contradictions("Сервис поддерживает экспорт. Сервис не поддерживает импорт."))

    def test_uncited_source(self):
        m=ed.Manifest(SimpleNamespace())
        m.records=[REF]
        m.language="uk"
        m.links=ed.bindings("Текст.",m.records,m.language)
        result={"sources":[dict(REF)]}
        m.finish(result)
        self.assertEqual(result["sourceManifest"]["sections"],[])
        self.assertEqual(result["sources"][0]["sections"],["У мапі джерел"])
        self.assertFalse(result["sources"][0]["cited"])

    def test_english_export(self):
        with tempfile.TemporaryDirectory() as home:
            meta=docs.save_document(Path(home),"River","The river runs south.",[REF],"md","en")
            raw=docs.resolve_file(Path(home),meta["name"],meta["sha256"]).read_text("utf8")
            self.assertIn("Verified · Text preparation",raw)
            self.assertNotIn(REF["excerpt"],raw)


if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]])
