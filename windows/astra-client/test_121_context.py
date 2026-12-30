"""RC11. Synthetic context integrity and, with --live, public photo checks."""
from pathlib import Path
import tempfile,sys,threading,unittest
here=Path(__file__).resolve().parent
live="--live" in sys.argv
stage="--stage" in sys.argv
sys.path[:0]=[str(here/"out/win121/release")] if stage else [str(here),str(here/"shared")]
import skills_core as core,images117 as img
class Context(unittest.TestCase):
    def test_weather_read(self):
        import research113 as r,time
        from unittest.mock import patch
        with patch.object(r.web,"fetch",side_effect=[TimeoutError(),"{}", ""]) as get:
            self.assertEqual(r._forecast_read("test",time.monotonic()+1),"{}")
            self.assertEqual(r._forecast_read("test",time.monotonic()+1),"")
            self.assertEqual(get.call_count,3)
        with patch.object(r.web,"fetch",side_effect=TimeoutError()) as get:
            with self.assertRaises(TimeoutError):r._forecast_read("test",0)
            self.assertEqual(get.call_count,1)
    def test_remove_unverified(self):
        import works117
        refs=[dict(excerpt="Измерение на одном компьютере с другими данными. Задержка составила 148 мс.",title="Отчёт")]
        self.assertEqual(works117._grounded_text("Замер 148 мс. Доля 98 %. Вывод.",refs),"Замер 148 мс. Вывод.")
        self.assertEqual(works117._grounded_text("| Цена | 20 USD |",refs),"| Цена | [нет данных] |")
        self.assertEqual(works117._grounded_text("MCP требует подписи сервера. Это рекомендация.",refs),"Это рекомендация.")
        self.assertEqual(works117._grounded_text("Проверьте поле \x60result.signature\x60.",refs),"")
        self.assertEqual(works117._grounded_text("3. **Доступ** — MCP требует подписи сервера. Это решение.",refs),"")
    def test_measurements(self):
        import works117
        for heading in ("## Источники","**Источники**","Источники:","### Список источников","**Sources:**"):
            self.assertEqual(works117._article_text("Итог\n\n"+heading+"\n[1] Название"),"Итог")
        refs=[dict(excerpt="Сравнение времени отклика. Задержка измерена на одном компьютере с данными пользователя.",title="Сравнение")]
        for value in ("80–90\u202f%","148 мс","20–40 ms","47,2 процента","138 ГБ"):
            self.assertFalse(works117._usable("Сравнение задержки в статье показало "+value,refs,2))
        refs[0]["excerpt"]+=" На устройстве задержка достигла 148 мс."
        self.assertTrue(works117._usable("Сравнение задержки в статье показало 148 мс",refs,2))
    def test_lossless(self):
        for size in (1,19,1600,1800,12000):
            original=("Не меняй это слово. Моя тема № 17.\n\nСравни А и Б. "+("я"*30)+" 💡 It’s a test.\r\n")*200
            parts=core.segments119(original,size)
            self.assertTrue(all(0<len(p)<=size for p in parts))
            self.assertEqual("".join(parts),original)
    def test_local(self):
        seen=[]
        def reply(messages,cancel):
            seen.append(messages[-1]["content"])
            return "Пункт "+str(len(seen))
        raw=("Посчитай по порядку, без таблиц.\n\n"*1000)[:core.INPUT119-20]+"Финальная просьба"
        output=core.long_reply119("Роль",[],raw,reply,threading.Event(),lambda i,n:None)
        self.assertEqual("".join(seen),raw)
        self.assertTrue(all("Пункт "+str(i+1) in output[-1]["content"] for i in range(len(seen))))
    def test_cancel(self):
        cancel=threading.Event()
        def step(msg,cancel):
            cancel.set()
            return "Итог."
        with self.assertRaises(InterruptedError):core.long_reply119("",[],"абв"*3000,step,cancel,lambda *a:None)
    def test_relevant(self):
        prior="Предыдущий разговор. "+"Какой-то текст. "*150+"Мы сравнивали фотовольтаику и нефть. "+"Дальше про другое. "*15
        query="Сравни фотовольтаику с газом."
        self.assertIn("фотовольтаику",core.recall119(prior,query,180))
        self.assertEqual(core.context("",[dict(role="user",text=prior)],query)[-1]["content"],query)
    def test_quantities(self):
        for query,want in [("Найди пять фотографий Праги и пришли в чат",5),("Пришли 12 картинок Праги",12),
                ("Покажи две фотографии Праги в чате",2),("Знайди три фото Праги та надішли у чат",3),
                ("Найди пять фотографий Праги и пришли их в чат",5),
                ("Пришли фото Праги, 7 штук",7),("Найди 1 снимок Праги",1),("Найди 20 фото Праги",20)]:
            self.assertEqual(img.quantity(query),want,query)
            self.assertEqual(img.subject(query),"Prague",query)
        self.assertIsNone(img.quantity("Найди фото Праги 2024 года"))
        self.assertIsNone(img.subject("Не ищи фотографии Праги"))
        self.assertEqual(img.quantity("Найди 23 фото Праги"),23)
    @unittest.skipUnless(live,"requires Internet")
    def test_preview(self):
        with tempfile.TemporaryDirectory() as t:
            for topic,count in [("Prague",5),("London",1)]:
                photos=img.search(t,topic,threading.Event(),count)
                print(topic,count,"->",len(photos))
                self.assertEqual(len(set(p["id"] for p in photos)),count)
                for p in photos:
                    self.assertTrue(p['by'] and p['license'] and p['url'].startswith("https://"))
                    self.assertTrue(img.preview(t,p['id'])["jpg"].startswith('/9j/'))
if __name__=="__main__":unittest.main(argv=[sys.argv[0]],verbosity=2)
