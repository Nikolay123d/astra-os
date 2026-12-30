"""Exercise the chat path using an isolated profile, real public sources, no user API credentials."""
import os,sys,unittest,tempfile,hashlib,zipfile,json
from pathlib import Path
C=Path(__file__).resolve().parent
stage=C/"out/win122/release"
assert (stage/"client.py").is_file(), "Stage RC12 first"
sys.path[:0]=[str(stage),str(C),str(C.parent)]
import client, documents117 as docs, images117 as imgs
import works117
from unittest.mock import patch
class Chat(unittest.TestCase):
    def setUp(self):
        self.home=tempfile.TemporaryDirectory()
        self.path=Path(self.home.name)
        self.app=client.Client(self.path)
        self.n=0; self.session=""
    def tearDown(self):
        self.app.local.close()
        self.app.asr.close()
        self.home.cleanup()
    def call(self,text,online=True):
        self.n+=1
        data=self.app.handle(dict(i=self.n,op="chat",text=text,sid=self.session,online=online))
        self.assertIn("session",data)
        self.session=data["session"]["id"]
        return data["session"]["messages"][-1]
    def enter(self):self.app.handle(dict(op="commands"))
    def test_gate(self):
        self.assertFalse(self.app.describe()["entered"])
        self.assertIn("error",self.app.handle(dict(op="enter",order=list(client.REGISTRY))))
        self.assertFalse(self.app.unlocked)
        self.assertIn("error",self.app.handle(dict(op="mode",mode="local")))
        self.assertIn("error",self.app.handle(dict(op="chat",text="4 + 3")))
        self.enter()
        self.assertFalse(self.app.describe()["ready"])
        self.assertEqual(self.call("4 + 3",False)["text"],"7")
        self.assertIn("error",self.app.handle(dict(op="chat",text="Сочини стих про кота",i=100)))
    def test_private(self):
        self.enter()
        for line in ("Найди фотографии Праги и пришли в чат","Напиши документ о Праге с источниками"):
            r=self.call(line,False)
            self.assertIn("разреши интернет",r["text"])
            self.assertNotIn("file",r)
            self.assertNotIn("pictures",r)
        self.assertEqual(self.app.handle(dict(op="thumb117",key="../abc")),{})
    def test_weather_export(self):
        self.enter()
        self.assertIn("города",self.call("прогноз погоды на завтра")["text"])
        r=self.call("прага")
        self.assertTrue(r['text'].startswith("Прага,"),r["text"][:80])
        self.assertTrue(r["sources"][0]["url"].startswith("https://api.open-meteo.com/"))
        f=self.call("Сохрани ответ в TXT",False)["file"]
        self.assertEqual(f["format"],"txt")
        buf=docs.resolve_file(self.path,f["name"],f["sha256"]).read_text('utf-8-sig')
        self.assertIn("Прага",buf);self.assertNotIn("open-meteo.com",buf)
    def test_docx(self):
        self.enter()
        r=self.call("Подготовь документ на тему квантовая запутанность с источниками")
        self.assertIn("file",r,r["text"])
        f=r["file"]
        self.assertNotIn("path",f)
        self.assertGreater(f["sources"],0)
        with zipfile.ZipFile(docs.resolve_file(self.path,f["name"],f["sha256"])) as z:
            self.assertNotIn("https://",z.read('word/_rels/document.xml.rels').decode())
        self.assertTrue(r["sources"][0]["url"].startswith("https://"))
        self.assertIn("Подборка",r["text"])
    def test_pictures(self):
        self.enter()
        r=self.call("Найди фотографии Праги и пришли в чат")
        self.assertTrue(r.get("pictures"),r["text"])
        for p in r["pictures"]:
            self.assertTrue(p['by'] and p['license'] and p['url'].startswith("https://"))
            img=self.app.handle(dict(op="thumb117",key=p["id"]))
            self.assertTrue(img["jpg"].startswith('/9j/'))
    def test_picture_delivery_and_negation(self):
        self.enter()
        def direct(t):
            return works117.produce(self.app,dict(i=1,text=t,online=True),[],"commands")
        with patch.object(imgs,"search",return_value=[{"title":"Praha"}]) as search:
            for t in ("Найди фотографии Праги и пришли в чат","Знайди фото Праги та надішли у чат"):
                r=direct(t)
                self.assertIn("pictures",r[1])
                self.assertNotIn("file",r[1])
            self.assertEqual(search.call_count,2)
            search.reset_mock()
            for t in ("Не ищи фотографии Праги и не присылай в чат",
                      "Найди фотографии Праги и пришли в чат только текст",
                      "Найди фото Праги и пришли в чат без фотографий",
                      "Знайди фото Праги та надішли у чат лише текст",
                      "Не шукай фото Праги та не надсилай у чат",
                      "Напиши статью о Праге, пришли в чат без файла"):
                result=direct(t)
                self.assertFalse(result and ("file" in result[1] or "pictures" in result[1]),t)
            search.assert_not_called()
if __name__=="__main__":unittest.main(argv=[sys.argv[0]],verbosity=2)
