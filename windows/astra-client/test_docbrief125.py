"""Offline tests for content exclusions in a downloadable document brief."""
from pathlib import Path
import socket
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

BASE=Path(__file__).resolve().parent
if "--stage" in sys.argv:BASE=BASE/"out/win125/release"
sys.path[:0]=[str(BASE),str(BASE/"shared")]
import documents117 as docs
import works117 as works

if not all(Path(module.__file__).resolve().parent==BASE for module in (docs,works)):
    raise ImportError("Unexpected client module")

TOPIC=("Ядерные микрореакторы (SMR) для питания ИИ-дата-центров в 2026 году: "
       "реальные контракты, сроки запуска и почему рынок всё ещё упирается в регулирование и цену")
NAME="nuclear_microreactors_ai_2026.md"
BRIEF=f"""Используй встроенный браузер и живой поиск (НЕ используй кэш прошлых тем),
найди материалы за 2025–2026 годы и составь аналитический текстовый документ для скачивания.

Файл на скачивание: `{NAME}` (чистый Markdown, 800–1000 слов, без служебных логов).

Тема: «{TOPIC}».

Обязательные правила поиска и оформления:
1. Открой минимум 4 разных источника, из них 2–3 отраслевых или корпоративных страницы.
2. Не добавляй в документ случайные графики, мусорные картинки и файлы вроде `saturation.jpg`.
3. Цифры не выдумывай, если сведений нет, пометь «не подтверждено в прочитанных источниках»."""
SECTIONS=[
    "Зачем дата-центрам малые реакторы и чем SMR отличаются от классических АЭС.",
    "Сравнительная таблица (Markdown): Компания / проект (минимум 3) | Мощность / технология | Покупатель | Статус на 2026 год.",
    "Лицензирование, топливо HALEU, сроки и цена. Практический вывод.",
]
EXTENDED=(BRIEF+f"\n\nСтруктура файла `{NAME}`:\n- Полный заголовок H1.\n"
          +"\n".join(f"- Раздел {i}. {item}" for i,item in enumerate(SECTIONS,1))
          +f"\n\nФормат ответа в чате:\n- Кнопка скачивания `{NAME}` (дойти до 3/3 за один проход)."
          +"\n- Раскрываемая «Диагностика поиска» с реальными URL.")


