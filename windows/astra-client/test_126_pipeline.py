"""Cross-layer regressions. Temporary stores, no network and no account data."""
import json, threading, unittest
from unittest.mock import patch, Mock
from types import SimpleNamespace
import test_docflow1221 as documents
import test_resourceflow125 as resources
import works117 as w
import imageproviders125 as api

COMBINED="""Сделай аналитический документ для скачивания (чистый Markdown, 700–950 слов) и подбери/сгенерируй к нему один уместный визуал.
Файл: travel.md
Тема: «Развитие городского транспорта в Европе».
3. Для визуала: если нет активного ключа/квоты на генерацию картинок — предложи подключить сервис(ы) каскадом или продолжить без картинки.
4. Доведи документ до 3/3 за один проход: полный H1, 3 раздела, Markdown-таблица сравнения."""

POLICY="""Создай файл fleet.md для скачивания. 750–950 слов.
Тема: «Речной флот и морские перевозки»
Минимум 4 РАЗНЫХ источника.
Раздел 1. Задачи речного флота.
Раздел 2. Сравнительная таблица: Оператор | Регион | Назначение.
Раздел 3. Риски и короткий вывод.
5. Визуал: если ключа генерации картинок нет — предложи lazy-BYOK карточку в чате или пропусти визуал, но не пиши тех-заметки в конце .md.
В ответе в чате:
- Покажи в чате карточку подключения."""

class Contract(unittest.TestCase):
    def test_general_references_do_not_cover_every_subtopic(self):
        query=w.lookup.document_query("Сравнение сенсоров (XZR/YFB)")
        studies=[dict(title="Сенсоры XZR",excerpt="Техническое описание сенсоров XZR.")]
        self.assertEqual(w.lookup.missing_aspects(query,studies),["YFB"])
    def test_catalog_selects_available_text_model(self):
        c=documents.client
        # The catalog has one preferred model which does not support text, and
        # one available model. The probe must use the latter.
        settings={"models":[dict(name="models/"+n,supportedGenerationMethods=methods)
            for n,methods in zip(c.GEMINI_CANDIDATES,[["embedContent"],["generateContent"]])]}
        with patch.dict(c.api.PROVIDERS),patch.dict(c.LABELS),patch.object(c.api,"build_opener") as opener:
            opener.return_value.open.return_value.__enter__.return_value.read.return_value=json.dumps(settings).encode()
            fake=SimpleNamespace(s=SimpleNamespace(load=lambda:{},ledger=SimpleNamespace(rows={},budget_reset=lambda row:False,record=Mock())))
            with patch.object(c.api,"call",return_value=("ok","")):
                c.Client.verify(fake,"gemini","probe")
            self.assertEqual(c.api.PROVIDERS["gemini"][2],c.GEMINI_CANDIDATES[1])
    def test_delivery_is_not_a_comparison_dimension(self):
        spec=w.docs.parse_request(POLICY)
        self.assertIsNotNone(spec)
        self.assertFalse(spec.get("chat"))
        plan=w._size_plan(POLICY,spec)
        self.assertNotIn("BYOK",str(plan["criteria"]))
        self.assertNotIn("карточку",w.document_task(POLICY))
        self.assertEqual((plan["low"],plan["high"]),(750,950))
        self.assertEqual(w._source_minimum(POLICY),4)
        self.assertIsNone(w.companion(POLICY,spec))
    def test_genuine_compare_byok(self):
        contents=w.document_task("Напиши статью о BYOK с таблицей сравнения.\n"+POLICY)
        self.assertIn("BYOK",dict(w.ed.criteria(contents)))
    def test_stale_auto_title_but_not_custom_titles(self):
        first="Что такое капиллярный эффект?"
        turns=[dict(role="user",text=first),dict(role="assistant",text="..."),
               dict(role="user",text=COMBINED),dict(role="assistant",file=dict(suggested="travel.md"))]
        rows=[dict(title=t,messages=turns) for t in (first,"Мои исследования")]
        w.restore_document_titles(rows)
        self.assertIn("Развитие городского транспорта",rows[0]["title"])
        self.assertEqual(rows[1]["title"],"Мои исследования")
        self.assertEqual(turns[0]["text"],first)
    def test_unconditional_opt_out(self):
        for line in ["Не генерируй картинку.", "Без картинок.", "Не создавай изображение."]:
            text=COMBINED+"\n"+line
            self.assertIsNone(w.companion(text,w.docs.parse_request(text)))
    def test_reviewer_validates_before_accepting_provider(self):
        accept=lambda s:s=="valid"
        fake=SimpleNamespace(load=lambda:True,answer=Mock(return_value=("gemini","valid")))
        self.assertEqual(w.ClientStore.review_document(fake,"{}",threading.Event(),accept),"valid")
        self.assertIs(fake.answer.call_args.kwargs["accept"],accept)
    def test_wait_for_one_accepted_job_is_bounded(self):
        for invalid in [None,"1",float("inf"),False,-50,0]:
            self.assertEqual(api._queue_window(0,300,10,invalid),(300,api._POLL))
        self.assertEqual(api._queue_window(0,300,10,1291),(1391,15))
        self.assertEqual(api._queue_window(0,1391,20,45),(1391,3))
        self.assertEqual(api._queue_window(0,300,299,999999),(1800,15))

    def test_queue_deadline_while_polling_does_not_resubmit(self):
        requests=[]
        stamp=[0]
        def transport(host,path,*args,**kwargs):
            requests.append(path)
            if path==api._SUBMIT:return b'{"id":"00000000-1111-2222-3333-444444444444"}'
            if kwargs.get("delete"):return b""
            stamp[0]=api._QUEUE_LIMIT+1
            raise ValueError(api._UNKNOWN)
        with patch.object(api.time,"monotonic",side_effect=lambda:stamp[0]),patch.object(api,"_POLL",0),patch.object(api,"_request",side_effect=transport):
            with self.assertRaises(api.QueueExpired):api._horde("","test",None,anonymous=True)
        self.assertEqual(requests.count(api._SUBMIT),1)
        self.assertTrue(requests[-1].startswith(api._STATUS))

    def test_queue_does_not_expose_raw_response(self):
        replies=[{"id":"00000000-1111-2222-3333-444444444444"},
                 {"done":False,"queue_position":9,"wait_time":40,"msg":"untrusted"},
                 {"done":False,"queue_position":"<script>","wait_time":-1},
                 {"done":True},{"done":True}]
        stream=[]
        with patch.object(api,"_POLL",0),patch.object(api,"_horde_picture",return_value=b"data"),patch.object(
                api,"_request",side_effect=[json.dumps(r).encode() for r in replies]) as net:
            self.assertEqual(api._horde("","test",None,anonymous=True,on_queue=stream.append),b"data")
            self.assertEqual(stream,[dict(queue_position=9,wait_time=40)])
            self.assertEqual(sum(call.args[1]==api._SUBMIT for call in net.call_args_list),1)

