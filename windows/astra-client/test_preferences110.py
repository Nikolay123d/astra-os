"""Run on Windows from astra-client with python -B -X utf8 -m unittest -v test_preferences110.

Use fresh client sources, dependencies from pack110 and a throwaway DPAPI profile.
No microphone, external HTTP, user profile or model downloads.
"""
import base64
import datetime
import io
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parent
sys.path.insert(1, str(ROOT / "out/win110/release"))
import client
import preferences
import memory_store as ms
from PIL import Image


def photo(fmt="PNG"):
    image = Image.new("RGB", (1700, 850), "#155f87")
    buf = io.BytesIO()
    image.save(buf, fmt)
    return dict(name=r"C:\test\album\sample." + fmt.lower(),
                src="data:image/" + fmt.lower() + ";base64," + base64.b64encode(buf.getvalue()).decode())


class ProfileTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.c = client.Client(self.home)
        self.c.local.reply = Mock(return_value="local-only reply")
        self.c.s.answer = Mock(return_value=("groq", "cloud reply"))
        self.c.local.name = "test GGUF"
        self.assertTrue(self.mode("local")["entered"])

    def mode(self, name):
        return self.c.handle(dict(op="mode", mode=name))

    def memory(self, **args):
        return self.c.handle(dict(op="memory", **args))

    def ask(self, text):
        return self.c.handle(dict(op="chat", i=42, text=text, sid="test-thread"))

    def enable_cloud(self):
        self.c.valid.add("groq")
        self.c.order = Mock(return_value=["groq"])

    def test_isolated_keyless_profile_and_backend_gate(self):
        self.assertEqual(Path(client.__file__).resolve().parent, ROOT)
        self.assertEqual(Path(preferences.__file__).resolve().parent, ROOT)
        self.assertIn("error", self.mode("hybrid"))
        self.assertIn("error", self.mode("cloud"))
        self.assertIn("error", self.mode("invalid"))
        self.assertEqual(self.c.mode, "local")
        self.assertFalse(self.c.s.monitoring)
        self.assertFalse(self.c.s.load())
        self.assertIn("session", self.ask("Привет"))
        self.c.s.answer.assert_not_called()

    def test_dpapi_profile_and_previous_snapshot(self):
        key = "gsk_unused_fixture_only_12345678"
        with patch.object(self.c, "verify", return_value="OK"):
            self.assertEqual(self.c.test("groq", key, "")["status"], "OK")
        self.assertTrue(self.c.enter(list(client.REGISTRY))["entered"])
        self.mode("local")
        role = dict(persona="Астра-помощница", story="Изучала океан", style="Поэтично", scenario="О путешествиях")
        self.memory(**role)
        saved = self.memory(photo=photo())["photos"][0]
        self.ask("Меня зовут Пётр")
        self.ask("Морская прогулка")
        restored = client.Client(self.home)
        self.assertEqual(restored.s.load()["groq"], key)
        self.assertEqual(restored.settings["persona"], role)
        self.assertEqual(restored.settings["album"], [saved])
        self.assertEqual(restored.settings["preferences"][0]["text"], "Меня зовут Пётр")
        self.assertEqual(restored.mode, "local")
        self.assertEqual(restored.read(self.home/"previous.dpapi")["album"], [saved])
        disk = b"".join(p.read_bytes() for p in self.home.rglob("*") if p.is_file())
        for marker in (key, *role.values(), "Меня зовут Пётр", "Морская прогулка", saved["name"], saved["src"][:80]):
            self.assertNotIn(marker.encode(), disk)

    def test_preference_opt_out_dedupe_sensitive_and_limit(self):
        self.ask("Астра, запомни, что меня зовут Пётр. Пиши кратко")
        self.ask("My name is Peter. Відповідай українською")
        self.ask("Reply briefly. Я люблю шахматы. Я люблю шахматы")
        items = self.memory()["items"]
        self.assertEqual([x["kind"] for x in items], ["Имя", "Язык", "Подробность", "Предпочтение"])
        self.assertTrue(all(x["private"] for x in items))
        self.ask("Запомни код подтверждения 123456")
        self.assertEqual(self.memory()["items"], items)
        self.memory(enabled=False)
        self.ask("Зови меня Алиса")
        self.assertEqual(self.memory()["items"], items)
        self.assertNotIn("My name is Peter", self.c.local.reply.call_args.args[0][0]["content"])
        self.assertEqual(len(self.memory(enabled=True, remove=items[0]["id"])["items"]), 3)
        self.assertEqual(self.memory(clear=True)["items"], [])
        self.ask("\n".join(f"Запомни слово {n}" for n in range(50)))
        self.assertEqual(len(self.memory()["items"]), 40)

    def test_role_validation_and_reset(self):
        original = self.memory()["defaults"]
        self.memory(style="С иронией")
        for field, limit in preferences.LIMITS.items():
            self.assertIn("error", self.memory(**{field: "ж" * (limit+1)}))
        self.assertIn("error", self.memory(persona="Новый образ", style="Мой пароль 321"))
        self.assertEqual(self.memory()["persona"], original["persona"])
        self.assertEqual(self.memory()["style"], "С иронией")
        reset = self.memory(reset=True)
        self.assertEqual({k: reset[k] for k in original}, original)

    def test_gallery_format_resize_limit_and_remove(self):
        first = self.memory(photo=photo())["photos"][0]
        self.assertEqual(first["name"], "sample.png")
        with Image.open(io.BytesIO(base64.b64decode(first["src"].split(",")[1]))) as image:
            self.assertEqual((image.format, image.size), ("JPEG", (1152, 576)))
        jpg = photo("JPEG")
        for _ in range(7):
            self.memory(photo=jpg)
        self.assertIn("error", self.memory(photo=jpg))
        self.assertEqual(len(self.memory(removePhoto=first["id"])["photos"]), 7)
        self.assertNotIn(first, client.Client(self.home).settings["album"])

    def test_reject_broken_photos_atomically(self):
        for src in ("file:///photo.jpg", "data:image/jpeg;base64,%%", "data:image/png;base64,eA==",
                    "data:image/png;base64," + "A" * 6990512):
            with self.subTest(length=len(src)):
                self.assertIn("error", self.memory(photo=dict(src=src), style="Несохранённое изменение"))
        self.assertEqual(self.memory()["photos"], [])
        self.assertEqual(self.memory()["style"], preferences.DEFAULTS["style"])

    def test_local_and_hybrid_routing_and_context(self):
        self.enable_cloud()
        self.memory(scenario="Роль экскурсовода", photo=photo())
        self.ask("Я люблю маяки")
        self.c.local.reply.side_effect = TimeoutError
        self.assertIn("error", self.ask("Закрытая тема"))
        self.c.s.answer.assert_not_called()
        self.assertEqual(self.mode("hybrid")["mode"], "hybrid")
        self.c.local.reply.side_effect = None
        self.ask("Ещё одна локальная тема")
        self.c.s.answer.assert_not_called()
        self.c.local.reply.side_effect = TimeoutError
        self.assertIn("session", self.ask("Я люблю парки"))
        prompt = self.c.s.answer.call_args.args[0]
        self.assertIn("Роль экскурсовода", prompt)
        self.assertIn("Я люблю парки", prompt)
        for marker in ("Я люблю маяки", "локальная тема", "local-only reply", "sample.png", "data:image"):
            self.assertNotIn(marker, prompt)
        self.mode("cloud")
        self.c.local.reply.reset_mock()
        self.ask("Какие ещё?")
        self.c.local.reply.assert_not_called()
        public = self.c.s.answer.call_args.args[0]
        self.assertIn("Я люблю парки", public)
        self.assertIn("cloud reply", public)
        self.assertNotIn("Я люблю маяки", public)
        self.assertEqual([x["private"] for x in self.memory()["items"]], [True, False])

    def test_hybrid_stop_never_escalates_or_saves(self):
        self.enable_cloud()
        self.mode("hybrid")
        def stop(messages, cancel):
            self.assertIn("error", self.mode("cloud"))
            self.assertTrue(self.c.handle({"op":"stop"})["ok"])
            self.assertTrue(cancel.is_set())
            raise TimeoutError
        self.c.local.reply.side_effect = stop
        self.assertIn("error", self.ask("Я люблю прогулки"))
        self.c.s.answer.assert_not_called()
        self.assertIsNone(self.c.active)
        self.assertEqual(self.memory()["items"], [])
        self.assertEqual(client.Client(self.home).settings["sessions"], [])

    def test_recall_from_dated_user_messages_is_private(self):
        self.enable_cloud()
        self.mode("cloud")
        day = (datetime.date.today()-datetime.timedelta(days=1)).isoformat()
        self.c.settings["sessions"] = [dict(id="old", title="old", messages=[
            dict(role="user", text="Обсудили кофе", date=day),
            dict(role="assistant", text="Придуманное событие", date=day),
            dict(role="user", text="Пароль 123456", date=day),
            dict(role="user", text="Нет даты")])]
        (self.home/"messages.json").write_text("Выдуманное сообщение", "utf8")
        answer = self.ask("О чём мы вчера говорили?")["session"]["messages"][-1]
        self.assertTrue(answer["private"])
        self.assertIn("Обсудили кофе", answer["text"])
        self.assertIn(day, answer["text"])
        for x in ("Придуманное", "Пароль", "Нет даты", "Выдуманное"):
            self.assertNotIn(x, answer["text"])
        self.assertIn("нет записей", self.ask("Что мы делали позавчера?")["session"]["messages"][-1]["text"])
        self.memory(enabled=False)
        self.assertIn("отключена", self.ask("Что мы делали вчера?")["session"]["messages"][-1]["text"])
        self.c.s.answer.assert_not_called()
        self.c.local.reply.assert_not_called()

    def test_count_only_completed_browser_games(self):
        from chess_tools import chess
        import chess.pgn
        day = datetime.date.today()-datetime.timedelta(days=1)
        folder = self.home/"chess-games"
        folder.mkdir()
        def write(n, raw):
            name = f"opera-{day:%Y%m%d}-121000-{n:06}.pgn"
            (folder/name).write_text(raw, "utf8")
        def pgn(moves):
            board = chess.Board()
            for move in moves.split():
                board.push_san(move)
            game = chess.pgn.Game.from_board(board)
            game.headers.update(Event="Opera · bot", Site="Chess.com", Date=day.strftime("%Y.%m.%d"),
                                White="Astra (Stockfish)", Black="Computer")
            return str(game)+"\n"
        mate = pgn("e4 e5 Qh5 Nc6 Bc4 Nf6 Qxf7#")
        write(0, mate)
        write(1, pgn("f3 e5 g4 Qh4#"))
        write(2, pgn("Nf3 Nf6 Ng1 Ng8 " * 4))
        write(3, pgn("e4"))
        write(4, '[Result "1-0"]')
        write(5, mate.replace("1-0", "0-1"))
        write(6, mate.replace("Qxf7#", "Qxf3"))
        write(7, mate.replace(day.strftime("%Y.%m.%d"), "2001.02.03"))
        write(8, mate.replace("Astra (Stockfish)", "Player"))
        write(9, pgn("e4").replace("*", "1-0"))
        write(10, mate+" " * 500000)
        (folder/f"opera-{day:%Y%m%d}-fake.pgn").write_text(mate,"utf8")
        with patch.dict(sys.modules, {"chess_tools": None}):
            self.assertEqual(list(preferences.finished_games(self.home, day.isoformat())), [])
        answer = self.ask("Сколько партий мы сыграли вчера?")["session"]["messages"][-1]["text"]
        self.assertIn("партий в браузере — 3", answer)
        self.assertIn("Побед белых — 1, чёрных — 1, ничьих — 1", answer)
        self.c.local.reply.assert_not_called()

    def test_explicit_memory_and_recall_after_deleting(self):
        self.enable_cloud()
        self.mode("cloud")
        for request, fragment in [
                ("Запомни, что меня зовут Антон", "Запомнила"),
                ("Как меня зовут?", "Антон"),
                ("Что ты помнишь обо мне?", "Антон")]:
            self.assertIn(fragment, self.ask(request)["session"]["messages"][-1]["text"])
        self.c.s.answer.assert_not_called()
        self.c.local.reply.assert_not_called()
        item = self.memory()["items"][0]
        self.assertTrue(item["private"])
        self.memory(remove=item["id"])
        self.assertNotIn("Антон", self.ask("Как меня зовут?")["session"]["messages"][-1]["text"])
        self.assertNotIn("Антон", self.ask("Что мы обсуждали сегодня?")["session"]["messages"][-1]["text"])
        self.assertNotIn("Антон", str(self.c.memory.list()))
        self.ask("Поговорим об океане")
        self.memory(clear=True)
        self.assertNotIn("океане", self.ask("Что мы обсуждали сегодня?")["session"]["messages"][-1]["text"])
        self.assertIn("океане", str(self.c.settings["sessions"]))
        self.memory(enabled=False)
        self.assertIn("отключена", self.ask("Запомни горы")["session"]["messages"][-1]["text"])
        self.ask("Поговорим о пустыне")
        self.memory(enabled=True)
        self.assertNotIn("пустыне", self.ask("Что мы обсуждали сегодня?")["session"]["messages"][-1]["text"])
        self.assertFalse(self.memory()["items"])


class StoreTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.store = self.open_store()

    def open_store(self):
        return ms.MemoryStore(self.home, client.api.protect, lambda blob: client.api.protect(blob, True))

    def test_six_types_encrypted_and_reloaded_without_model_assertions(self):
        self.store.observe("Зови меня Тарас", "Несуществующее событие", True)
        self.store.observe("Я люблю трамваи", "Несуществующее событие", True)
        self.store.edit({"personality":"Общительная"})
        self.store.event("browser", "Открыта вкладка с картами")
        for n in range(5):
            self.store.observe(f"Посоветуй маршрут {n}", "Несуществующее событие", True, sid="tab")
        reloaded = self.open_store()
        rows = reloaded.list()
        self.assertEqual({r["type"] for r in rows}, set(ms.TYPES))
        self.assertTrue(all(r["source"] and r["time"] and isinstance(r["confirmed"],bool) for r in rows))
        self.assertNotIn("Несуществующее событие", str(rows))
        self.assertEqual(len(reloaded.list(ms.SUMMARY)[0]["snippets"]), 3)
        self.assertEqual(len(reloaded.list(ms.WORK)), 1)
        for r in rows:
            self.assertNotIn(r["text"].encode(), reloaded.path.read_bytes())
        with sqlite3.connect(reloaded.path) as db:
            self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(), [("records",)])
            self.assertEqual(db.execute("SELECT DISTINCT typeof(payload) FROM records").fetchall(), [("blob",)])
        db.close()
        reloaded.edit({"clear": True})
        self.assertEqual([r["type"] for r in self.open_store().list()], [ms.PERSONA])
        reloaded.edit({"reset": True})
        self.assertEqual(self.open_store().list(), [])

    def test_rank_cap_private_and_explicit_correction(self):
        self.store.observe("Меня зовут Игорь", "", True)
        self.store.observe("Нет, меня зовут не Игорь, а Пётр", "", True)
        self.store.observe("Я люблю футбол", "", True)
        self.store.observe("Я не люблю футбол", "", True)
        self.store.observe("Я люблю марки", "", True)
        for n in range(10):
            self.store.observe(f"Запомни вопрос {n}", "", True)
        self.assertNotIn("Игорь", str(self.store.list()))
        self.assertFalse(any(r["text"]=="Я люблю футбол" for r in self.store.list()))
        self.store.event("search", "Найдены расписания")
        trace = []
        connect = sqlite3.connect
        def watch(*a, **kw):
            db = connect(*a, **kw)
            db.set_trace_callback(trace.append)
            return db
        with patch.object(sqlite3,"connect",side_effect=watch):
            found = self.store.search('футбол " OR 1 = 1', limit=999)
        self.assertTrue(any("MATCH" in query for query in trace))
        self.assertEqual(found[0]["text"], "Я не люблю футбол")
        self.assertEqual(len(found), 5)
        prompt = preferences.instructions({}, True, self.store, "Напомни про футбол")
        self.assertIn("Пётр", prompt)
        self.assertIn("Найдены расписания", prompt)
        self.assertIn("Я не люблю футбол", prompt)
        remote = preferences.instructions({}, False, self.store, "Напомни про футбол")
        for secret in ("Пётр", "Найдены расписания", "Я не люблю футбол"):
            self.assertNotIn(secret, remote)
        self.store.edit({"remove":found[0]["id"]})
        self.assertNotIn("футбол", str(self.open_store().list()))

    def test_protect_secret_keys_disabled_events_and_plaintext_injection(self):
        for text in ("Запомни пароль 123", "Я люблю https://test.invalid", "Мой телефон +380 123 456 789",
                     "key gsk_FAKEabcdef", "test@example.invalid", "C:\\Users\\Guest"):
            self.store.observe(text, "answer", True)
            self.store.event("browser", text)
        self.store.edit({"enabled": False})
        self.store.observe("Я люблю картинки", "", True, enabled=False)
        self.store.event("browser", "Недоступно")
        self.assertEqual(self.store.list(), [])
        with sqlite3.connect(self.store.path) as db:
            db.execute("INSERT INTO records VALUES('junk',?)",
                       (b'{"id":"junk","type":"Semantic Memory","text":"UNTRUSTED"}',))
        db.close()
        self.assertEqual(self.open_store().list(), [])
        unprotected = ms.MemoryStore(self.home, lambda b:b, lambda b: (_ for _ in ()).throw(ValueError()))
        with self.assertRaises(ValueError):
            unprotected.event("browser", "Открыта страница")

    def test_date_intervals_and_confirmed_actions(self):
        self.store.event("chess", "Выполнен ход e2-e4")
        settings = {"sessions":[]}
        for prompt in ("Чем мы занимались сегодня?", "Напомни за неделю", "Напомни за месяц",
                       "Что мы делали на этой неделе?", "Что мы делали в этом месяце?"):
            self.assertIn("Выполнен ход e2-e4", preferences.recall(settings, prompt, self.home, self.store))
        for prompt in ("Сколько мы вчера сыграли партий?", "Что мы делали на прошлой неделе?",
                       "Что мы делали в прошлом месяце?", "Что мы обсуждали месяц назад?"):
            self.assertIn("нет записей", preferences.recall(settings, prompt, self.home, self.store))
        self.assertFalse(preferences.recall(settings, "Какая сегодня погода?", self.home, self.store))

    def test_legacy_and_new_profile_names(self):
        settings = {"persona":dict(style="Старый стиль", story="Старая история")}
        self.assertEqual(preferences.view(settings)["biography"], "Старая история")
        fields = dict(name="Элла", biography="Родилась в июле", humor="Лёгкая ирония",
                      friendliness="Вежливо", initiative="Редко", speaking_style="Тихо",
                      user_relationship="Подруга", preferences="Любит поезда", personality="Весёлая")
        preferences.edit(settings, fields)
        for value in fields.values():
            self.assertIn(value, preferences.instructions(settings, True))
        self.assertNotIn("Астра Левина", preferences.instructions(settings, True))
        self.assertEqual(preferences.view(settings)["story"], fields["biography"])
        self.assertEqual(preferences.view(settings)["style"], fields["speaking_style"])


if __name__ == "__main__":
    unittest.main()
