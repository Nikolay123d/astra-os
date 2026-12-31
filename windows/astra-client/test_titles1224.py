"""Offline title checks, real file I/O and DPAPI drafts. No user profile or model access."""
import hashlib
from pathlib import Path
import socket
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
CODE=ROOT/"out/win1224/release" if "--stage" in sys.argv else ROOT
sys.path[:0]=[str(CODE),str(ROOT/"shared"),str(ROOT.parent)]
import documents117 as docs
import works117 as w
assert Path(w.__file__).parent==CODE==Path(docs.__file__).parent

TOPIC=("Изоляция агентов (контейнеры, gVisor, seccomp) и экономика API/квот: "
       "границы доверия, проверка версии 2.1 и стоимость сценариев — "
       "как оценить накладные расходы при распределении запросов между локальными моделями "
       "и внешними сервисами с примерами анализа очередей и резервирования мощности")
WRAPPED=TOPIC.replace(": ",":\r\n").replace("сценариев — ","сценариев —\r\n")
BRIEF="Создай краткий документ report.md без поиска. До 130 слов.\nТема:\n"+WRAPPED+"\nФормат: Markdown"
BODY=("Каждый агент получает отдельное рабочее пространство. Допустимые операции определяются до запуска задания. "
      "Программа может записывать результаты в выделенный каталог, но ей не нужны ключи других служб. "
      "Если агент не находит нужную возможность, он запрашивает разрешение у оператора. "
      "При выборе модели учитывают длину контекста и нагрузку. Сначала измеряют число вызовов в тестовой сессии, "
      "затем оценивают расходы для другого объёма задач. Объединение однотипных запросов уменьшает число обращений. "
      "Для сравнения конфигураций важно сохранить одинаковый состав заданий и записать причины повторов.")


class Titles(unittest.TestCase):
    def setUp(self):
        self.home=Path(self.enterContext(tempfile.TemporaryDirectory()))
        for target,name in ((socket,"getaddrinfo"),(socket.socket,"connect"),(socket.socket,"connect_ex")):
            self.enterContext(patch.object(target,name,side_effect=AssertionError("network")))
        self.client=SimpleNamespace(home=self.home,s=SimpleNamespace(),cancel=threading.Event(),stream=None)

    def read(self,f):
        path=docs.resolve_file(self.home,f["name"],f["sha256"])
        data=path.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),f["sha256"])
        return data.decode("utf8")

    def test_title_sources(self):
        self.assertGreater(len(TOPIC),240)
        for q in (BRIEF,BRIEF.replace("Тема:","**Тема:**"),BRIEF.replace("Тема:\n","Тема: "),
                  "Сделай отчёт на тему «"+WRAPPED+"» до 400 слов в Markdown.",
                  "Створи документ MD.\nТема: «"+WRAPPED+"»\nДодай вступ.",
                  "Create a document in Markdown.\nTopic: "+WRAPPED+"\nStructure: two sections."):
            with self.subTest(q=q[:25]):
                spec=docs.parse_request(q)
                self.assertEqual(spec["topic"],TOPIC)
                self.assertEqual(docs.document_heading(q,spec["topic"]),TOPIC)

    def test_title_distinct_from_subject(self):
        q="Создай документ topic.md\nТема: Работа агентов\nЗаголовок: «"+WRAPPED+"»\nСтруктура: введение"
        spec=docs.parse_request(q)
        self.assertEqual(spec["topic"],"Работа агентов")
        self.assertEqual(docs.document_heading(q,spec["topic"]),TOPIC)
        self.assertEqual(docs.document_heading("Название: «Редакция «Наука» и экономика».",""),"Редакция «Наука» и экономика")

    def test_markdown_wrapped_h1(self):
        f=docs.save_document(self.home,WRAPPED,"# "+WRAPPED+"\r\n\r\n"+BODY,fmt="md")
        self.assertEqual(self.read(f),"# "+TOPIC+"\n\n"+BODY+"\n")
        text="# Не тот заголовок\n\n"+BODY
        f=docs.save_document(self.home,TOPIC,text,fmt="md")
        self.assertIn("## Не тот заголовок",self.read(f))

    def test_draft_reexport(self):
        state=docs.start_draft(self.home,WRAPPED,2,fmt="md")
        self.assertEqual(state["title"],TOPIC)
        names=set()
        for i in ("Введение","Модели"):
            docs.add_chapter(self.home,state["id"],i,BODY)
            for _ in range(2):
                f=docs.export_draft(self.home,state["id"],filename="agents.md",clean=True)
                self.assertEqual(f["suggested"],"agents.md")
                self.assertEqual(self.read(f).splitlines()[0],"# "+TOPIC)
                names.add(f["name"])
        self.assertEqual(len(names),4)

    def test_legacy_reexport(self):
        old=TOPIC.partition(".")[0]
        draft=docs.start_draft(self.home,old,1,fmt="md")
        docs.add_chapter(self.home,draft["id"],"Раздел",BODY)
        state=docs._load(self.home,draft["id"])
        state["run"]={"task":BRIEF}
        docs._persist(self.home,state)
        f=docs.export_draft(self.home,draft["id"])
        self.assertEqual(self.read(f).splitlines()[0],"# "+TOPIC)
        self.assertEqual(docs.draft_status(self.home,draft["id"])["title"],old)
        # A deliberate short title that happens to prefix the subject is not damage.
        state["title"]="Изоляция агентов"
        docs._persist(self.home,state)
        f=docs.export_draft(self.home,draft["id"])
        self.assertEqual(self.read(f).splitlines()[0],"# Изоляция агентов")

    def test_instruction_boundaries(self):
        q="Создай документ в Markdown.\nТема: "+TOPIC+". Формат: Markdown.\nДо 500 слов"
        self.assertEqual(docs.parse_request(q)["topic"],TOPIC+".")
        # A prose task may split after a version number, punctuation or a dash.
        self.assertEqual(docs.document_heading("Сделай документ",TOPIC),TOPIC)

    def test_resynthesis(self):
        # Exercise the actual dispatch, repeated model call and Markdown writer.
        with patch.object(w,"_compose",return_value=("groq",BODY)) as model, \
             patch.object(w.evaluator,"review",side_effect=[(BODY,"поправить"),(BODY,"")]*2):
            names=set()
            for _ in range(2):
                line,m=w.produce(self.client,dict(i=1,text=BRIEF,online=False),[],"cloud")
                self.assertIn("file",m,line)
                self.assertEqual(self.read(m["file"]).splitlines()[0],"# "+TOPIC)
                names.add(m["file"]["name"])
            self.assertEqual(len(names),2)
            self.assertEqual([call.args[3] for call in model.call_args_list],[TOPIC]*4)

    def test_no_truncated_secret_or_oversize(self):
        for suffix in (" пароль: example123"," х"*550):
            q=BRIEF.replace("\nФормат:",suffix+"\nФормат:")
            with patch.object(w,"_compose",side_effect=AssertionError("unexpected generation")):
                _,m=w.produce(self.client,dict(i=1,text=q,online=False),[],"cloud")
            self.assertNotIn("file",m)
        self.assertFalse(list(self.home.rglob("*.md")))

if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]],verbosity=2)
