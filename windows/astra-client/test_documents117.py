"""Use python -B -X utf8 -m unittest -v test_documents117 in astra-client. No network."""
import concurrent.futures
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.path.extend(str(p) for p in (ROOT/"shared",ROOT/"out/win116/release",ROOT.parent))
import documents117 as docs


SOURCE={"title":"Опис <проєкту> & дослідження","url":"https://example.org/study?ref=2&lang=uk"}


class Routing(unittest.TestCase):
    def test_create(self):
        examples=[
            ("Астра, создай документ Word на тему Солнечная энергия на 12 страниц с источниками",
             "Солнечная энергия","ru","docx",12,0,0),
            ("Сделай отчёт о погоде в Праге в формате DOCX","погоде в Праге","ru","docx",0,0,0),
            ("Підготуй мені курсову роботу на тему «Енергія вітру» обсягом 12 сторінок із 5 розділів",
             "Енергія вітру","uk","docx",12,0,5),
            ("Створи текстовий файл про Львів на три сторінки з джерелами","Львів","uk","txt",3,0,0),
            ("Напиши реферат про Землю на две тысячи слов","Землю","ru","docx",0,2000,0),
            ("Подготовь курсовую работу по истории Византии на 60 страниц по главам",
             "истории Византии","ru","docx",60,0,0),
            ("Склади звіт про Київ на 1 500 слів","Київ","uk","docx",0,1500,0),
            ("Сделай доклад на двадцать пять страниц о Марсе со ссылками на первоисточники",
             "Марсе","ru","docx",25,0,0),
            ("Підготуй текстовий документ про Львів із джерелами","Львів","uk","txt",0,0,0),
            ("Подготовь большую работу по теме математика на 100 страниц",
             "математика","ru","docx",100,0,0),
        ]
        for request,topic,language,fmt,pages,words,chapters in examples:
            with self.subTest(request=request):
                self.assertEqual(docs.parse_request(request),dict(action="create",topic=topic,language=language,
                    format=fmt,pages=pages,words=words,chapters=chapters))

    def test_actions(self):
        for request,action in [
                ("Збережи попередню відповідь у форматі TXT","export"),
                ("Сделай из этого ответа документ DOCX","export"),
                ("Сохрани последний ответ в файл txt","export"),
                ("Запиши предыдущий ответ в ворд","export"),
                ("Продолжи документ","append"),
                ("Додай наступний розділ","append"),
                ("Какие главы уже готовы?","status"),
                ("Скільки розділів уже написано?","status")]:
            with self.subTest(request=request):
                spec=docs.parse_request(request)
                self.assertEqual(spec["action"],action)
                self.assertEqual(spec["topic"],"")
        for q in ["Открой папку с документами","Как сделать документ в Word?","Сколько страниц в книге?",
                  "Не создавай документ","Не сохрани это в файл","Сделай ход","Какая погода в Праге?"]:
            self.assertIsNone(docs.parse_request(q),q)