class Delivery(unittest.TestCase):
    setUp=resources.Flow.setUp
    send=resources.Flow.send
    resume=resources.Flow.resume
    def test_optional_image_without_key_skip_does_not_rewrite_file(self):
        expected={"name":"travel.md","sha256":"9"*64}
        warning="ИИ может ошибаться. Проверьте документ."
        with patch.object(w,"produce",return_value=("Готово.\n\n"+warning,dict(file=expected))) as export:
            first=self.send(COMBINED)
            row=first["session"]; answer=row["messages"][-1]
            self.assertIn("Развитие",row["title"])
            self.assertEqual(answer["resourceRequest"]["layer"],"images")
            self.assertTrue(answer["text"].endswith(warning))
            done=self.resume(first,action="skip")["session"]["messages"][-1]
            self.assertEqual(done["file"],expected)
            self.assertNotIn("resourceRequest",done)
            self.make.assert_not_called();export.assert_called_once()

class Chapters(unittest.TestCase):
    setUp=documents.Flow.setUp
    send=documents.Flow.send
    answer=documents.Flow.answer
    def test_one_domain_and_three_completed_chapters(self):
        msg=self.send(documents.COMMAND)
        self.assertEqual(msg["document"],dict(done=3,planned=3))
        self.assertEqual(msg["sourceShortfall"]["domains"],1)
        self.assertEqual(msg["evidenceCoverage"]["requiredDomains"],3)
        self.assertTrue(msg["text"].split("\n")[-1].startswith("ШІ може помилятися."))
    def test_partial_names_last_unavailable_provider(self):
        def limit(*args,accept,**kw):
            if self.calls:
                self.a.s.resources125.record("llm","groq",429)
                self.a.order=lambda:[]
                return None
            return self.answer(*args,accept=accept,**kw)
        self.a.s.answer=limit
        msg=self.send(documents.COMMAND)
        self.assertEqual(msg["document"],dict(done=1,planned=3))
        self.assertEqual(msg["toolStatus"]["export"],"partial")
        self.assertIn("429",msg["text"])
        self.assertTrue(any(x.get("http")==429 and x["provider"]=="groq" for x in msg["sourceManifest"]["review"]))
    def test_rewrite_after_bad_answer_with_an_exhausted_slot(self):
        calls=[]
        def rejected(*args,accept,**kw):
            calls.append(1)
            if len(calls)==1:
                self.a.s.document_codes.add("429")
                self.assertFalse(accept("I cannot comply."))
                return None
            return self.answer(*args,accept=accept,**kw)
        self.a.s.answer=rejected
        msg=self.send(documents.COMMAND)
        self.assertEqual(msg["document"],dict(done=3,planned=3))
        self.assertEqual(len(calls),4)
        self.assertEqual(msg["sourceManifest"]["review"][0]["status"],"rejected")

if __name__=="__main__":unittest.main()
