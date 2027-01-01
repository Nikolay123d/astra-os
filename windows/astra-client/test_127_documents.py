"""Document checks using isolated Windows profiles. No live traffic or real keys."""
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch,MagicMock

import test_docflow1221 as flow
import test_resourceflow125 as image_flow
import document_spec127 as subject
import export_gate127 as gate
import visual_generator as visual

docs=flow.d
web=flow.w.lookup
BRIEF="Подготовь аналитический отчёт edge_ai_cooling_2026.md за один проход (цель 750–900 слов, строго 3/3 разделов).\n1. Раздел 1: Зачем локальному ИИ на краю сети (edge) жидкостное и двухфазное охлаждение и чем оно отличается от воздушного.\n2. Раздел 2: Сравнительная таблица (Markdown): Решение / вендор (минимум 4 позиции) | Охлаждающая среда | Тепловая нагрузка | Статус/ограничения на 2026 год. Если данных нет, отметь это. Не выдумывай даты и статусы.\n3. Раздел 3: Эксплуатация, коррозия и утечки. Приведи короткий вывод.\nТребования к выводу:\n- Живой поиск минимум по 3–4 разным доменам, не используй кэш.\n- Обнови заголовок чата по теме документа.\n- Без дублей H1/H2 и без технических примечаний.\n- Для визуала: если генерация не подтверждена (очередь/таймаут/нет ключа), пропусти её и объясни это в чате."

class SubjectTests(unittest.TestCase):
    def test_separate_delivery(self):
        spec=subject.extract_document_spec(BRIEF)
        self.assertEqual(len(spec.sections),3)
        self.assertEqual(spec.target_filename,"edge_ai_cooling_2026.md")
        self.assertTrue(3<=len(spec.search_queries)<=5)
        self.assertTrue(3<=len(spec.clean_topic.split())<=12)
        self.assertEqual(flow.w.chat_heading(BRIEF,docs.parse_request(BRIEF)),spec.clean_topic)
        for text in spec.search_queries+[spec.clean_topic]:
            self.assertNotRegex(text.lower(),r"документа|нет ключа|h1|h2|ключ|3/3|таблиц|markdown|раздел")
            self.assertRegex(text.lower(),r"охлажден|cooling")

    def test_stop(self):
        case="Создай документ empty.md. Нет ключа. Без дублей H1/H2"
        spec=subject.extract_document_spec(case)
        self.assertEqual(spec.error,"INVALID_TOPIC_EXTRACTION")
        self.assertFalse(spec.search_queries)

    def test_sanitized_export(self):
        title="Сетевые накопители электроэнергии"
        with tempfile.TemporaryDirectory() as home:
            item=docs._export(Path(home),title,[dict(title=title+" в 2026",sources=[],
                text="# "+title+"\n\nСистема отвечает за перенос нагрузки.\n\n*Визуализация: ввиду отсутствия активного ключа изображение пропущено.*\n\nИнструкция: подключи lazy-BYOK в чате.")],"md","ru",1,clean=True)
            text=docs.resolve_file(Path(home),item["name"],item["sha256"]).read_text("utf8")
        self.assertEqual(text.count(title),1)
        self.assertIn("перенос нагрузки",text)
        self.assertNotRegex(text,r"ключ|lazy|Визуализация")
        for noise in ("бытовые предметы","личные вещи","складские системы","сезонное хранение тепловой энергии"):
            self.assertTrue(gate.noise(noise,title,[]))
            self.assertFalse(gate.noise(noise,title,[dict(excerpt=noise)]))

    def test_standard_and_heading(self):
        self.assertTrue(gate.noise("Решения становятся стандартом.", "Сети", [dict(excerpt="A demonstration.")]))
        title="Распределённые вычисления в сетях"
        rows=list(docs._lines(title,[dict(title="Раздел 1. "+title,text="Вводный абзац.",sources=[]),
                    dict(title="Раздел 2. Сравнение",text="Отличия.",sources=[])],"ru",2))
        self.assertEqual([r[1] for r in rows if r[0]=="Heading1"],["Раздел 1. Введение","Раздел 2. Сравнение"])

    def test_table(self):
        table="| Решение | Среда |\n| --- | --- |\n"+"\n".join("| А"+str(i)+" [1] | вода |" for i in range(4))
        self.assertFalse(gate.check_table(table,4,[{}]))
        for bad in [table.rsplit("\n",1)[0],table.replace("А3","А2"),table.replace("А1","Прочие системы"),
                    table.replace("вода",""),table.replace("вода","вода|тест"),table.replace("[1]","[3]")]:
            self.assertTrue(gate.check_table(bad,4,[{}]))

    def test_additional_analysis(self):
        ending="### Выводы\nИтог."
        original="Анализ [2].\n\n"+ending
        text=gate.insert_analysis(original,"Сравнение [1].","Выводы")
        self.assertTrue(text.endswith(ending))
        self.assertEqual(text.count("Сравнение"),1)
        self.assertEqual(gate.insert_analysis(text,"Сравнение [1].","Выводы"),text)