class Brief(unittest.TestCase):
    def setUp(self):
        for obj,key in ((socket,"getaddrinfo"),(socket.socket,"connect"),(socket.socket,"connect_ex")):
            self.enterContext(patch.object(obj,key,side_effect=AssertionError("unexpected network")))

    def test_file_contract(self):
        for text,expected in ((BRIEF,[]),(EXTENDED,SECTIONS)):
            with self.subTest(section_count=len(expected)):
                self.assertFalse(docs.chat_only(text))
                spec=docs.parse_request(text)
                self.assertEqual((spec["action"],spec["format"],spec["filename"]),("create","md",NAME))
                self.assertEqual(spec["topic"],TOPIC)
                self.assertEqual(docs.document_heading(text,spec["topic"]),TOPIC)
                self.assertEqual((spec["chapters"],spec.get("chapter_inputs",[])),(len(expected),expected))
                self.assertEqual(spec["pages"],0)
                self.assertEqual((spec["word_min"],spec["word_max"]),(800,1000))
                plan=works._size_plan(text,spec)
                self.assertEqual((plan["low"],plan["high"]),(800,1000))
                self.assertEqual(plan["table"],bool(expected))

    def test_search_and_generation_dispatch(self):
        for text,auto in ((BRIEF,False),(EXTENDED,True)):
            with self.subTest(auto=auto), tempfile.TemporaryDirectory() as home, \
                    patch.object(works.lookup,"cascade1222",return_value=([],[])) as search, \
                    patch.object(works.lookup,"retry_public123",return_value=([],[])), \
                    patch.object(works.images,"search",side_effect=AssertionError("unexpected images")), \
                    patch.object(works,"_compose",return_value=None) as compose, \
                    patch.object(works,"_run_document",return_value=None) as chapters:
                host=SimpleNamespace(home=Path(home),cancel=threading.Event(),stream=None,
                                     s=SimpleNamespace(),order=lambda:["groq"])
                works.produce(host,dict(i=1,text=text,online=True),[],"cloud")
                search.assert_called_once()
                self.assertEqual(search.call_args.args[0],TOPIC)
                self.assertIsNone(search.call_args.kwargs["home"])
                self.assertEqual(search.call_args.kwargs["minimum"],4)
                if auto:
                    chapters.assert_called_once()
                    self.assertEqual(chapters.call_args.args[10:13],("md",NAME,3))
                    compose.assert_not_called()
                else:
                    compose.assert_called_once()
                    chapters.assert_not_called()

    def test_exclude_content(self):
        for rule in ("Не добавляй в файл картинки.", "Не пиши в документ служебные логи.",
                     "Не добавляй ссылки в готовый отчёт.", "Не добавляй в итоговый документ графики.",
                     "Не додавай у документ випадкові зображення.", "Не добавляй в Markdown фотографии."):
            with self.subTest(rule=rule):
                q="Напиши статью world.md о Земле. "+rule
                self.assertFalse(docs.chat_only(q))
                self.assertEqual(docs.parse_request(q)["action"],"create")

    def test_localized_units_have_same_scale(self):
        for first,second in [("50 megawatts","50 МВт"),("1.2 GW","1,2 ГВт"),
                             ("690 MW","690 мегаватт"),("25 кВт⋅ч","25 kWh")]:
            self.assertTrue(works.measures(first))
            self.assertEqual(works.measures(first),works.measures(second))
            self.assertEqual(list(works.ed._measurements(first.lower())),
                             list(works.ed._measurements(second.lower())))
        self.assertNotEqual(works.measures("50 МВт"),works.measures("50 ГВт"))
        self.assertNotEqual(works.measures("50 кВт"),works.measures("50 кВт⋅ч"))
        refs=[{"excerpt":"up to 50 megawatts"}]
        for amount,valid in [("50 МВт",True),("50 ГВт",False),("51 МВт",False)]:
            row="| A | "+amount+" [1] |"
            self.assertEqual(bool(works._review119(row,refs)),valid)

    def test_distinct_rows_and_header_constraints(self):
        spec="Сравнение: Проект (минимум 3) | Тип | Покупатель"
        body="| Проект | Тип | Покупатель |\n|---|---|---|\n| A | X | Y |\n| B | D | F |"
        self.assertFalse(works._matches_columns(body,spec))
        self.assertFalse(works._matches_columns(body+"\n| B [2] | Z | F |",spec))
        self.assertTrue(works._matches_columns(body+"\n| C | Z | F |",spec))
        self.assertFalse(works._matches_columns(body.replace("Тип","Дата")+"\n| C | Z | F |",spec))

    def test_new_topics_and_bounded_retry(self):
        self.assertTrue(works._fresh_only("Знайди без кешу"))
        self.assertTrue(works._fresh_only("Do not use cached articles"))
        self.assertFalse(works._fresh_only("Справка о кэше"))
        self.assertEqual(works._source_minimum("at least 5 distinct sources"),5)
        self.assertEqual(works._source_minimum("не менше 6 різних джерел"),6)
        self.assertEqual(works._source_minimum("минимум 12 строк"),1)
        lookup=works.lookup
        self.assertFalse(lookup.re.search(lookup._POWER_DEMAND,"Сроки запуска ИИ-дата-центров",lookup.re.I))
        self.assertFalse(lookup.re.search(lookup._POWER_DEMAND,"Экономика SMR",lookup.re.I))
        for url in lookup._INDUSTRY_PAGES:
            self.assertEqual(lookup._tier(url,"page","Report"),"tier_2_web")

    def test_expand_partial_source_set(self):
        lookup=works.lookup
        def row(n):
            return dict(url="https://example.org/study"+str(n),title="Study "+str(n),
                source_kind="page",verified=True,excerpt="A study of the economics of power purchase agreements and project costs.")
        with tempfile.TemporaryDirectory() as home, \
                patch.object(lookup,"cascade1222",return_value=([row(1)],[dict(provider="primary",http_status=200)])), \
                patch.object(lookup,"_tier",return_value="tier_2_web"), \
                patch.object(lookup,"retry_public123",return_value=([row(1),row(2),row(3),row(4)],[dict(provider="retry",http_status=200)])) as retry, \
                patch.object(works,"_run_document",return_value=None) as chapters:
            host=SimpleNamespace(home=Path(home),cancel=threading.Event(),stream=None,s=SimpleNamespace(),order=lambda:["groq"])
            works.produce(host,dict(i=1,text=EXTENDED,online=True),[],"cloud")
            retry.assert_called_once()
            self.assertIsNone(retry.call_args.args[3])
            self.assertEqual(len(chapters.call_args.args[9]),4)

    def test_no_diagnostics_in_download(self):
        for heading in ("Диагностика поиска","Діагностика пошуку","Search diagnostics","Source map"):
            doc=f"### Выводы\nИтог.\n\n### {heading}:\n- [1] пример."
            self.assertEqual(works.ed.clean_body(doc),"### Выводы\nИтог.")
        self.assertIn("Диагностика поиска по сайту",works.ed.clean_body("## Диагностика поиска по сайту\nСравнение."))

    def test_delivery_refusal_wins(self):
        for rule in ("Не создавай документ.", "Не пиши файл.", "Не добавляй файл в чат.",
                     "Не добавляй в чат документ.", "Не прикрепляй документ.",
                     "Без файла.", "Ответь в чате.", "Не додавай файл у чат.",
                     "Не добавляй в документ фото. Не сохраняй итоговый документ."):
            with self.subTest(rule=rule):
                q=BRIEF+"\n"+rule
                self.assertTrue(docs.chat_only(q))
                self.assertIsNone(docs.parse_request(q))

if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]],verbosity=2)
