"""Offline document/export and reviewer regressions. Use --stage for a packaged client."""
import json
from pathlib import Path
import socket
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from xml.etree import ElementTree
import zipfile

BASE=Path(__file__).resolve().parent
if "--stage" in sys.argv:BASE=BASE/"out/win126/release"
sys.path[:0]=[str(BASE),str(BASE/"shared")]
import documents117 as docs
import editorial120 as ed
import review1222 as reviewer

if not all(Path(module.__file__).resolve().parent==BASE for module in (docs,ed,reviewer)):
    raise ImportError("Unexpected client module")


SUBJECT="Датчики влажности почвы для дистанционного полива растений"
TITLE=SUBJECT+" — настройка и проверка показаний"
BODY="## "+SUBJECT+"\n\nДатчики влажности измеряют параметры почвы.\n\n## Проверка\n\nВыполните контрольный замер."
TAIL="\n\n***\n\n*Визуализация: Для данного документа рекомендуется использовать схему полива. Нет активного ключа генерации.*"
REF=dict(title="Измерение влажности почвы",excerpt="Датчик подключён к системе полива. Показания влажности сравнивают с контрольным замером.",verified=True)
FOREIGN=dict(title="Туристические маршруты",excerpt="Коралловые рифы защищают побережье островов от высоких приливных волн.",verified=True)
BRIEF="""Используй живой веб-поиск и подготовь чистый аналитический документ для скачивания.
Файл: `orbital_data_centers_2026.md`
Тема: «Дата-центры на орбите»
5. Визуал: если нет активного ключа генерации картинок — покажи в чате карточку подключения (lazy-BYOK) или пропусти картинку, НО не пиши в конце `.md` сырых заметок про отсутствие ключа и не подставляй случайные графики из поиска.
В ответе в чате:
- Кнопка скачивания `orbital_data_centers_2026.md`"""


