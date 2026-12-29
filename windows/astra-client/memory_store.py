"""Profile-scoped memory. Encrypt every record before SQLite sees its contents.
The FTS index exists only in RAM. Model replies are never evidence.
"""
import contextlib
import datetime
import json
import re
import secrets
import sqlite3
import threading
from pathlib import Path

TYPES = ("User Profile", "Persona", "Episodic Memory", "Semantic Memory",
         "Working Memory", "Conversation Summary")
PROFILE, PERSONA, EPISODE, FACT, WORK, SUMMARY = TYPES
MANUAL = "Введено вручную"
SENSITIVE = re.compile(
    r"парол|секрет|токен|api.?key|password|passphrase|bearer\s|код подтверждения|pin.?код|"
    r"ключ (?:от|для|api)|cvv|cvc|nvapi-|gsk_|sk-or-|sk-proj-|AIza|https?://|@|"
    r"\d{6}|(?:\d[ \-()]{0,3}){9}|[a-z0-9_-]{32}|[a-z]:[\\/]|/(?:home|Users)/", re.I)


def record(category, kind, text, source, confirmed, **fields):
    now = datetime.datetime.now().astimezone()
    return dict(dict(id=secrets.token_hex(8), time=now.isoformat(timespec="seconds"),
                     date=now.date().isoformat(), type=category, kind=kind, text=text,
                     source=source, private=True, confirmed=confirmed), **fields)


def manual_note(note):
    """Only take editable fields from a request, never source, trust or privacy flags."""
    if not isinstance(note, dict):
        raise ValueError("Invalid memory note")
    key, label, content = note.get("id",""), note.get("kind","Общение"), note.get("text")
    if not all(isinstance(s,str) for s in (key,label,content)) or (key and not re.fullmatch("[a-f0-9]{16}", key)):
        raise ValueError("Invalid memory note")
    label, content = " ".join(label.split()), " ".join(content.split())
    if not 1 <= len(label) <= 40 or not 1 <= len(content) <= 600:
        raise ValueError("Invalid memory note length")
    value = label+" "+content
    if SENSITIVE.search(value) or re.search(r"[\x00-\x1f\x7f\ud800-\udfff]",value):
        raise ValueError("Invalid memory note content")
    category = PROFILE if label in ("Имя","Язык","Подробность") else FACT
    return record(category, label, content, MANUAL, True, id=key or secrets.token_hex(8))


def terms(text):
    # Prefix matching also covers common endings of Russian words.
    skip = {"когда", "напомни", "почему", "помнишь", "только", "пожалуйста", "давай", "какой", "какие"}
    return list(dict.fromkeys(t[:-2] if len(t) > 5 else t
                              for t in re.findall(r"[^\W_]{3,48}", text.lower())
                              if t not in skip))[:10]


