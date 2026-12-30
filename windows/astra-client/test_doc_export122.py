"""Verify exported sources and the Aurora document action contract without user sessions."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parent
SRC=ROOT/"out/win122/release" if "--stage" in sys.argv else ROOT
sys.path[:0]=[str(SRC),str(ROOT),str(ROOT/"shared"),str(ROOT/"out/win122/release"),str(ROOT.parent)]
import documents117 as docs
assert Path(docs.__file__).resolve().parent==SRC


def ref(n):
    return {"title":f"Обзор {n}","url":f"https://example.org/document/{n}"}


def read(home,f):
    file=docs.resolve_file(home,f["name"],f["sha256"])
    if file.suffix==".docx":
        with zipfile.ZipFile(file) as z:
            doc=ET.fromstring(z.read("word/document.xml"))
            rel=ET.fromstring(z.read("word/_rels/document.xml.rels"))
            links=[a.get("Target") for a in rel if a.get("TargetMode")=="External"]
            return "\n".join(doc.itertext()),links
    return file.read_text("utf-8-sig"),None


class DocumentUse(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home=Path(t.name)

    def test_chapter_use_and_direct_document(self):
        for language,prefix in [("ru","Глава"),("uk","Розділ")]:
            d=docs.start_draft(self.home,"Прага",3,language=language)["id"]
            for n in range(1,4):
                refs=docs.annotate_sources([ref(n),ref(n)],language,n)
                self.assertEqual(len(refs),1)
                docs.add_chapter(self.home,d,"",f"Обзор №{n}",refs)
            for fmt in ["docx","md","txt"]:
                with self.subTest(fmt=fmt,language=language):
                    data,links=read(self.home,docs.export_draft(self.home,d,fmt))
                    if links is not None:self.assertEqual(links,[ref(n)["url"] for n in range(1,4)])
                    for n in range(1,4):
                        note=docs.annotate_sources([ref(n)],language,n)[0]["note"]
                        self.assertTrue(note.startswith(f"{prefix} {n} · "))
                        self.assertEqual(data.count(note),1)
                        self.assertLess(data.index(ref(n)["url"]),data.index(note))
                    marker="Добір матеріалів" if language=="uk" else "Подбор материалов"
                    entry=docs.save_document(self.home,"Прага","Текст",[dict(ref(1),note=marker)],fmt,language)
                    self.assertIn(marker,read(self.home,entry)[0])

    def test_sanitized_metadata(self):
        self.assertEqual(docs.annotate_sources([dict(ref(1),note="password=bad"),dict(ref(2),url="file:///tmp/x")]),[])
        note=docs.annotate_sources([dict(ref(1),note="Глава 1 · Сопоставление")],"ru",3)[0]["note"]
        self.assertEqual(note,"Глава 3 · Сопоставление")

    def test_context_two_chapters_and_repeated_source(self):
        d=docs.start_draft(self.home,"Книга",4)["id"]
        self.assertEqual(docs.draft_context(self.home,d),{"prior":"","sources":[]})
        for n in range(1,4):
            docs.add_chapter(self.home,d,"",f"Начало {n} "+"параграф "*500+f"Итог {n}",[ref(1)])
        ctx=docs.draft_context(self.home,d)
        self.assertNotIn("Итог 1",ctx["prior"])
        self.assertLessEqual(len(ctx["prior"]),1200)
        self.assertEqual(len(ctx["sources"]),2)
        for i in [2,3]:
            item=ctx["sources"][i-2]
            self.assertEqual(set(item),{"title","url","note"})
            self.assertTrue(item["note"].startswith(f"Глава {i} · "))
            self.assertIn(f"Начало {i}",ctx["prior"])
            self.assertIn(f"Итог {i}",ctx["prior"])

    def test_privacy_before_truncation(self):
        for body,r in [("abc "*500+"test@example.org "+"xyz "*500,ref(1)),
                       ("Текст",dict(ref(1),url="https://example.org/u/name%40example.org")),
                       ("Текст",dict(ref(1),note="test@example.org"))]:
            d=docs.start_draft(self.home,"Черновик",2)["id"]
            docs.add_chapter(self.home,d,"",body,[r])
            with self.assertRaises(ValueError) as err:docs.draft_context(self.home,d)
            self.assertNotIn("example.org",str(err.exception))

    def test_buttons_js_vm_and_parser(self):
        # Execute actual Aurora format() in a tiny DOM substitute. A real user click
        # in WebView2 is tested separately. The test only checks the submitted data.
        script=r"""
const vm=require('node:vm'),assert=require('node:assert/strict');
const src=require('node:fs').readFileSync(process.argv[2],"utf8");
const node=(tag,text,click)=>({tag,text,click,children:[],append(...args){this.children.push(...args)}});
let sent=[],draft={value:"Мой текст не отправляй"}, messages=[];
const f={draft,messages:{},send:{requestSubmit(){sent.push(draft.value);draft.value=""}}};
const c={node,$:id=>f[id],document:{createTextNode:t=>node("text",t)},working:false,
         sessions:[{id:"s",messages}],sid:"s",notice:()=>{}};
vm.runInNewContext(src.slice(src.indexOf(" function inline("),src.indexOf(" function level(")),c);
function render(m){
 const el=node("root");messages.push(m);c.format(el,m);return el.children.at(-1).children
}
for(const language of ["ru","uk"]){
 for(const needsTopic of [false,true]){
   const m={role:"assistant",text:"Тест",draft:"d",language,remaining:1,needsTopic,
            sources:[{title:"来源",url:"https://example.org/",note:"<b>Статистика</b>"}]};
   const tools=render(m),b=tools.find(t=>t.text===(language==="uk"?"Наступний розділ":"Следующая глава"));
   const source=tools.find(t=>t.title==="https://example.org/");
   assert.equal(source.className,"source120");
   assert.deepEqual(source.children.slice(0,3).map(n=>[n.tag,n.text]),[
     ["strong","↗ 来源"],["text","\n"],["small","<b>Статистика</b>"]
   ]);
   assert.equal(source.children[2].children.length,0);
   assert.equal(source.children.filter(n=>n.text==="<b>Статистика</b>").length,1);
   b.click({isTrusted:true});assert.equal(draft.value,"Мой текст не отправляй");
 }
}
const m={role:"assistant",text:"Тест",draftOffer:true};
const b=render(m).find(t=>t.text==="Сделать черновик без источников");
b.click({isTrusted:false});c.working=true;b.click({isTrusted:true});c.working=false;
b.click({isTrusted:true});assert.equal(draft.value,"Мой текст не отправляй");
messages.push({});b.click({isTrusted:true});
assert.equal(sent.length,5);process.stdout.write(JSON.stringify(sent));
"""
        output=subprocess.run(["node","-",str(SRC/"web/aurora.js")],input=script,encoding="utf-8",stdout=subprocess.PIPE,timeout=12,check=True)
        sent=json.loads(output.stdout)
        self.assertEqual(sent[-1],"Да, сделай черновик без источников")
        for i,phrase in enumerate(sent[:-1]):
            req=docs.parse_request(phrase)
            self.assertEqual((req["action"],req["topic"],req["language"]),("append","","ru" if i<2 else "uk"))


if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]],verbosity=2)