class Quality(unittest.TestCase):
    def setUp(self):
        for target,key in ((socket,"getaddrinfo"),(socket.socket,"connect"),(socket.socket,"connect_ex")):
            self.enterContext(patch.object(target,key,side_effect=AssertionError("unexpected network")))

    def test_chat_card_is_not_a_file_refusal(self):
        self.assertFalse(docs.chat_only(BRIEF))
        spec=docs.parse_request(BRIEF)
        self.assertEqual((spec["action"],spec["topic"],spec["filename"]),("create","Дата-центры на орбите","orbital_data_centers_2026.md"))
        for suffix in ("Не создавай файл.", "Покажи только в чате.", "Без документа.", "Не прикрепляй файлы."):
            self.assertTrue(docs.chat_only(BRIEF+"\n"+suffix),suffix)
            self.assertIsNone(docs.parse_request(BRIEF+"\n"+suffix))
        self.assertTrue(docs.chat_only("Покажи в чате карточку подключения"))

    def test_header_variants(self):
        text=ed.clean_body("# "+TITLE+"\n\n"+BODY+TAIL,title=TITLE)
        self.assertEqual(text,BODY.split("\n\n",1)[1])
        self.assertEqual(text,ed.clean_body(text,title=TITLE))
        self.assertEqual(text,ed.clean_body("# "+TITLE.replace("почвы ","почвы\n")+"\n"+BODY,title=TITLE))
        self.assertEqual(text,ed.clean_body(BODY.replace(SUBJECT,SUBJECT.upper()),title=TITLE))
        self.assertTrue(ed.clean_body("## Датчики влажности\nСравнение.",title=TITLE).startswith("##"))
        self.assertTrue(ed.clean_body("## Датчики влажности\nСравнение.",title="Датчики влажности — выбор и монтаж").startswith("##"))

    def test_caption_and_code_are_content(self):
        for t in ("Визуализация: диаграмма расхода воды по месяцам.", "Ограничения данных: выборка мала.",
                  "Моя оценка: данных недостаточно.", "```\ncache_hit=true\n```", "## Визуализация\nСравните замеры."):
            self.assertEqual(ed.clean_body(t),t)
        for t in ("Статус экспорта: готово", "Image prompt: add an image", "Візуалізація: рекомендується додати схему."):
            self.assertEqual(ed.clean_body("Вывод.\n\n---\n\n"+t),"Вывод.")

    def test_exports(self):
        with tempfile.TemporaryDirectory() as home:
            for fmt in ("md","txt","docx"):
                result=docs.save_document(Path(home),TITLE,BODY+TAIL,fmt=fmt,clean=True)
                path=Path(result["path"])
                if fmt=="docx":
                    with zipfile.ZipFile(path) as z:
                        text="\n".join(ElementTree.fromstring(z.read("word/document.xml")).itertext())
                else:text=path.read_text("utf-8-sig")
                self.assertEqual(text.count(SUBJECT),1,fmt)
                self.assertIn("Выполните контрольный замер.",text)
                self.assertNotIn("Визуализация",text)
                self.assertNotIn("***",text)

    def test_part_warning_and_chapter_names(self):
        parts=[dict(title=SUBJECT,text=BODY,sources=[]),dict(title="Последствия",text="## Последствия\nРезультат.",sources=[])]
        text="\n".join(row[1] for row in docs._lines(TITLE,parts,"ru",3))
        for s in (SUBJECT,"Последствия","2/3"):self.assertEqual(text.count(s),1)

    def test_off_topic_and_supported_subtopic(self):
        valid="## Обслуживание устройств\nПоказания датчиков регулярно сравнивают с результатом контрольного замера [1]."
        other="## Сезонные особенности морских курортов\nКоралловые рифы защищают побережье тропических островов от высоких волн [1]."
        self.assertFalse(ed.evidence_issue(valid,[REF],"ru",TITLE))
        self.assertIn("Раздел",ed.evidence_issue(valid+"\n"+other,[REF],"ru",TITLE))
        self.assertIn("Раздел",ed.evidence_issue(valid+"\n"+other.replace("[1]","[2]"),[REF,FOREIGN],"ru",TITLE))
        self.assertIn("номер ссылки",ed.evidence_issue(valid.replace("[1]","[2]"),[REF,FOREIGN],"ru",TITLE))
        self.assertFalse(ed.evidence_issue(valid,[dict(REF,excerpt="Sensors monitor moisture and irrigation.",title="Controls")],"ru",TITLE))
        example="В отличие от летних расписаний пассажирских рейсов, режим полива зависит от влажности почвы."
        self.assertIn("сравнение",ed.evidence_issue(example,[REF],"ru",TITLE))

    def test_named_table_item_needs_evidence(self):
        table="| Название | Роль |\n|---|---|\n| AquaSense | Измерение влажности почвы [1] |"
        self.assertIn("название",ed.evidence_issue(table,[REF],"ru",TITLE))
        self.assertFalse(ed.evidence_issue(table,[dict(REF,title="AquaSense")],"ru",TITLE))
        self.assertFalse(ed.evidence_issue(table.replace("AquaSense","Датчик"),[REF],"ru",TITLE))

    def test_unsupported_place_and_status(self):
        table=("| Марка | Регион | Статус на 2026 год |\n|---|---|---|\n"
               "| Зефир [1] | Литва — Испания [1] | Стадия тестирования [1] |\n"
               "| Вектор [1] | Литва [1] | Эксплуатация [1] |")
        proof=[dict(REF,excerpt="Зефир запущен в Испании в 2024 году. Вектор, Литва, эксплуатация с 2026 года.")]
        updated,reason,count=ed.table_evidence(table,proof,"ru","Отчёт")
        self.assertTrue(reason)
        self.assertEqual(count,2)
        self.assertNotIn("Литва — Испания",updated)
        self.assertNotIn("тестирования",updated)
        self.assertIn("Вектор [1] | Литва [1] | Эксплуатация [1]",updated)
        self.assertEqual(ed.table_evidence(updated,proof,"ru","Отчёт"),(updated,"",0))
        proof[0]["excerpt"]="Зефир, 2023 год, стадия тестирования."
        self.assertNotIn("Стадия тестирования",ed.table_evidence(table,proof,"ru","Отчёт")[0])

    def test_wrong_category_and_unverified_cell_retry(self):
        requests=[]
        def verify(p,*_):
            requests.append(json.loads(p))
            return '{"checked":[1],"verdict":"ok","fixes":[]}'
        task="Сравнительная таблица: Марка | Назначение / класс прибора | Статус в 2026."
        table="| Марка | Назначение / класс прибора | Статус в 2026 |\n|---|---|---|\n| Центр [1] | Торговый зал | Пилотная стадия |"
        refs=[dict(REF,excerpt="Центр является торговым залом. Маяк — измерительный прибор.")]
        client=SimpleNamespace(cancel=threading.Event(),s=SimpleNamespace(review_document=verify))
        body,issue=reviewer.review(client,ed.Manifest(client),table,refs,"probe",task,"ru")
        self.assertIn("класса",issue)
        self.assertEqual(len(requests),2)
        self.assertIn("класса",requests[1]["issue"])
        self.assertIn("3",requests[1]["uncertain_cells"])
        self.assertNotIn("Пилотная стадия",body)
        valid=table.replace("Центр","Маяк").replace("Торговый зал","Измерительный прибор")
        original=ed.Manifest(client)
        body,issue=reviewer.review(client,original,valid,refs,"probe",task,"ru")
        self.assertFalse(issue)
        self.assertIn("Не подтверждено в прочитанных источниках",body)
        self.assertIn("Маяк [1]",body)
        self.assertEqual(original.review[-1]["status"],"unconfirmed_cells")

    def test_review_uses_only_existing_terms_and_protects_heading(self):
        seen=[]
        client=SimpleNamespace(cancel=threading.Event(),s=SimpleNamespace(
            review_document=lambda p,*_:seen.append(json.loads(p)) or '{"checked":[1],"verdict":"ok"}'))
        body="## Замеры\nДатчики измеряют влажность почвы [1]."
        text,reason=reviewer.review(client,ed.Manifest(client),body,[REF],"probe",TITLE+" ПриватнаяЗаметка","ru")
        self.assertEqual((text,reason),(body,""))
        self.assertIn("Датчики",seen[0]["subject_terms"])
        self.assertNotIn("ПриватнаяЗаметка",str(seen))
        for change in (dict(old="Замеры",new="Другое"),dict(line=2,new="## Инородный заголовок [1]")):
            patch=json.dumps(dict(verdict="revise",fixes=[change],checked=[1]))
            self.assertIsNone(reviewer.decode(patch,body,[REF]))


if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]],verbosity=2)