class MemoryStore:
    def __init__(self, home, encrypt, decrypt):
        self.home = Path(home)
        self.path = self.home / "memory.sqlite3"
        self.encrypt = encrypt
        self.lock = threading.RLock()
        self.rows = {}
        self.enabled = True
        with self._db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, payload BLOB NOT NULL)")
            for key, blob in db.execute("SELECT id,payload FROM records ORDER BY rowid"):
                try:
                    row = json.loads(decrypt(blob))
                    if row["type"] in TYPES and row["id"] == key and isinstance(row["text"], str):
                        self.rows[key] = row
                except (TypeError, ValueError, KeyError, OSError):
                    # An invalid record must not become a prompt, even if it is valid JSON.
                    continue

    @contextlib.contextmanager
    def _db(self):
        if self.path.is_symlink() or self.home.is_symlink() or getattr(self.home, "is_junction", lambda:False)():
            raise ValueError("Invalid memory location")
        with contextlib.closing(sqlite3.connect(self.path, timeout=1)) as db, db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA secure_delete=ON")
            yield db

    def _commit(self, rows):
        if rows == self.rows:
            return
        with self._db() as db:
            db.executemany("DELETE FROM records WHERE id=?", ((k,) for k in self.rows.keys()-rows.keys()))
            for k, row in rows.items():
                if self.rows.get(k) != row:
                    raw = json.dumps(row, ensure_ascii=False).encode("utf-8")
                    encrypted = self.encrypt(raw)
                    if not encrypted or encrypted == raw:
                        raise ValueError("Memory requires encryption")
                    db.execute("INSERT OR REPLACE INTO records VALUES(?,?)", (k, encrypted))
        self.rows = rows

    def _prune(self, rows):
        caps = {PROFILE:40, FACT:40, WORK:1, SUMMARY:60, EPISODE:300, PERSONA:16}
        for row in reversed(list(rows.values())):
            category = row["type"]
            caps[category] -= 1
            if caps[category] < 0:
                rows.pop(row["id"])
        self._commit(rows)

    def list(self, *categories):
        with self.lock:
            return [dict(r) for r in self.rows.values() if not categories or r["type"] in categories]

    def edit(self, changes):
        from preferences import ALIASES, LIMITS
        with self.lock:
            rows = dict(self.rows)
            if "note" in changes:
                item = manual_note(changes["note"])
                previous = rows.pop(item["id"], None)
                if previous and previous["type"] not in (PROFILE, FACT):
                    raise ValueError("Only preferences are editable")
                rows[item["id"]] = item
            if changes.get("reset") is True:
                rows = {k:r for k,r in rows.items() if r["type"] != PERSONA}
            if changes.get("clear") is True:
                rows = {k:r for k,r in rows.items() if r["type"] == PERSONA}
            if changes.get("remove"):
                removed=rows.pop(changes["remove"], None)
                if removed and removed["type"] in (WORK,SUMMARY):
                    rows={k:r for k,r in rows.items() if not
                        (r["type"] in (WORK,SUMMARY) and r.get("sid")==removed.get("sid"))}
            for name in LIMITS:
                if name not in changes:
                    continue
                value = changes[name].strip()
                if len(value) > LIMITS[name] or SENSITIVE.search(value):
                    raise ValueError("Invalid profile field")
                name = ALIASES.get(name,name)
                rows = {k:r for k,r in rows.items() if not (r["type"] == PERSONA and r["kind"] == name)}
                if value:
                    item = record(PERSONA, name, value, "Настройки образа", True)
                    rows[item["id"]] = item
            self._prune(rows)
            if "enabled" in changes:
                self.enabled = changes["enabled"] is True

    def observe(self, text, answer, private, enabled=True, sid="", items=None):
        """Keep user statements and a short extractive digest, never model assertions."""
        from preferences import observe
        with self.lock:
            self.enabled = enabled
            if not enabled or not text.strip() or SENSITIVE.search(text):
                return
            if items is None:
                items = observe({"preferences":self.list(PROFILE, FACT)}, text, private)
            rows = {k:r for k,r in self.rows.items() if r["type"] not in (WORK, PROFILE, FACT)}
            for item in items[-40:]:
                if SENSITIVE.search(item["text"]):
                    continue
                category = PROFILE if item["kind"] in ("Имя","Язык","Подробность") else FACT
                row = self.rows.get(item["id"]) or record(category, item["kind"], item["text"],
                    "Слова пользователя", True, private=item.get("private",True), id=item["id"])
                rows[row["id"]] = row
            # Do not keep a second copy of an editable preference in summaries.
            if not observe({}, text, private):
                fragment = " ".join(text.split())[:160]
                work = record(WORK, "Последний запрос", fragment, "Сообщение пользователя", False, sid=sid)
                rows[work["id"]] = work
                snippets = []
                for key, row in list(rows.items()):
                    if row["type"] == SUMMARY and row.get("sid") == sid:
                        snippets = row["snippets"]
                        del rows[key]
                snippets = [s for s in snippets if s.casefold()!=fragment.casefold()][-2:] + [fragment]
                digest = record(SUMMARY, "Кратко о разговоре", " · ".join(snippets),
                                "Выдержки из вопросов", False, sid=sid, snippets=snippets)
                rows[digest["id"]] = digest
            self._prune(rows)

    def event(self, skill, detail):
        """Host calls this only after a verified tool result. Never use model prose."""
        if not isinstance(detail,str) or not detail.strip() or SENSITIVE.search(str(skill)+" "+detail):
            return
        with self.lock:
            if not self.enabled:
                return
            item = record(EPISODE, "Результат действия", " ".join(detail.split())[:250],
                          "Инструмент · "+str(skill)[:48], True)
            rows = dict(self.rows)
            last = next(reversed(rows.values()), None)
            if last and all(last.get(k)==item[k] for k in ("type","source","text","time")):
                return
            rows[item["id"]] = item
            self._prune(rows)

    def search(self, text, limit=5):
        """Local retrieval only. Prefer relevant statements, then recent confirmed events."""
        if not self.enabled:
            return []
        rows = self.list(PROFILE, FACT, EPISODE)
        if not rows:
            return []
        tokens = terms(text)
        ranked = []
        if tokens:
            with contextlib.closing(sqlite3.connect(":memory:")) as db:
                db.execute("PRAGMA temp_store=MEMORY")
                try:
                    db.execute("CREATE VIRTUAL TABLE idx USING fts5(body)")
                except sqlite3.OperationalError:
                    ranked = [r for r in reversed(rows) if any(t in r["text"].lower() for t in tokens)]
                else:
                    db.executemany("INSERT INTO idx(rowid,body) VALUES(?,?)",
                                   ((i,r["text"]) for i,r in enumerate(rows,1)))
                    query = " OR ".join('"'+term+'"*' for term in tokens)
                    ranked = [rows[i-1] for i, in db.execute(
                        "SELECT rowid FROM idx WHERE idx MATCH ? ORDER BY rank,rowid DESC LIMIT 5",(query,))]
        recent = list(reversed(rows))
        extra, ranked = ranked[3:], ranked[:3]
        ranked += [r for r in recent if r["type"] == EPISODE][:1]
        ranked += [r for r in recent if r["type"] == PROFILE]
        ranked += extra
        ranked += [r for r in recent if r["type"] == FACT]
        unique = {}
        for row in ranked:
            unique.setdefault(row["text"].casefold(), row)
        return list(unique.values())[:max(0,min(limit,5))]
