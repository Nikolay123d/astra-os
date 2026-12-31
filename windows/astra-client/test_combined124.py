"""Offline test of client dispatch, document + photo and independent search telemetry."""
import unittest
from unittest.mock import patch
import test_docflow1221 as doc

class Combined(doc.Flow):
    def test_caption(self):
        def catalog(home,subject,cancel,count,progress):
            self.assertEqual((subject,count),("wind turbine",1))
            progress(0,dict(provider="photo_category",http_status=200,raw_count=3,count=1,
                            request_url="https://commons.wikimedia.org/w/api.php?action=query"))
            progress(1,None)
            return [dict(id="a"*64,url="https://commons.wikimedia.org/wiki/File:Wind.jpg")]
        with patch.object(doc.w.images,"search",side_effect=catalog):
            m=self.send(doc.COMMAND+"\nФото до документа: wind turbine")
        self.completed(m)
        self.assertEqual(len(m["pictures"]),1)
        self.assertEqual(len(m["sources"]),1)
        self.assertEqual(self.calls,[1,2,3])
        events=[p for p in self.progress if p.get("kind")=="both"]
        self.assertIn("photos",[p["document119"] for p in events])
        self.assertEqual(events[-1]["done"],3)
        self.assertIn("commons.wikimedia.org",events[-1]["providers"][0]["request_url"])
        self.assertNotIn("wind.md",events[-1]["providers"][0]["request_url"])

    def test_no_network(self):
        with patch.object(doc.w.images,"search") as photo:
            self.send(doc.COMMAND+"\nФото до документа: wind turbine",online=False)
            photo.assert_not_called()

    def test_ending(self):
        for lang,original,heading in (("ru","### **Выводы**","Выводы"),("uk","**Висновки:**","Висновки"),("en","**Conclusions:**","Conclusions")):
            text="First.\n"+original+("\n" if lang=="ru" else " ")+"Last."
            self.assertEqual(doc.w._finish_heading124(text,lang),"First.\n### "+heading+"\nLast.")
        self.assertEqual(doc.w._finish_heading124("Нет заключения.","ru"),"Нет заключения.")

    def test_photo_filter(self):
        def row(name,summary):
            return dict(title="File:"+name+".jpg",imageinfo=[dict(extmetadata={"ImageDescription":{"value":summary}})])
        with patch.object(doc.w.images,"_query",return_value=[row("a","Projected S-curve of sales"),
                row("b","A <b>bar chart</b> for 2026"),row("c","A tram at sunset")]):
            rows=doc.w.images._candidates("category","Trams",10)
            self.assertEqual([r["title"] for r in rows],["File:c.jpg"])

    def test_topic_priority(self):
        rows=[dict(title=s,id=str(i),category="photograph") for i,s in enumerate(
            ("Classic tram proposal","Tram charging station","A city tram"))]
        with patch.object(doc.w.images,"fetch",return_value=doc.json.dumps({"results":rows})):
            best=doc.w.images._candidates("openverse","tram",3)[0]
            self.assertEqual(best["title"],"A city tram")

    def test_alias(self):
        tasks=doc.w.lookup._extra_tasks1223("Вітрова енергія (wind power) у містах")
        self.assertTrue(any("en.wikipedia.org/" in t[2] and "wind" in t[2] for t in tasks))

if __name__=="__main__":
    tests=unittest.TestSuite(Combined("test_"+n) for n in ("caption","no_network","alias","ending","photo_filter","topic_priority"))
    raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful())
