"""Document intent regression in a temporary profile, with network and models disabled."""
from pathlib import Path
import socket
import sys
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
S=ROOT/"out/win1223/release" if "--stage" in sys.argv else ROOT
sys.path[:0]=[str(S),str(ROOT/"shared"),str(ROOT.parent)]
import works117 as w
import documents117 as docs

assert Path(w.__file__).parent==S==Path(docs.__file__).parent
TECH="""Доработай пайплайн Astra OS так, чтобы порядок был строго таким:
1. Сначала всегда прогоняй всю цепочку поиска/источников.
2. Если в чате просят «создай документ», добавь раздел с выводами, сохрани результат в Markdown.
3. Покажи статус обработки. Проверь пример «Напиши следующую главу».
Сделай так, чтобы поисковый контур возвращал ответ."""
CREATE=("Сделай за один проход (без дробления на шаги 1/3 и без ожидания «Наступний розділ») "
        "аналитический документ о безопасности ИИ. Добавь таблицу и сохрани в notes.md.")
LONG="Напиши новый отчёт о парковках. В раздел добавь сравнение цен. "+"Сопоставь источники и подведи итоги. "*18


class Routing(unittest.TestCase):
    def test_new_task(self):
        for text in (CREATE,LONG,"Сформируй документ о роботах и добавь раздел о климате.",
                     "Создай новый документ о Солнце. Сохрани в файл new.md.",
                     "Документ о населении: в конце укажи статус проекта.",
                     "Создай отчёт про энергетику, три главы, сохрани в clean.md.",
                     "Створи новий документ про ліси, додай розділ про дуби.",
                     "Напиши звіт про Київ і додай розділ про ліси.",
                     "Нужен новый документ. Добавь таблицу и источники.",
                     "Подготовь новый отчёт о свете. Добавь раздел с графиком.",
                     "Напиши следующий документ про океан."):
            self.assertEqual(docs.parse_request(text)["action"],"create",text)
        p=docs.parse_request(CREATE)
        self.assertEqual((p["language"],p["topic"],p["filename"]),("ru","безопасности ИИ","notes.md"))

    def test_control(self):
        for action,cases in {
            "status":["Покажи статус документа","Какие главы уже готовы?","Скільки розділів уже написано?"],
            "append":["Продолжи документ","Следующая глава","Наступний розділ","Write the next chapter"],
            "export":["Сохрани последний ответ в Markdown","Сохрани черновик в TXT","Збережи попередню відповідь у форматі TXT"]
        }.items():
            for case in cases:self.assertEqual(docs.parse_request(case)["action"],action,case)
        for case in ("Не сохраняй ответ","Не создавай документ","Что такое статус документа?",TECH):
            self.assertIsNone(docs.parse_request(case))


class Draft(unittest.TestCase):
    def setUp(self):
        for target,name in ((socket,"getaddrinfo"),(socket.socket,"connect"),(socket.socket,"connect_ex"),(w,"_compose")):
            self.enterContext(patch.object(target,name,side_effect=AssertionError("Unexpected call: "+name)))
        self.home=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.client=SimpleNamespace(home=self.home,s=SimpleNamespace(),cancel=threading.Event(),stream=None)
        d=docs.start_draft(self.home,"Старая тема",1,fmt="md",research=True)
        self.id=d["id"]
        self.mid="a"*16
        self.state=state=docs._load(self.home,self.id)
        ref=dict(id="S1",url="https://en.wikipedia.org/wiki/Photosynthesis",title="Photosynthesis",
                 excerpt="Photosynthesis converts energy from sunlight into chemical energy in plants.",
                 verified=True,source_kind="page",tier="tier_1_wiki",fetched_at="2026-12-30T12:00:00Z",status="verified")
        state["run"]=dict(id=self.mid,checked=ref["fetched_at"],mode="cloud",task="Прежняя работа",name="old.md",
                          records=[ref],raw=[dict(title="Обзор",text="Старый текст [1].")],plan={},model="test")
        state["parts"]=[dict(title="Обзор",text="Старый текст.",sources=[ref])]
        state["words"]=3
        docs._persist(self.home,state)
        self.turns=[dict(role="assistant",draft=self.id,sourceManifest=dict(id=self.mid),text="Старый ответ")]

    def send(self,text,**kw):
        return w.produce(self.client,dict(i=1,text=text,online=True,**kw),self.turns,"cloud")

    def test_software_task(self):
        with patch.object(docs,"_load",side_effect=AssertionError):
            for text in (TECH,"Сделай так, чтобы поисковый контур видел статус документа и мог создать документ."):
                self.assertTrue(docs.implementation_brief(text))
                self.assertIsNone(self.send(text))
            self.assertFalse(docs.implementation_brief(CREATE))

    def test_fresh_brief_not_old_history(self):
        with patch.object(w.lookup,"cascade1222",return_value=([],[])) as search, \
             patch.object(w,"_run_document",return_value=None) as run, patch.object(docs,"_load",side_effect=AssertionError):
            for prompt in [LONG,LONG,"Создай отчёт про энергетику, три главы, сохрани в clean.md."]:
                self.send(prompt)
                self.assertEqual(run.call_args.args[5],prompt.strip())
                self.assertNotEqual(run.call_args.args[1].id,self.mid)
            self.assertEqual(run.call_count,3)
            self.assertEqual(search.call_count,3)

    def test_stale(self):
        self.turns.append(dict(role="assistant",text="Другая тема."))
        with patch.object(docs,"_load",side_effect=AssertionError):
            for t in ("Следующая глава","Статус документа","Сохрани черновик"):
                line,m=self.send(t)
                self.assertNotIn("file",m)
                self.assertFalse(m["sourceManifest"]["cache_hit"])
            self.assertNotIn("file",self.send("Следующая глава",doc_id=self.id,manifest_id=self.mid)[1])

    def test_status_and_export(self):
        line,m=self.send("Покажи статус документа")
        self.assertIn("1/1",line)
        self.assertEqual(m["toolStatus"]["search"],"cached")
        self.turns.append(dict(role="assistant",text=line,**m))
        line,m=self.send("Сохрани черновик в TXT")
        f=m["file"]
        self.assertEqual(f["suggested"],"old.txt")
        self.assertIn("Старый текст.",docs.resolve_file(self.home,f["name"],f["sha256"]).read_text("utf-8-sig"))

    def test_answer_export(self):
        self.turns.append(dict(role="assistant",text="Другой ответ."))
        _,m=self.send("Сохрани последний ответ в TXT")
        f=m["file"]
        self.assertIn("Другой ответ.",docs.resolve_file(self.home,f["name"],f["sha256"]).read_text("utf-8-sig"))
        self.assertFalse(m["sourceManifest"]["cache_hit"])

    def test_interruption(self):
        self.state["parts"]=[]
        docs._persist(self.home,self.state)
        with patch.object(w,"_run_document",return_value=None) as run:
            self.send("Следующая глава",doc_id=self.id,manifest_id="b"*16)
            self.send("Повторить экспорт",doc_id=self.id,manifest_id=self.mid)
            run.assert_not_called()
            self.send("Следующая глава",doc_id=self.id,manifest_id=self.mid)
            self.assertEqual(run.call_args.args[5],"Прежняя работа")


if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]])