class Redirect(unittest.TestCase):
    def simulate(self,chain):
        sockets=[]
        def connect(host,**kwargs):
            i=len(sockets)
            sockets.append(host)
            status,url=chain[i] if i<len(chain) else (200,"")
            conn=MagicMock()
            reply=conn.getresponse.return_value.__enter__.return_value
            reply.status=status
            reply.getheader.side_effect=lambda n,d="":{"Content-Type":"text/plain","Location":url}.get(n,d)
            reply.read1.side_effect=[b"hello",b""]
            return conn
        addr=web._DiscoveryPage("https://www.ibm.com/think/topics/edge-computing")
        with patch.object(web.http.client,"HTTPSConnection",side_effect=connect),patch.dict(web._BACKOFF1222,{},clear=True):
            result=web._get1224(addr,threading.Event(),time.monotonic()+10)
        self.assertLessEqual(len(sockets),4)
        return result

    def test_https(self):
        for status in (301,302,307,308):
            self.assertEqual(self.simulate([(status,"/think/topics/edge-cloud"),(302,"https://www.ibm.com/think/topics/hybrid-cloud")]),(200,"hello","ok"))

    def test_deny(self):
        for host in ("127.0.0.1","127.1.1.1","169.254.169.254","[::1]","10.2.3.4","192.168.3.4","172.20.2.3","localhost","user@public.example"):
            self.assertEqual(self.simulate([(302,"https://"+host+"/think/topics/private")])[2],"redirect_blocked",host)
        self.assertEqual(self.simulate([(302,"http://www.ibm.com/think/topics/public")])[2],"redirect_blocked")
        self.assertEqual(self.simulate([(301,"/think/topics/edge-cloud")]*4)[2],"redirect_limit")

    def test_cooldown(self):
        for code in (202,429):
            with patch.dict(web._BACKOFF1222,{},clear=True):
                self.assertIn(self.simulate([(code,"")])[2],("blocked","rate_limit"))

class Recovery(unittest.TestCase):
    def resume_at(self,completed):
        a=flow.Flow("test_interruption")
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.crash=completed+1
        first=a.send(flow.COMMAND)
        self.assertEqual(first["document"]["done"],completed)
        state=first["sourceManifest"]["diagnostics"]["export_gate"]
        self.assertEqual(state["verdict"],"PARTIAL")
        self.assertEqual(len(state["checks"]),completed)
        a.a=flow.client.Client(a.home)
        self.addCleanup(a.a.asr.close)
        self.addCleanup(a.a.local.close)
        a.a.mode="cloud"
        a.a.unlocked=True
        a.a.order=lambda *unused:["groq"]
        a.a.s.answer=a.answer
        a.crash=0
        m=a.send("Наступний розділ",doc_id=first["draft"],manifest_id=first["sourceManifest"]["id"])
        a.completed(m)
        self.assertEqual(a.get.call_count,1)
        self.assertEqual(a.calls,list(range(1,completed+2))+list(range(completed+1,4)))
        checks=m["sourceManifest"]["diagnostics"]["export_gate"]["checks"]
        self.assertEqual(checks[:completed],state["checks"])
        self.assertEqual(len(checks),3)
        # One domain is insufficient for a verified success even with a file.
        self.assertEqual(m["sourceManifest"]["diagnostics"]["export_gate"]["verdict"],"HOLD")

    def test_restart_after_first(self):self.resume_at(1)
    def test_restart_after_second(self):self.resume_at(2)

class Visual(unittest.TestCase):
    def test_local_and_raster(self):
        from PIL import Image
        home=Path(self.enterContext(tempfile.TemporaryDirectory()))
        req=dict(topic="Поток данных",prompt="Источник → Проверка → Отчёт",kind="raster",formats=["png"],timeout_sec=1)
        before=time.monotonic()
        r=visual.generate(req,home)
        self.assertEqual((r["status"],r["diagnostic_code"],r["artifact_path"]),("skipped","NO_KEY",None))
        for kind,fmt in [("diagram","png"),("card","webp")]:
            r=visual.generate(dict(req,kind=kind,formats=[fmt]),home)
            self.assertEqual(r["status"],"ok",r)
            with Image.open(docs._dir(home)/r["artifact_path"]) as im:
                self.assertEqual(im.format,fmt.upper())
                im.verify()
        self.assertLess(time.monotonic()-before,5)

    def test_timeout(self):
        before=time.monotonic()
        with self.assertRaises(TimeoutError):visual.bounded(lambda stop:stop.wait(1),None,.08)
        self.assertLess(time.monotonic()-before,1)

    def test_chat_does_not_wait(self):
        test=image_flow.Flow("test_doc_and_image_do_not_repeat_export")
        self.addCleanup(test.doCleanups)
        test.setUp()
        test.setup_key("hf_image")
        release=threading.Event()
        self.addCleanup(release.set)
        test.make.side_effect=lambda *a,**k:test.raw if release.wait(5) else None
        before=time.monotonic()
        with patch.object(flow.w,"produce",return_value=("Текст документа",dict(file=dict(name="lighthouse.md")))):
            result=test.send("Создай документ lighthouse.md о маяках. Нарисуй маяк ночью")
        msg=result["session"]["messages"][-1]
        self.assertEqual(msg["file"]["name"],"lighthouse.md")
        self.assertLess(time.monotonic()-before,4)
        check=lambda:test.dispatch(dict(op="visual-status127",key=msg["visualJob127"]))
        self.assertTrue(check()["pending"])
        release.set()
        for _ in range(80):
            if not check().get("pending"):break
            time.sleep(.025)
        self.assertEqual(check()["visual127"]["status"],"ok")
        self.assertEqual(test.make.call_args.args[2],"маяк ночью")
        self.assertIn("generated125",check())

if __name__=="__main__":unittest.main()