class Files(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home=Path(folder.name).resolve()
        self.folder=self.home/"Documents117"
        for target in ("socket.getaddrinfo","socket.socket.connect","subprocess.Popen","os.system"):
            hook=patch(target,side_effect=AssertionError("External activity forbidden"))
            hook.start()
            self.addCleanup(hook.stop)

    def resolve(self,meta):
        path=docs.resolve_file(self.home,meta["name"],meta["sha256"])
        self.assertEqual(path.parent,self.folder)
        self.assertEqual(path.stat().st_size,meta["size"])
        self.assertEqual(path,Path(meta["path"]))
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),meta["sha256"])
        return path

    def doc(self,meta):
        with zipfile.ZipFile(self.resolve(meta)) as doc:
            self.assertIsNone(doc.testzip())
            for path in doc.namelist():
                ET.fromstring(doc.read(path))
            root=ET.fromstring(doc.read("word/document.xml"))
            rels=ET.fromstring(doc.read("word/_rels/document.xml.rels"))
            return root,{r.get("Id"):r.get("Target") for r in rels if r.get("TargetMode")=="External"}

    def test_real_docx_citations(self):
        sources=[SOURCE,SOURCE,None,{"url":"file:///private"},{"url":"https://localhost/private"},
                 {"url":"javascript:alert(1)"},{"url":"https://example.org/?token=hidden"},
                 {"url":"https://user:pass@example.org/"},{"url":"https://127.0.0.1/test"}]
        meta=docs.save_document(self.home,"Київ і Прага","# Назва\n\n## Факти\nВітер < 9 & дощ.",sources,language="uk")
        self.assertEqual(meta["sources"],1)
        root,rels=self.doc(meta)
        self.assertEqual(list(rels.values()),[SOURCE["url"]])
        links=root.findall(".//{*}hyperlink")
        self.assertEqual(len(links),1)
        self.assertEqual(rels[links[0].get("{"+docs._R+"}id")],SOURCE["url"])
        body="".join(root.itertext())
        self.assertIn("Вітер < 9 & дощ.",body)
        self.assertIn("Джерела",body)
        self.assertIn(SOURCE["title"],body)
        self.assertNotIn("hidden",body)
        self.assertGreaterEqual(len(root.findall(".//{*}pStyle")),5)

    def test_no_invented_citations_long_text(self):
        content="Раздел про нейронные сети. "*5000+"КОНЕЦ"
        meta=docs.save_document(self.home,"Исследование",content)
        root,links=self.doc(meta)
        self.assertFalse(links)
        self.assertEqual(meta["sources"],0)
        self.assertEqual("".join(root.itertext()),"Исследование"+content)
        self.assertEqual(meta["words"],20001)

    def test_unicode_text_uniqueness(self):
        args=(self.home,'../папка/Йога: №1', 'Текст українською.\n- Прага 🌤️',[SOURCE],"txt")
        one,two=docs.save_document(*args),docs.save_document(*args)
        self.assertNotEqual(one["name"],two["name"])
        self.assertEqual(self.resolve(one).read_bytes(),self.resolve(two).read_bytes())
        body=self.resolve(one).read_text("utf-8-sig")
        self.assertIn("Текст українською.",body)
        self.assertIn("Прага 🌤️",body)
        self.assertIn(SOURCE["url"],body)

    def test_tamper(self):
        meta=docs.save_document(self.home,"Сводка","Заголовок","",fmt="txt")
        path=self.resolve(meta)
        for name in ("../"+path.name, path.name+":suffix",str(path),path.stem+".exe"):
            with self.assertRaises(ValueError):
                docs.resolve_file(self.home,name,meta["sha256"])
        with self.assertRaises(ValueError):
            docs.resolve_file(self.home,path.name,"0"*64)
        os.link(path,path.with_suffix(".alias"))
        with self.assertRaises(ValueError):
            docs.resolve_file(self.home,path.name,meta["sha256"])
        path.with_suffix(".alias").unlink()
        path.write_text("замена","utf8")
        with self.assertRaises(ValueError):
            docs.resolve_file(self.home,path.name,meta["sha256"])

    def test_reject_secrets(self):
        for text in ("мой пароль 12345","пароль: приватно","password=secret","Bearer confidential",
                     "https://a.example.org/page?%74oken=private","пін-код: 3456"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    docs.save_document(self.home,"Сводка",text)
        for fmt in ("pdf","../docx","docm"):
            with self.assertRaises(ValueError):
                docs.save_document(self.home,"Текст","Безопасно",fmt=fmt)
        self.assertFalse(self.folder.exists())

    def test_draft(self):
        plan=docs.start_draft(self.home,"Технології",["Методи","Практика"],language="uk")
        key=plan["id"]
        self.assertEqual(plan["next"],"Методи")
        with self.assertRaises(ValueError):
            docs.export_draft(self.home,key)
        one=docs.add_chapter(self.home,key,"Методи","Перший розділ",[SOURCE])
        self.assertEqual((one["completed"],one["remaining"],one["next"]),(1,1,"Практика"))
        encrypted=next(self.folder.glob("*.dpapi")).read_bytes()
        self.assertNotIn("Перший розділ".encode(),encrypted)
        self.assertNotIn(SOURCE["url"].encode(),encrypted)
        self.assertEqual(docs.draft_status(self.home,key),one)
        txt=self.resolve(docs.export_draft(self.home,key,"txt")).read_text("utf-8-sig")
        self.assertIn("Чернетка",txt)
        self.assertNotIn("Практика",txt)
        with self.assertRaises(ValueError):
            docs.add_chapter(self.home,key,"Практика","пароль: приватно")
        self.assertEqual(docs.draft_status(self.home,key),one)
        two=docs.add_chapter(self.home,key,"Практика","Другий розділ")
        self.assertEqual((two["completed"],two["remaining"],two["next"]),(2,0,""))
        root,refs=self.doc(docs.export_draft(self.home,key))
        self.assertEqual(len(refs),1)
        self.assertIn("Другий розділ","".join(root.itertext()))
        self.assertNotIn("Чернетка","".join(root.itertext()))
        self.assertEqual(len(root.findall(".//{*}pageBreakBefore")),1)
        with self.assertRaises(ValueError):
            docs.add_chapter(self.home,key,"Фінал","Забагато")

    def test_serial_append(self):
        key=docs.start_draft(self.home,"Исследование",4)["id"]
        def append(i):
            return docs.add_chapter(self.home,key,"Задача "+str(i),"Глава номер "+str(i))
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(append,range(4)))
        self.assertEqual(sorted(row["completed"] for row in results),[1,2,3,4])
        self.assertEqual(len(set(docs.draft_status(self.home,key)["chapters"])),4)
        with self.assertRaises(ValueError):
            docs.draft_status(self.home,"../"+key)


if __name__=="__main__":
    unittest.main()
